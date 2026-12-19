"""Chess routes: private lobbies, ranked matchmaking and tournaments (see docs/games.md#schach).

The server is the referee: python-chess (chessrules.py) checks every move, the clocks run here,
and results and rating changes are stored once (chessdb.finish). Like the Pixel-Quiz everything
is `async` on the event loop, so two messages never change a game at the same time; every move
also names the ply it was made on, so a repeated or outdated one is refused.

- **Private lobby**: an account opens it and shares the code; a friend joins (account or guest
  with a name), says ready, the host starts. Casual, never rated.
- **Ranked**: accounts only, a queue over /ws/queue, 10+5, Elo (elo.py).
- **Tournament**: accounts only, 2 to 4 entrants, knockout (chesstournament.py); state over
  /ws/tournament/<id>, actions over HTTP.

Running games live in `matches` and in the database (every move is stored), so they continue
after a restart of the api; the downtime is not charged to the clocks. Lobbies and the queue
live in memory only. Seats authenticate with the session cookie (accounts) or a seat token
(guests, kept in the browser's local storage; only its HMAC is stored).
"""

import asyncio
import json
import logging
import random
import re
import secrets
from dataclasses import dataclass, field

from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, StrictBool

import chessanalysis
import chessdb
import chesstournament as cup
import db
import gamify
import rooms
import security
from chessgame import Match, Side
from chessqueue import CONFIRM_MS, Entry, Queue, search_range
from chessrules import COLORS, Position, other, score
from daily import now_ms
from errors import ApiError
from limits import Limiter
from web import client_ip, current_session, too_many

log = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/chess")

MIN = 60_000
# time controls: minutes + increment in seconds; None: no clock
TIME_CONTROLS: dict[str, tuple[int, int] | None] = {
    "1+0": (1 * MIN, 0),
    "3+2": (3 * MIN, 2000),
    "5+3": (5 * MIN, 3000),
    "10+5": (10 * MIN, 5000),
    "15+10": (15 * MIN, 10_000),
    "30+0": (30 * MIN, 0),
    "none": None,
}
RANKED_TIME = "10+5"
TOURNAMENT_TIMES = ("3+2", "5+3", "10+5", "15+10")
SEEDINGS = ("rating", "random")

LOBBY_MAX = 50
LOBBY_IDLE_MS = 30 * MIN
SEAT_GRACE_MS = 2 * MIN  # host (or guest) of a lobby gone this long: lobby closed (seat freed)
KEEP_FINISHED_MS = 30 * MIN  # finished games stay in memory for their players (result, rematch)
TICK_SECONDS = 0.25
QUEUE_STATUS_MS = 2000
SWEEP_MS = 10_000
PURGE_MS = 3600 * 1000
TOKEN_HEADER = "x-chess-token"
TOURNAMENT_NAME = re.compile(r"[^\x00-\x1f]{2,40}")

MINUTE = 60
limits = {
    "create_ip": Limiter(20, 60 * MINUTE),
    # a review keeps the engine busy for a few seconds; the stored ones cost nothing
    "analysis_ip": Limiter(12, 60 * MINUTE),
    "join_ip": Limiter(40, 15 * MINUTE),
}


@dataclass
class Lobby:
    """A private game before its start; `color` is the host's choice (random, white, black)."""

    id: str
    host: Side
    time: str
    color: str
    last_ms: int
    guest: Side | None = None
    ready: bool = False
    # coins each side puts in (gamify.STAKES); then guests can't take part. With gamify.CUSTOM
    # every account enters its own amount: user_id -> coins
    stake: int = 0
    pledges: dict[int, int] = field(default_factory=dict)


lobbies: dict[str, Lobby] = {}
matches: dict[str, Match] = {}
queue = Queue()
# tournament id -> its open sockets and their account (None: a visitor without account)
watchers: dict[str, dict[WebSocket, int | None]] = {}
_last = {"queue": 0, "sweep": 0, "purge": 0}


# ---------- helpers ----------


def _time_key(base_ms: int | None, inc_ms: int) -> str:
    for key, value in TIME_CONTROLS.items():
        if value == ((base_ms, inc_ms) if base_ms is not None else None):
            return key
    return f"{(base_ms or 0) // MIN}+{inc_ms // 1000}"


def _clock(key: str) -> tuple[dict[str, int] | None, int]:
    value = TIME_CONTROLS[key]
    if value is None:
        return None, 0
    return {"white": value[0], "black": value[0]}, value[1]


def _new_id(length: int = 6) -> str:
    while True:
        gid = rooms.code(lobbies.keys() | matches.keys(), length)
        if not chessdb.game(gid) and not chessdb.tournament(gid):
            return gid


def _rating(user_id: int | None) -> int | None:
    return chessdb.rating(user_id)["rating"] if user_id else None


def _seat(sides, token: str, user_id: int | None) -> Side | None:
    """The side a connection belongs to: by seat token, or by the account of the session."""
    return rooms.find_seat(sides, token, user_id)


def _session_id(conn) -> int | None:
    session = current_session(conn)
    return session["id"] if session else None


def _require_account(request: Request, message: str):
    session = current_session(request)
    if not session:
        raise ApiError(401, message)
    return session


def _active_match(user_id: int, modes=("ranked", "tournament")) -> Match | None:
    for match in matches.values():
        if match.status == "active" and match.mode in modes and user_id in (match.white.user_id, match.black.user_id):
            return match
    return None


def _busy(user_id: int) -> str | None:
    """Why the account can't look for a ranked game right now (None: it can)."""
    if not db.user_by_id(user_id):
        return "Dieses Konto gibt es nicht mehr."
    if _active_match(user_id):
        return "Du spielst gerade noch eine Partie."
    if chessdb.user_tournament(user_id):
        return "Du bist in einem Turnier angemeldet."
    return None


# ---------- private lobbies ----------


def _lobby_view(lobby: Lobby, side: Side) -> dict:
    return {
        "type": "lobby",
        "id": lobby.id,
        "you": "host" if side is lobby.host else "guest",
        "host": lobby.host.public(),
        "guest": lobby.guest.public() if lobby.guest else None,
        "time": lobby.time,
        "color": lobby.color,
        "ready": lobby.ready,
        "stake": lobby.stake,
        "stakes": list(gamify.STAKES),
        "pledges": {
            role: lobby.pledges.get(s.user_id, 0) if s is not None and s.user_id is not None else 0
            for role, s in (("host", lobby.host), ("guest", lobby.guest))
        },
    }


async def _broadcast_lobby(lobby: Lobby) -> None:
    for side in (lobby.host, lobby.guest):
        if side is not None:
            await rooms.send(side.socket, _lobby_view(lobby, side))


async def _close_lobby(lobby: Lobby, reason: str) -> None:
    lobbies.pop(lobby.id, None)
    for side in (lobby.host, lobby.guest):
        if side is not None and side.socket is not None:
            await rooms.close(side.socket, {"type": "closed", "reason": reason})
            side.socket = None


async def _lobby_message(lobby: Lobby, side: Side, msg: dict) -> None:
    kind = msg.get("type")
    host = side is lobby.host
    lobby.last_ms = now_ms()
    if kind == "settings" and host:
        time, color = msg.get("time", lobby.time), msg.get("color", lobby.color)
        stake = gamify.check_stake(msg.get("stake", lobby.stake))
        if time not in TIME_CONTROLS or color not in ("random", *COLORS):
            raise ApiError(400, "Diese Einstellung gibt es nicht.")
        if stake and lobby.guest is not None and lobby.guest.guest:
            raise ApiError(409, "Um Coins spielen nur Konten. Dein Gegner ist ein Gast.")
        if (time, color, stake) != (lobby.time, lobby.color, lobby.stake):
            lobby.time, lobby.color, lobby.stake, lobby.ready = time, color, stake, False  # the guest confirms again
    elif kind == "ready" and not host:
        lobby.ready = bool(msg.get("ready"))
    elif kind == "pledge":
        amount = gamify.check_pledge(lobby.stake, side.user_id, msg.get("amount"))
        if lobby.pledges.get(side.user_id, 0) != amount:
            lobby.pledges[side.user_id] = amount
            if host:
                lobby.ready = False  # the guest agreed to another pot
    elif kind == "leave" and not host:
        lobby.guest, lobby.ready = None, False
        await rooms.close(side.socket, {"type": "closed", "reason": "Du hast die Lobby verlassen."})
        side.socket = None
    elif kind == "kick" and host and lobby.guest is not None:
        guest, lobby.guest, lobby.ready = lobby.guest, None, False
        await rooms.close(guest.socket, {"type": "kicked"})
        guest.socket = None
    elif kind == "close" and host:
        await _close_lobby(lobby, "Der Host hat die Lobby geschlossen.")
        return
    elif kind == "start" and host:
        guest = lobby.guest
        if guest is None or not guest.connected or not lobby.ready:
            raise ApiError(409, "Dein Gegner ist noch nicht bereit.")
        await _start_lobby(lobby)
        return
    else:
        raise ApiError(400, "Das darfst du hier nicht.")
    await _broadcast_lobby(lobby)


async def _drop_gone(lobby: Lobby) -> bool:
    """Deleted accounts leave the lobby before a game with them fails; True if someone had to."""
    gone = rooms.gone_accounts((lobby.host, lobby.guest))
    if not gone:
        return False
    if any(side is lobby.host for side in gone):
        await _close_lobby(lobby, "Der Host hat sein Konto gelöscht.")
        return True
    guest, lobby.guest, lobby.ready = lobby.guest, None, False
    await rooms.close(guest.socket, {"type": "closed", "reason": "Dein Konto gibt es nicht mehr."})
    await rooms.send(lobby.host.socket, {"type": "error", "error": "Dein Gegner hat sein Konto gelöscht."})
    await _broadcast_lobby(lobby)
    return True


async def _start_lobby(lobby: Lobby) -> None:
    if await _drop_gone(lobby):
        return
    now = now_ms()
    host_color = lobby.color if lobby.color in COLORS else secrets.choice(COLORS)
    host, guest = lobby.host, lobby.guest
    white, black = (host, guest) if host_color == "white" else (guest, host)
    base, inc = _clock(lobby.time)
    for side in (white, black):
        side.rating = _rating(side.user_id)
    match = Match(lobby.id, "casual", False, white, black, base, inc, now, stake=lobby.stake,
                  pledges=[lobby.pledges.get(s.user_id, 0) if s.user_id is not None else 0 for s in (white, black)])
    chessdb.insert_game(match)  # with a stake: ApiError if someone has too few coins, nothing started
    lobbies.pop(lobby.id, None)
    matches[match.id] = match
    await broadcast(match)


# ---------- games ----------


async def broadcast(match: Match) -> None:
    """Every seat its own view (legal moves only for the side to move), watchers the neutral one."""
    now = now_ms()
    for color in COLORS:
        side = match.side(color)
        await rooms.send(side.socket, {"type": "state", "game": match.view(color, now)})
    if match.watchers:
        view = {"type": "state", "game": match.view(None, now)}
        for socket in list(match.watchers):
            await rooms.send(socket, view)


async def _finished(match: Match) -> None:
    stored = chessdb.finish(match)
    await broadcast(match)
    if stored and match.tournament:
        await _advance(match)


async def _game_message(match: Match, side: Side | None, msg: dict) -> None:
    kind = msg.get("type")
    color = match.color_of(side) if side is not None else None
    if color is None:
        raise ApiError(403, "Du schaust nur zu.")
    now = now_ms()
    if match.tick(now):
        await _finished(match)
        raise ApiError(409, "Die Partie ist vorbei.")
    if kind == "rematch":
        await _rematch(match, side)
        return
    was_active = match.status == "active"
    if kind == "move":
        ply = msg.get("ply")
        if not isinstance(ply, int) or isinstance(ply, bool):
            raise ApiError(400, "Ungültiger Zug.")
        match.move(color, str(msg.get("uci", ""))[:5], ply, now)
    elif kind == "resign":
        match.resign(color, now)
    elif kind == "abort":
        match.abort(color, now)
    elif kind == "draw-offer":
        match.offer_draw(color, now)
    elif kind == "draw-answer":
        if not isinstance(msg.get("accept"), bool):
            raise ApiError(400, "Annehmen oder ablehnen?")
        match.answer_draw(color, msg["accept"], now)
    else:
        raise ApiError(400, "Das darfst du hier nicht.")
    if was_active and match.status != "active":
        await _finished(match)
        return
    if kind == "move":
        chessdb.save_moves(match)
    await broadcast(match)


async def _rematch(match: Match, side: Side) -> None:
    if match.mode != "casual" or match.status == "active":
        raise ApiError(409, "Eine Revanche gibt es nach privaten Partien.")
    if match.rematch_id is None:
        side.rematch = True
        if not (match.white.rematch and match.black.rematch):
            await broadcast(match)
            return
        if rooms.gone_accounts((match.white, match.black)):
            raise ApiError(409, "Eine Revanche geht nicht mehr, ein Konto wurde gelöscht.")
        # colours swapped, same time control, same seats (their tokens stay valid)
        now = now_ms()
        white, black = (Side(s.user_id, s.name, s.token_hash, _rating(s.user_id), gone_ms=now) for s in (match.black, match.white))
        new = Match(_new_id(), "casual", False, white, black, dict(match.base_ms) if match.base_ms else None, match.inc_ms, now, stake=match.stake, pledges=list(match.pledges))
        chessdb.insert_game(new)
        matches[new.id] = new
        match.rematch_id = new.id
        await broadcast(match)
    for s in (match.white, match.black):
        await rooms.send(s.socket, {"type": "rematch", "game": match.rematch_id})


def _match_from_row(row, now: int) -> Match:
    """A stored game as a Match (after a restart, or to show a finished game)."""
    base = {"white": row["white_base_ms"], "black": row["black_base_ms"]} if row["white_base_ms"] is not None else None
    sides = [
        Side(row[f"{c}_id"], row[f"{c}_name"], row[f"{c}_token"], row[f"{c}_rating"], row[f"{c}_delta"], gone_ms=now)
        for c in COLORS
    ]
    match = Match(
        row["id"], row["mode"], bool(row["rated"]), *sides, base, row["inc_ms"], row["created_ms"],
        position=Position(row["moves"].split()), turn_ms=now, tournament=row["tournament_id"], slot=row["slot"],
        armageddon=bool(row["armageddon"]), stake=gamify.staked("chess", row["id"]), pot=gamify.pot_of("chess", row["id"]),
        pledges=gamify.pledges_of("chess", row["id"], [s.user_id for s in sides]),
    )
    if base:
        match.clock = {"white": row["white_ms"], "black": row["black_ms"]}
    if row["status"] != "active":
        match.status, match.result, match.reason, match.finished_ms = row["status"], row["result"], row["reason"], row["finished_ms"]
        match.stored = True
    return match


def _may_watch(match: Match, user_id: int | None) -> bool:
    """Tournament games may be watched by the tournament's entrants."""
    if not match.tournament or user_id is None:
        return False
    return any(e["user_id"] == user_id for e in chessdb.entrants(match.tournament))


@router.websocket("/ws/game/{gid}")
async def game_socket(socket: WebSocket, gid: str):
    if not rooms.origin_ok(socket):
        await socket.close(code=1008)
        return
    await socket.accept()
    side: Side | None = None
    watching: Match | None = None
    try:
        hello = await rooms.hello(socket)
        token, user_id = str(hello.get("token") or ""), _session_id(socket)
        lobby, match = lobbies.get(gid), matches.get(gid)
        if lobby:
            side = _seat((lobby.host, lobby.guest), token, user_id)
        elif match:
            side = _seat((match.white, match.black), token, user_id)
            if side is None and _may_watch(match, user_id):
                watching = match
        if side is None and watching is None:
            if not lobby and not match and chessdb.game(gid):
                await rooms.close(socket, {"type": "closed", "finished": True, "reason": "Die Partie ist vorbei."})
            else:
                await rooms.close(socket, {"type": "closed", "reason": "Diese Partie gibt es nicht (mehr) oder du bist nicht dabei."})
            return
        if watching is not None:
            watching.watchers.add(socket)
            await rooms.send(socket, {"type": "state", "game": watching.view(None, now_ms())})
        else:
            # the same seat opened elsewhere: the newest wins
            await rooms.close(side.socket, {"type": "closed", "reason": "Du bist in einem anderen Fenster dabei."})
            side.socket, side.gone_ms = socket, None
            if lobby:
                await _broadcast_lobby(lobby)
            else:
                await broadcast(match)

        async def handle(msg: dict) -> None:
            if msg.get("type") == "ping":
                await rooms.send(socket, {"type": "pong"})
            elif gid in lobbies and side is not None:
                await _lobby_message(lobbies[gid], side, msg)
            elif gid in matches:
                await _game_message(matches[gid], side, msg)
            else:
                raise ApiError(409, "Diese Partie gibt es nicht mehr.")

        await rooms.serve(socket, handle)
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError):
        pass
    finally:
        if watching is not None:
            watching.watchers.discard(socket)
        if side is not None and side.socket is socket:
            side.socket, side.gone_ms = None, now_ms()
            if gid in lobbies:
                await _broadcast_lobby(lobbies[gid])
            elif gid in matches:
                await broadcast(matches[gid])


@router.get("/games/{gid}")
async def get_game(gid: str, request: Request):
    """A finished game for its players (and the tournament's entrants): result and all moves."""
    row = chessdb.game(gid)
    if not row:
        raise ApiError(404, "Diese Partie gibt es nicht.")
    match = matches.get(gid) or _match_from_row(row, now_ms())
    side = _seat((match.white, match.black), request.headers.get(TOKEN_HEADER, ""), _session_id(request))
    if side is None and not _may_watch(match, _session_id(request)):
        raise ApiError(403, "Diese Partie ist privat.")
    return {"game": match.view(match.color_of(side) if side else None, now_ms())}


@router.get("/games/{gid}/analysis")
async def get_analysis(gid: str, request: Request):
    """The engine review of a finished game, for whoever may see the game: made on the first call
    (a few seconds, one at a time), then read from the database."""
    row = chessdb.game(gid)
    if not row:
        raise ApiError(404, "Diese Partie gibt es nicht.")
    match = matches.get(gid) or _match_from_row(row, now_ms())
    side = _seat((match.white, match.black), request.headers.get(TOKEN_HEADER, ""), _session_id(request))
    if side is None and not _may_watch(match, _session_id(request)):
        raise ApiError(403, "Diese Partie ist privat.")
    if row["status"] != "finished":
        raise ApiError(409, "Analysiert werden nur beendete Partien.")
    view = match.view(match.color_of(side) if side else None, now_ms())
    if data := chessdb.analysis(gid, chessanalysis.VERSION):
        return {"game": view, "analysis": data}
    if not chessanalysis.available():
        raise ApiError(503, "Die Analyse ist gerade nicht verfügbar.")
    ip = client_ip(request)
    if wait := limits["analysis_ip"].blocked(ip):
        raise too_many(wait)
    limits["analysis_ip"].hit(ip)
    moves = row["moves"].split()
    data = await asyncio.to_thread(_review, gid, moves)
    return {"game": view, "analysis": data}


def _review(gid: str, moves: list[str]) -> dict:
    with chessanalysis.lock:
        # someone else may have made it while this one waited
        if data := chessdb.analysis(gid, chessanalysis.VERSION):
            return data
        data = chessanalysis.review(moves, chessanalysis.stockfish)
        chessdb.save_analysis(gid, data, now_ms())
        return data


# ---------- lobby HTTP ----------


class LobbyBody(BaseModel):
    time: str = Field(max_length=8)
    color: str = Field(default="random", max_length=8)
    stake: int = 0


class JoinBody(BaseModel):
    name: str | None = Field(default=None, max_length=32)


@router.post("/lobbies")
async def create_lobby(body: LobbyBody, request: Request):
    session = _require_account(request, "Zum Erstellen brauchst du ein Konto. Mitspielen geht auch als Gast.")
    ip = client_ip(request)
    if wait := limits["create_ip"].blocked(ip):
        raise too_many(wait)
    if body.time not in TIME_CONTROLS or body.color not in ("random", *COLORS):
        raise ApiError(400, "Diese Einstellung gibt es nicht.")
    gamify.check_stake(body.stake)
    # one open lobby per account: a new one replaces the old
    for old in [l for l in lobbies.values() if l.host.user_id == session["id"]]:
        await _close_lobby(old, "Der Host hat eine neue Lobby eröffnet.")
    if len(lobbies) >= LOBBY_MAX:
        raise ApiError(503, "Gerade sind zu viele Lobbys offen. Bitte versuch es später nochmal.")
    limits["create_ip"].hit(ip)
    token, now = security.new_token(), now_ms()
    host = Side(session["id"], session["name"], security.hash_secret(token), _rating(session["id"]), gone_ms=now)
    lobby = Lobby(_new_id(), host, body.time, body.color, now, stake=body.stake)
    lobbies[lobby.id] = lobby
    return {"id": lobby.id, "token": token}


@router.get("/lobbies/{gid}")
async def get_lobby(gid: str):
    """What an invitation link shows before joining."""
    lobby = lobbies.get(gid)
    if lobby:
        return {"id": gid, "status": "full" if lobby.guest else "open", "host": lobby.host.name, "time": lobby.time, "color": lobby.color,
                "stake": lobby.stake}
    if gid in matches or chessdb.game(gid):
        return {"id": gid, "status": "started"}
    raise ApiError(404, "Diese Lobby gibt es nicht (mehr).")


@router.post("/lobbies/{gid}/join")
async def join_lobby(gid: str, body: JoinBody, request: Request):
    lobby = lobbies.get(gid)
    if not lobby:
        if gid in matches:
            raise ApiError(409, "Die Partie läuft schon.")
        raise ApiError(404, "Diese Lobby gibt es nicht (mehr).")
    ip = client_ip(request)
    if wait := limits["join_ip"].blocked(ip):
        raise too_many(wait)
    limits["join_ip"].hit(ip)
    session = current_session(request)
    if session and session["id"] == lobby.host.user_id:
        raise ApiError(409, "Das ist deine eigene Lobby.")
    if lobby.guest is not None and not (session and lobby.guest.user_id == session["id"]):
        raise ApiError(409, "Die Lobby ist schon voll.")
    if lobby.stake and not session:
        raise ApiError(401, "In dieser Lobby wird um Coins gespielt: dafür brauchst du ein Konto.")
    if session:
        user_id, name = session["id"], session["name"]
    else:
        user_id, name = None, rooms.guest_name(body.name)
        if name.casefold() == lobby.host.name.casefold():
            raise ApiError(409, "Diesen Namen hat schon dein Gegner.", field="name")
    old = lobby.guest
    token = security.new_token()
    lobby.guest = Side(user_id, name, security.hash_secret(token), _rating(user_id), gone_ms=now_ms())
    lobby.ready, lobby.last_ms = False, now_ms()
    if old is not None:  # the same account again (another device): the old window goes
        await rooms.close(old.socket, {"type": "closed", "reason": "Du bist in einem anderen Fenster dabei."})
    await _broadcast_lobby(lobby)
    return {"token": token}


# ---------- ranked matchmaking ----------


async def _queue_status(entry: Entry, now: int) -> None:
    await rooms.send(entry.socket, {
        "type": "queue",
        "rating": entry.rating,
        "waited": now - entry.joined_ms,
        "range": search_range(entry, now),
        "players": len(queue.entries),
        "time": RANKED_TIME,
    })


async def _requeued(entry: Entry, reason: str) -> None:
    await rooms.send(entry.socket, {"type": "requeued", "reason": reason})
    await _queue_status(entry, now_ms())


async def _start_ranked(offer) -> None:
    now = now_ms()
    a, b = offer.entries()
    for entry, opponent in ((a, b), (b, a)):
        if problem := _busy(entry.user_id):  # meanwhile in another game: no match
            await rooms.close(entry.socket, {"type": "closed", "reason": problem})
            queue.join(opponent)
            await _requeued(opponent, "Dein Gegner ist doch nicht frei. Du suchst weiter.")
            return
    white, black = (a, b) if secrets.randbelow(2) else (b, a)
    base, inc = _clock(RANKED_TIME)
    match = Match(
        _new_id(8), "ranked", True,
        Side(white.user_id, white.name, rating=chessdb.rating(white.user_id)["rating"], gone_ms=now),
        Side(black.user_id, black.name, rating=chessdb.rating(black.user_id)["rating"], gone_ms=now),
        base, inc, now,
    )
    chessdb.insert_game(match)
    matches[match.id] = match
    for entry in (a, b):
        await rooms.close(entry.socket, {"type": "matched", "game": match.id})


async def _queue_message(entry: Entry, msg: dict) -> None:
    kind = msg.get("type")
    if kind == "ping":
        await rooms.send(entry.socket, {"type": "pong"})
    elif kind == "accept":
        if entry.offer is None:
            raise ApiError(409, "Gerade gibt es keine Partie zum Annehmen.")
        offer = queue.accept(entry.user_id)
        if offer:
            await _start_ranked(offer)
        else:
            await rooms.send(entry.socket, {"type": "accepted"})
    elif kind == "decline":
        opponent = queue.decline(entry.user_id)
        await rooms.close(entry.socket, {"type": "closed", "reason": "Du hast die Partie abgelehnt."})
        if opponent:
            await _requeued(opponent, "Dein Gegner hat abgelehnt. Du suchst weiter.")
    else:
        raise ApiError(400, "Das darfst du hier nicht.")


async def _queue_tick(now: int) -> None:
    for offer, removed in queue.expire(now):
        for entry in offer.entries():
            if entry in removed:
                await rooms.close(entry.socket, {"type": "closed", "reason": "Du hast nicht rechtzeitig angenommen."})
            else:
                await _requeued(entry, "Dein Gegner hat nicht angenommen. Du suchst weiter.")
    for offer in queue.pair(now):
        for entry in offer.entries():
            opponent = offer.opponent(entry)
            await rooms.send(entry.socket, {
                "type": "offer",
                "opponent": {"name": opponent.name, "rating": opponent.rating},
                "deadline": CONFIRM_MS,
                "time": RANKED_TIME,
            })
    if now - _last["queue"] >= QUEUE_STATUS_MS:
        _last["queue"] = now
        for entry in queue.waiting():
            await _queue_status(entry, now)


@router.websocket("/ws/queue")
async def queue_socket(socket: WebSocket):
    if not rooms.origin_ok(socket):
        await socket.close(code=1008)
        return
    await socket.accept()
    session = current_session(socket)
    entry: Entry | None = None
    try:
        if not session:
            await rooms.close(socket, {"type": "closed", "reason": "Für gewertete Partien brauchst du ein Konto."})
            return
        user_id = session["id"]
        if problem := _busy(user_id):
            game = _active_match(user_id)
            await rooms.close(socket, {"type": "closed", "reason": problem, "game": game.id if game else None})
            return
        entry = Entry(user_id, session["name"], chessdb.rating(user_id)["rating"], now_ms(), socket)
        old = queue.join(entry)
        if old is not None:
            await rooms.close(old.socket, {"type": "closed", "reason": "Du suchst in einem anderen Fenster."})
        await _queue_status(entry, now_ms())
        await rooms.serve(socket, lambda msg: _queue_message(entry, msg))
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError):
        pass
    finally:
        # gone = out of the queue at once; a pending offer counts as declined
        if entry is not None and queue.entries.get(entry.user_id) is entry:
            opponent = queue.decline(entry.user_id)
            if opponent:
                await _requeued(opponent, "Dein Gegner ist abgesprungen. Du suchst weiter.")


# ---------- tournaments ----------


def _tournament_view(tid: str, user_id: int | None) -> dict:
    t = chessdb.tournament(tid)
    if not t:
        raise ApiError(404, "Dieses Turnier gibt es nicht.")
    entrants = chessdb.entrants(tid)
    online = {uid for uid in watchers.get(tid, {}).values() if uid is not None}
    bracket = json.loads(t["bracket"]) if t["bracket"] else None
    mine = next((e for e in entrants if user_id is not None and e["user_id"] == user_id), None)
    game = None
    if mine and bracket:
        for m in bracket["matches"]:
            if m["playing"] and mine["id"] in (m["playing"]["white"], m["playing"]["black"]):
                game = m["playing"]["id"]
    return {
        "type": "tournament",
        "id": t["id"],
        "name": t["name"],
        "host": t["host_name"],
        "status": t["status"],
        "time": _time_key(t["base_ms"], t["inc_ms"]),
        "rated": bool(t["rated"]),
        "seeding": t["seeding"],
        "max": cup.SIZES[1],
        "entrants": [
            {"id": e["id"], "name": e["name"], "rating": e["rating"], "seed": e["seed"], "place": e["place"],
             "online": e["user_id"] in online}
            for e in entrants
        ],
        "bracket": bracket,
        "you": {"entrant": mine["id"] if mine else None, "host": user_id is not None and user_id == t["host_id"], "game": game}
        if user_id is not None else None,
    }


async def _broadcast_tournament(tid: str) -> None:
    sockets = watchers.get(tid, {})
    if not sockets:
        return
    if not chessdb.tournament(tid):
        for socket in list(sockets):
            await rooms.close(socket, {"type": "closed", "reason": "Der Host hat das Turnier abgesagt."})
        return
    for socket, user_id in list(sockets.items()):
        await rooms.send(socket, _tournament_view(tid, user_id))


def _start_games(tid: str, bracket: dict, now: int) -> None:
    """Creates the games of every match that can be played now and stores the bracket."""
    t = chessdb.tournament(tid)
    entrants = {e["id"]: e for e in chessdb.entrants(tid)}
    rng = random.Random(secrets.randbits(64))  # colours by lot
    for m in cup.playable(bracket):
        white, black, armageddon = cup.next_game(m, rng)
        base = t["base_ms"]
        bases = {"white": base, "black": round(base * cup.ARMAGEDDON_BLACK / 1000) * 1000 if armageddon else base}
        sides = [
            Side(entrants[e]["user_id"], entrants[e]["name"], rating=_rating(entrants[e]["user_id"]), gone_ms=now)
            for e in (white, black)
        ]
        match = Match(
            _new_id(8), "tournament", bool(t["rated"]), *sides, bases, t["inc_ms"], now,
            tournament=tid, slot=m["id"], armageddon=armageddon,
        )
        chessdb.insert_game(match)
        matches[match.id] = match
        m["playing"] = {"id": match.id, "white": white, "black": black, "armageddon": armageddon}
    chessdb.save_bracket(tid, bracket)


def _record(tid: str, bracket: dict, slot: str, game_id: str, result: str, now: int) -> None:
    """Adds a finished game to the bracket and starts what can be played next (or ends the cup)."""
    m = cup.match(bracket, slot)
    if not m["playing"] or m["playing"]["id"] != game_id:
        return  # already recorded
    cup.record(bracket, slot, {**m["playing"], "result": result})
    if cup.done(bracket):
        chessdb.finish_tournament(tid, bracket, cup.places(bracket), now)
    else:
        _start_games(tid, bracket, now)


async def _advance(match: Match) -> None:
    t = chessdb.tournament(match.tournament)
    if not t or t["status"] != "running":
        return
    _record(t["id"], json.loads(t["bracket"]), match.slot, match.id, match.result, now_ms())
    await _broadcast_tournament(t["id"])


class TournamentBody(BaseModel):
    name: str = Field(max_length=60)
    time: str = Field(max_length=8)
    rated: StrictBool = False
    seeding: str = Field(default="rating", max_length=8)


class KickBody(BaseModel):
    entrant: int


def _host_of(tid: str, request: Request):
    session = _require_account(request, "Bitte melde dich an.")
    t = chessdb.tournament(tid)
    if not t:
        raise ApiError(404, "Dieses Turnier gibt es nicht.")
    if t["host_id"] != session["id"]:
        raise ApiError(403, "Das darf nur der Host.")
    if t["status"] != "lobby":
        raise ApiError(409, "Das Turnier läuft schon.")
    return session, t


async def _leave_queue(user_id: int, reason: str) -> None:
    entry = queue.entries.get(user_id)
    if entry is None:
        return
    opponent = queue.decline(user_id)
    await rooms.close(entry.socket, {"type": "closed", "reason": reason})
    if opponent:
        await _requeued(opponent, "Dein Gegner ist abgesprungen. Du suchst weiter.")


@router.post("/tournaments")
async def create_tournament(body: TournamentBody, request: Request):
    session = _require_account(request, "Für Turniere brauchst du ein Konto.")
    ip = client_ip(request)
    if wait := limits["create_ip"].blocked(ip):
        raise too_many(wait)
    name = re.sub(r"\s+", " ", body.name).strip()
    if not TOURNAMENT_NAME.fullmatch(name):
        raise ApiError(400, "Der Turniername braucht 2 bis 40 Zeichen.", field="name")
    if body.time not in TOURNAMENT_TIMES or body.seeding not in SEEDINGS:
        raise ApiError(400, "Diese Einstellung gibt es nicht.")
    if chessdb.user_tournament(session["id"]):
        raise ApiError(409, "Du bist schon in einem Turnier angemeldet.")
    limits["create_ip"].hit(ip)
    tid, now = _new_id(), now_ms()
    base, inc = TIME_CONTROLS[body.time]
    with db.transaction():
        chessdb.create_tournament(tid, name, session["id"], base, inc, body.rated, body.seeding, now)
        chessdb.add_entrant(tid, session["id"], _rating(session["id"]), now)
    await _leave_queue(session["id"], "Du bist jetzt in einem Turnier angemeldet.")
    return {"id": tid}


@router.get("/tournaments/{tid}")
async def get_tournament(tid: str, request: Request):
    return _tournament_view(tid, _session_id(request))


@router.post("/tournaments/{tid}/join")
async def join_tournament(tid: str, request: Request):
    session = _require_account(request, "Für Turniere brauchst du ein Konto.")
    ip = client_ip(request)
    if wait := limits["join_ip"].blocked(ip):
        raise too_many(wait)
    limits["join_ip"].hit(ip)
    with db.transaction():
        t = chessdb.tournament(tid)
        if not t:
            raise ApiError(404, "Dieses Turnier gibt es nicht.")
        if t["status"] != "lobby":
            raise ApiError(409, "Das Turnier läuft schon.")
        if chessdb.user_tournament(session["id"]):
            raise ApiError(409, "Du bist schon in einem Turnier angemeldet.")
        if len(chessdb.entrants(tid)) >= cup.SIZES[1]:
            raise ApiError(409, "Das Turnier ist voll.")
        chessdb.add_entrant(tid, session["id"], _rating(session["id"]), now_ms())
    await _leave_queue(session["id"], "Du bist jetzt in einem Turnier angemeldet.")
    await _broadcast_tournament(tid)
    return _tournament_view(tid, session["id"])


@router.post("/tournaments/{tid}/leave")
async def leave_tournament(tid: str, request: Request):
    session = _require_account(request, "Bitte melde dich an.")
    t = chessdb.tournament(tid)
    if not t or t["status"] != "lobby":
        raise ApiError(409, "Aus einem laufenden Turnier kann man nicht mehr austreten.")
    if t["host_id"] == session["id"]:
        raise ApiError(409, "Als Host sagst du das Turnier ab.")
    chessdb.remove_entrant(tid, session["id"])
    await _broadcast_tournament(tid)
    return {"ok": True}


@router.post("/tournaments/{tid}/kick")
async def kick_entrant(tid: str, body: KickBody, request: Request):
    session, _t = _host_of(tid, request)
    entrant = next((e for e in chessdb.entrants(tid) if e["id"] == body.entrant), None)
    if not entrant or entrant["user_id"] == session["id"]:
        raise ApiError(404, "Diesen Teilnehmer gibt es nicht.")
    chessdb.remove_entrant_id(entrant["id"])
    await _broadcast_tournament(tid)
    return {"ok": True}


@router.post("/tournaments/{tid}/cancel")
async def cancel_tournament(tid: str, request: Request):
    _host_of(tid, request)
    chessdb.delete_tournament(tid)
    await _broadcast_tournament(tid)
    return {"ok": True}


@router.post("/tournaments/{tid}/start")
async def start_tournament(tid: str, request: Request):
    _session, t = _host_of(tid, request)
    entrants = chessdb.entrants(tid)
    if len(entrants) < cup.SIZES[0]:
        raise ApiError(409, "Für ein Turnier braucht es mindestens 2 Teilnehmer.")
    for e in entrants:
        if e["user_id"] is not None and _active_match(e["user_id"]):
            raise ApiError(409, f"{e['name']} spielt gerade noch eine Partie.")
    rng = random.Random(secrets.randbits(64))
    seeded = cup.seeds([{"id": e["id"], "rating": e["rating"]} for e in entrants], t["seeding"], rng)
    bracket = cup.build(seeded)
    now = now_ms()
    if not chessdb.start_tournament(tid, bracket, seeded, now):
        raise ApiError(409, "Das Turnier läuft schon.")
    _start_games(tid, bracket, now)
    await _broadcast_tournament(tid)
    return _tournament_view(tid, _session["id"])


@router.websocket("/ws/tournament/{tid}")
async def tournament_socket(socket: WebSocket, tid: str):
    if not rooms.origin_ok(socket):
        await socket.close(code=1008)
        return
    await socket.accept()
    if not chessdb.tournament(tid):
        await rooms.close(socket, {"type": "closed", "reason": "Dieses Turnier gibt es nicht (mehr)."})
        return
    watchers.setdefault(tid, {})[socket] = _session_id(socket)
    try:
        await _broadcast_tournament(tid)

        async def handle(msg: dict) -> None:
            if msg.get("type") != "ping":
                raise ApiError(400, "Das darfst du hier nicht.")
            await rooms.send(socket, {"type": "pong"})

        await rooms.serve(socket, handle)
    except (WebSocketDisconnect, ValueError):
        pass
    finally:
        sockets = watchers.get(tid, {})
        sockets.pop(socket, None)
        if not sockets:
            watchers.pop(tid, None)
        elif chessdb.tournament(tid):
            await _broadcast_tournament(tid)


# ---------- overview, profiles, leaderboard ----------


def _profile(user, viewer_id: int | None) -> dict:
    uid = user["id"]
    own = viewer_id == uid
    r = chessdb.rating(uid)
    recent = []
    for g in chessdb.history(uid, 30, casual=own):
        color = "white" if g["white_id"] == uid else "black"
        theirs = other(color)
        opponent = g[f"{theirs}_name"]
        if not own:  # others only see names that are public anyway
            if g[f"{theirs}_id"] is None:
                opponent = "Gast" if g[f"{theirs}_guest"] else chessdb.GONE
            elif not g[f"{theirs}_public"]:
                opponent = "Privates Konto"
        points = score(g["result"], color)
        recent.append({
            "id": g["id"], "mode": g["mode"], "rated": bool(g["rated"]), "color": color, "opponent": opponent,
            "opponentRating": g[f"{theirs}_rating"], "outcome": {1.0: "win", 0.5: "draw", 0.0: "loss"}[points],
            "reason": g["reason"], "rating": g[f"{color}_rating"], "delta": g[f"{color}_delta"],
            "moves": len(g["moves"].split()), "armageddon": bool(g["armageddon"]), "finishedMs": g["finished_ms"],
        })
    return {
        "name": user["name"],
        "own": own,
        "rating": r["rating"],
        "peak": r["peak"],
        "games": r["games"],
        "wins": r["wins"],
        "losses": r["losses"],
        "draws": r["draws"],
        "winRate": r["wins"] / r["games"] if r["games"] else None,
        "provisional": r["games"] < 30,
        "played": chessdb.counts(uid),
        "medals": chessdb.medals(uid),
        "recent": recent,
    }


@router.get("/me")
async def overview(request: Request):
    session = current_session(request)
    me = None
    if session:
        uid = session["id"]
        active = [
            {"id": m.id, "mode": m.mode, "opponent": (m.black if m.white.user_id == uid else m.white).name}
            for m in matches.values() if m.status == "active" and uid in (m.white.user_id, m.black.user_id)
        ]
        lobby = next((l.id for l in lobbies.values() if l.host.user_id == uid), None)
        t = chessdb.user_tournament(uid)
        me = {**_profile(session, uid), "active": active, "lobby": lobby, "tournament": t["id"] if t else None}
    return {
        "timeControls": list(TIME_CONTROLS),
        "ranked": RANKED_TIME,
        "tournamentTimes": list(TOURNAMENT_TIMES),
        "searching": len(queue.entries),
        "playing": sum(1 for m in matches.values() if m.status == "active"),
        "me": me,
    }


@router.get("/players/{name}")
async def player(name: str, request: Request):
    user = db.user_by_name(name)
    viewer = _session_id(request)
    if not user or (not user["leaderboards"] and viewer != user["id"]):
        raise ApiError(404, "Dieses Profil gibt es nicht oder es ist privat.")
    return _profile(user, viewer)


@router.get("/leaderboard")
async def leaderboard():
    return {"players": [dict(r) for r in chessdb.leaderboard()]}


# ---------- time, restart, housekeeping ----------


def restore() -> None:
    """Running games and tournaments from the database (at start): the clocks go on from the
    last move, everybody counts as disconnected from now on (the reconnect window starts anew)."""
    now = now_ms()
    for row in chessdb.active_games():
        matches[row["id"]] = _match_from_row(row, now)
    for t in chessdb.open_tournaments():
        full = chessdb.tournament(t["id"])
        if full["status"] != "running":
            continue
        bracket = json.loads(full["bracket"])
        for m in bracket["matches"]:
            game = chessdb.game(m["playing"]["id"]) if m["playing"] else None
            if game and game["status"] == "finished":  # ended just before the restart
                _record(full["id"], bracket, m["id"], game["id"], game["result"], now)
                bracket = json.loads(chessdb.tournament(full["id"])["bracket"])
    log.info("chess: %d running games restored", len(matches))


async def tick(now: int | None = None) -> None:
    now = now_ms() if now is None else now
    for match in list(matches.values()):
        if match.tick(now):
            await _finished(match)
    await _queue_tick(now)
    if now - _last["sweep"] >= SWEEP_MS:
        _last["sweep"] = now
        await sweep(now)
    if now - _last["purge"] >= PURGE_MS:
        _last["purge"] = now
        chessdb.purge(now)


async def sweep(now: int) -> None:
    """Lobbies without action or whose host is gone close; a guest gone too long frees the seat;
    finished games leave memory after a while."""
    for lobby in list(lobbies.values()):
        if now - lobby.last_ms > LOBBY_IDLE_MS:
            await _close_lobby(lobby, "Die Lobby war zu lange ohne Aktion.")
        elif lobby.host.gone_ms is not None and now - lobby.host.gone_ms > SEAT_GRACE_MS:
            await _close_lobby(lobby, "Der Host ist gegangen.")
        elif lobby.guest and lobby.guest.gone_ms is not None and now - lobby.guest.gone_ms > SEAT_GRACE_MS:
            lobby.guest, lobby.ready = None, False
            await _broadcast_lobby(lobby)
    for match in list(matches.values()):
        if match.status != "active" and now - (match.finished_ms or now) > KEEP_FINISHED_MS:
            matches.pop(match.id, None)
            for socket in [match.white.socket, match.black.socket, *match.watchers]:
                await rooms.close(socket, {"type": "closed", "finished": True, "reason": "Die Partie ist vorbei."})


async def ticker() -> None:
    while True:
        await asyncio.sleep(TICK_SECONDS)
        try:
            await tick()
        except Exception as err:
            log.error("chess ticker: %s", type(err).__name__)
