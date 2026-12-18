"""Chess puzzles (see docs/games.md#schach-puzzles): the classics, the pool and the rated puzzles.

Two sources:

- **Classics** (chess-puzzles.json, built and checked by scripts/build-chess-puzzles.py): famous
  mates, free to try again and again, stateless: the browser sends the solver's moves so far.
- **The pool** (chess-puzzle-pool.tsv, from the Lichess puzzle database, CC0, built by
  scripts/build-chess-pool.py): rated tactics for the puzzle of the day (chessdaily.py), Puzzle
  Rush (chessrush.py) and the rated puzzles here. A pool puzzle starts one move earlier: the
  opponent's move, then the solver answers it.

The browser has no chess rules, as in the games: it gets positions and legal moves and sends
moves in UCI; `judge` decides. Every solving move is the only good one, except that any mate
counts.

**Rated puzzles** (accounts only): every account has a puzzle rating (Elo against the puzzle's
own rating, elo.py) and a path of levels and tiers drawn from it in the browser. One attempt is
open at a time and asking for the next puzzle returns it again, so a hard one cannot be skipped
for free; the first wrong move fails it.
"""

import bisect
import json
import os
import random
from dataclasses import dataclass

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

import daily
import db
import elo
from chessrules import Position
from errors import ApiError
from limits import Limiter
from web import client_ip, current_session, too_many

router = APIRouter(prefix="/api/chess/puzzles")
HERE = os.path.dirname(__file__)


@dataclass(frozen=True)
class Puzzle:
    id: str
    fen: str
    # pool: the opponent's move first, then the solution; classics: the solution only
    moves: tuple[str, ...]
    setup: bool
    rating: int | None = None
    themes: tuple[str, ...] = ()

    @property
    def line(self) -> tuple[str, ...]:
        return self.moves[1:] if self.setup else self.moves

    @property
    def color(self) -> str:
        """The solver's colour: the side to move after the opponent's move."""
        white = self.fen.split()[1] == "w"
        return "white" if white != self.setup else "black"

    def as_data(self) -> dict:
        return {"id": self.id, "fen": self.fen, "moves": list(self.moves), "setup": self.setup, "rating": self.rating, "themes": list(self.themes)}

    @staticmethod
    def from_data(data: dict) -> "Puzzle":
        return Puzzle(data["id"], data["fen"], tuple(data["moves"]), data["setup"], data.get("rating"), tuple(data.get("themes", ())))


def _position(puzzle: Puzzle, played: list[str] = ()) -> Position:
    """The position after the opponent's first move and `played` solver moves with their replies."""
    position = Position(fen=puzzle.fen)
    if puzzle.setup:
        position.push(puzzle.moves[0])
    line = puzzle.line
    for step in range(len(played)):
        position.push(line[2 * step])
        position.push(line[2 * step + 1])
    return position


def start_view(puzzle: Puzzle, played: list[str] = ()) -> dict:
    """What the browser shows: the position before the opponent's move and that move (to play it
    on the board), the solver's colour and the position to solve with its legal moves."""
    setup = None
    if puzzle.setup:
        before = Position(fen=puzzle.fen)
        setup = {"uci": puzzle.moves[0], "san": before.push(puzzle.moves[0])}
    position = _position(puzzle, played)
    return {
        "id": puzzle.id,
        "rating": puzzle.rating,
        "themes": list(puzzle.themes),
        "fen": puzzle.fen,
        "setup": setup,
        "color": puzzle.color,
        "moves": (len(puzzle.line) + 1) // 2,
        "played": position.san[1 if puzzle.setup else 0 :],
        "position": position.view(legal=True),
    }


def judge(puzzle: Puzzle, played: list[str], uci: str) -> dict:
    """The solver's next move after `played` (earlier right moves). `right` comes with the
    opponent's reply, `solved` ends the puzzle, `wrong` leaves the position as it was."""
    line = puzzle.line
    step = len(played)
    if step * 2 >= len(line):
        raise ApiError(409, "Das Puzzle ist schon gelöst.")
    position = _position(puzzle, played)
    before = position.view(legal=True)
    san = position.push(uci)  # ApiError if not legal
    if position.board.is_checkmate() or (uci == line[2 * step] and 2 * step + 1 == len(line)):
        return {"status": "solved", "san": san, "position": position.view(legal=False)}
    if uci != line[2 * step]:
        return {"status": "wrong", "san": san, "position": before}
    reply = line[2 * step + 1]
    reply_san = position.push(reply)
    return {"status": "right", "san": san, "reply": {"uci": reply, "san": reply_san}, "position": position.view(legal=True)}


def solution(puzzle: Puzzle) -> dict:
    """The whole solution from the position to solve: UCI and SAN."""
    position = _position(puzzle)
    return {"line": list(puzzle.line), "san": [position.push(m) for m in puzzle.line]}


def hint(puzzle: Puzzle, played: list[str]) -> str:
    """The square of the piece that makes the next solving move."""
    return puzzle.line[2 * len(played)][:2]


# ---------- classics ----------

with open(os.path.join(HERE, "chess-puzzles.json"), encoding="utf-8") as f:
    CLASSICS: dict[int, dict] = {p["id"]: p for p in json.load(f)}
_CLASSIC_PUZZLES = {pid: Puzzle(str(pid), p["fen"], tuple(p["line"]), False) for pid, p in CLASSICS.items()}

# the first classic of the day; from then on one a day, in turn
FIRST_DAY = "2026-12-17"


def daily_id(day: str) -> int:
    ids = sorted(CLASSICS)
    return ids[(daily.number(day, FIRST_DAY) - 1) % len(ids)]


# ---------- the pool ----------


def _load_pool() -> list[Puzzle]:
    path = os.path.join(HERE, "chess-puzzle-pool.tsv")
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            pid, fen, moves, rating, themes = line.rstrip("\n").split("\t")
            out.append(Puzzle(pid, fen, tuple(moves.split()), True, int(rating), tuple(themes.split())))
    out.sort(key=lambda p: (p.rating, p.id))
    return out


POOL = _load_pool()
_RATINGS = [p.rating for p in POOL]
POOL_BY_ID = {p.id: p for p in POOL}


def pick(rng: random.Random, low: int, high: int, exclude: set[str] | frozenset = frozenset()) -> Puzzle:
    """A random pool puzzle rated `low` … `high`; the range widens until one is left that is not
    in `exclude`."""
    for widen in range(0, 3000, 100):
        a = bisect.bisect_left(_RATINGS, low - widen)
        b = bisect.bisect_right(_RATINGS, high + widen)
        choices = [p for p in POOL[a:b] if p.id not in exclude] if exclude else POOL[a:b]
        if choices:
            return rng.choice(choices)
    raise ApiError(503, "Gerade gibt es keine passenden Puzzles.")


limits = {"move_ip": Limiter(600, 15 * 60), "next_ip": Limiter(300, 15 * 60)}


def _limit(request: Request, name: str) -> None:
    ip = client_ip(request)
    if wait := limits[name].blocked(ip):
        raise too_many(wait)
    limits[name].hit(ip)


class MovesBody(BaseModel):
    # the solver's moves so far, the newest last (UCI)
    moves: list[str] = Field(min_length=1, max_length=8)


class MoveBody(BaseModel):
    uci: str = Field(min_length=4, max_length=5)


# ---------- rated puzzles ----------

START = 1000
# a puzzle a little around the own rating: mostly solvable, sometimes a stretch
SPREAD_LOW, SPREAD_HIGH = 100, 150


def _account(request: Request):
    session = current_session(request)
    if not session:
        raise ApiError(401, "Gewertete Puzzles gibt es mit Konto.")
    return session


def _rating(user_id: int):
    return db._one("SELECT * FROM chess_puzzle_ratings WHERE user_id = ?", user_id)


def _open_attempt(user_id: int):
    return db._one("SELECT * FROM chess_puzzle_attempts WHERE user_id = ? AND status = 'open'", user_id)


def _attempt_puzzle(row) -> Puzzle:
    return Puzzle.from_data(json.loads(row["puzzle"]))


def _profile(user_id: int) -> dict:
    r = _rating(user_id)
    recent = db._all(
        """SELECT puzzle_id, puzzle_rating, status, delta, rating_before, finished_ms FROM chess_puzzle_attempts
           WHERE user_id = ? AND status != 'open' ORDER BY id DESC LIMIT 30""",
        user_id,
    )
    return {
        "rating": r["rating"] if r else START,
        "peak": r["peak"] if r else START,
        "solved": r["solved"] if r else 0,
        "failed": r["failed"] if r else 0,
        "streak": r["streak"] if r else 0,
        "bestStreak": r["best_streak"] if r else 0,
        "provisional": (r["solved"] + r["failed"] if r else 0) < elo.PROVISIONAL,
        "recent": [
            {"id": a["puzzle_id"], "puzzleRating": a["puzzle_rating"], "won": a["status"] == "won", "delta": a["delta"],
             "rating": a["rating_before"] + (a["delta"] or 0), "at": a["finished_ms"]}
            for a in recent
        ],
        "open": _open_attempt(user_id) is not None,
    }


def _attempt_view(row) -> dict:
    puzzle = _attempt_puzzle(row)
    return {"attempt": row["id"], **start_view(puzzle, json.loads(row["moves"]))}


@router.get("/rated")
async def rated_profile(request: Request):
    return _profile(_account(request)["id"])


@router.post("/rated/next")
async def rated_next(request: Request):
    """The open puzzle, or a new one near the own rating that the account has not had yet."""
    user_id = _account(request)["id"]
    with db.transaction():
        if row := _open_attempt(user_id):
            return _attempt_view(row)
        _limit(request, "next_ip")
        r = _rating(user_id)
        rating = r["rating"] if r else START
        seen = {row["puzzle_id"] for row in db._all("SELECT puzzle_id FROM chess_puzzle_attempts WHERE user_id = ?", user_id)}
        rng = random.Random()
        target = rating + rng.randint(-SPREAD_LOW, SPREAD_HIGH)
        puzzle = pick(rng, target - 50, target + 50, seen)
        cur = db._run(
            """INSERT INTO chess_puzzle_attempts (user_id, puzzle_id, puzzle, puzzle_rating, rating_before, status, moves, started_ms)
               VALUES (?, ?, ?, ?, ?, 'open', '[]', ?)""",
            user_id, puzzle.id, json.dumps(puzzle.as_data()), puzzle.rating, rating, daily.now_ms(),
        )
        return _attempt_view(db._one("SELECT * FROM chess_puzzle_attempts WHERE id = ?", cur.lastrowid))


def _settle(user_id: int, row, won: bool) -> dict:
    """Ends the open attempt once and moves the rating; in the caller's transaction."""
    r = _rating(user_id)
    rating = r["rating"] if r else START
    played = (r["solved"] + r["failed"]) if r else 0
    delta = elo.change(rating, row["puzzle_rating"], 1.0 if won else 0.0, played)
    now = daily.now_ms()
    cur = db._run(
        "UPDATE chess_puzzle_attempts SET status = ?, delta = ?, finished_ms = ? WHERE id = ? AND status = 'open'",
        "won" if won else "lost", delta, now, row["id"],
    )
    if cur.rowcount != 1:
        raise ApiError(409, "Dieses Puzzle ist schon vorbei.")
    streak = ((r["streak"] if r else 0) + 1) if won else 0
    db._run(
        """INSERT INTO chess_puzzle_ratings (user_id, rating, peak, solved, failed, streak, best_streak, updated_ms)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET rating = excluded.rating, peak = MAX(peak, excluded.rating),
               solved = solved + excluded.solved, failed = failed + excluded.failed, streak = excluded.streak,
               best_streak = MAX(best_streak, excluded.streak), updated_ms = excluded.updated_ms""",
        user_id, rating + delta, max(START, rating + delta), int(won), int(not won), streak, streak, now,
    )
    return {"delta": delta, "rating": rating + delta}


@router.post("/rated/move")
async def rated_move(body: MoveBody, request: Request):
    user_id = _account(request)["id"]
    _limit(request, "move_ip")
    with db.transaction():
        row = _open_attempt(user_id)
        if not row:
            raise ApiError(409, "Gerade ist kein Puzzle offen.")
        puzzle = _attempt_puzzle(row)
        played = json.loads(row["moves"])
        result = judge(puzzle, played, body.uci)
        if result["status"] == "right":
            db._run("UPDATE chess_puzzle_attempts SET moves = ? WHERE id = ?", json.dumps([*played, body.uci]), row["id"])
            return result
        rated = _settle(user_id, row, won=result["status"] == "solved")
        return {**result, **rated, "solution": solution(puzzle)}


@router.get("/rated/leaderboard")
async def rated_leaderboard():
    rows = db._all(
        """SELECT u.name, r.rating, r.peak, r.solved, r.failed FROM chess_puzzle_ratings r JOIN users u ON u.id = r.user_id
           WHERE u.leaderboards = 1 AND r.solved + r.failed >= 10 ORDER BY r.rating DESC, r.solved DESC, u.name LIMIT 50"""
    )
    return {"players": [dict(r) for r in rows]}


def export(user_id: int) -> dict:
    r = _rating(user_id)
    rows = db._all(
        "SELECT puzzle_id, puzzle_rating, rating_before, status, delta, started_ms, finished_ms FROM chess_puzzle_attempts WHERE user_id = ? ORDER BY id",
        user_id,
    )
    return {
        "wertung": dict(r) if r else None,
        "versuche": [
            {"puzzle": a["puzzle_id"], "puzzleWertung": a["puzzle_rating"], "wertungVorher": a["rating_before"], "status": a["status"],
             "aenderung": a["delta"], "gestartetMs": a["started_ms"], "beendetMs": a["finished_ms"]}
            for a in rows
        ],
    }


# ---------- classics (stateless) ----------


def _classic(pid: int) -> tuple[dict, Puzzle]:
    if pid not in CLASSICS:
        raise ApiError(404, "Dieses Puzzle gibt es nicht.")
    return CLASSICS[pid], _CLASSIC_PUZZLES[pid]


def _summary(p: dict) -> dict:
    return {"id": p["id"], "name": p["name"], "source": p["source"], "mate": p["mate"], "color": _CLASSIC_PUZZLES[p["id"]].color}


@router.get("")
async def list_puzzles():
    return {"puzzles": [_summary(p) for p in CLASSICS.values()], "daily": daily_id(daily.today()), "pool": len(POOL)}


@router.get("/{pid:int}")
async def get_puzzle(pid: int):
    data, puzzle = _classic(pid)
    return {**_summary(data), "position": start_view(puzzle)["position"]}


def _check(puzzle: Puzzle, moves: list[str]) -> dict:
    """Checks the newest of the solver's moves; earlier ones must be the solution's."""
    played = moves[:-1]
    for step, move in enumerate(played):
        if 2 * step >= len(puzzle.line) or move != puzzle.line[2 * step]:
            raise ApiError(400, "Dieser Weg ist nicht die Lösung.")
    return judge(puzzle, played, moves[-1])


@router.post("/{pid:int}/moves")
async def check_moves(pid: int, body: MovesBody, request: Request):
    _limit(request, "move_ip")
    _data, puzzle = _classic(pid)
    return _check(puzzle, body.moves)


@router.get("/{pid:int}/solution")
async def classic_solution(pid: int):
    _data, puzzle = _classic(pid)
    return solution(puzzle)


# Replaying the puzzles missed in Puzzle Rush, unrated. Only puzzles from the account's own finished
# runs: a pool puzzle by id for anyone would give away the solution of a puzzle in a running Rush,
# a rated attempt or the daily (their ids are shown).

REPLAY_RUNS = 200


def _replayable(request: Request, pid: str) -> Puzzle:
    session = current_session(request)
    if not session:
        raise ApiError(401, "Puzzle Rush gibt es mit Konto.")
    puzzle = POOL_BY_ID.get(pid)
    if puzzle:
        rows = db._all(
            "SELECT state FROM runs WHERE game = 'chess-rush' AND user_id = ? AND status != 'playing' ORDER BY started_ms DESC LIMIT ?",
            session["id"], REPLAY_RUNS,
        )
        if any(entry.get("id") == pid for row in rows for entry in json.loads(row["state"]).get("log", [])):
            return puzzle
    raise ApiError(404, "Dieses Puzzle kannst du nicht nachspielen.")


@router.get("/replay/{pid}")
async def replay_start(pid: str, request: Request):
    return start_view(_replayable(request, pid))


@router.post("/replay/{pid}/moves")
async def replay_moves(pid: str, body: MovesBody, request: Request):
    _limit(request, "move_ip")
    return _check(_replayable(request, pid), body.moves)


@router.get("/replay/{pid}/solution")
async def replay_solution(pid: str, request: Request):
    return solution(_replayable(request, pid))
