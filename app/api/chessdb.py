"""Queries for chess: games, Elo ratings and tournaments (tables of migration 3 in db.py).

A game's result is stored exactly once: finish() ends it with `UPDATE … WHERE status = 'active'`
and applies the rating changes in the same transaction, so a repeated or concurrent finish
changes nothing. Times are milliseconds since the epoch.
"""

import json
import sqlite3

import db
import elo
import gamify
import rewards
from chessgame import Match
from chessrules import score
from db import _all, _one, _run

GONE = "Gelöschtes Konto"
GUEST_DAYS = 7
DAY_MS = 24 * 3600 * 1000

_NAMES = f"""
    COALESCE(w.name, g.white_guest, '{GONE}') AS white_name,
    COALESCE(b.name, g.black_guest, '{GONE}') AS black_name,
    COALESCE(w.leaderboards, 0) AS white_public, COALESCE(b.leaderboards, 0) AS black_public"""
_JOIN = "LEFT JOIN users w ON w.id = g.white_id LEFT JOIN users b ON b.id = g.black_id"


# ---------- ratings ----------


def rating(user_id: int) -> dict:
    """The account's rating row; new players start at elo.START (stored with their first rated game)."""
    row = _one("SELECT * FROM chess_ratings WHERE user_id = ?", user_id)
    if row:
        return dict(row)
    return {"user_id": user_id, "rating": elo.START, "peak": elo.START, "games": 0, "wins": 0, "losses": 0, "draws": 0}


def _apply(user_id: int, before: dict, delta: int, points: float, at_ms: int) -> None:
    new = before["rating"] + delta
    win, loss, draw = int(points == 1), int(points == 0), int(points == 0.5)
    _run(
        """INSERT INTO chess_ratings (user_id, rating, peak, games, wins, losses, draws, updated_ms)
           VALUES (?, ?, ?, 1, ?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET rating = excluded.rating, peak = MAX(peak, excluded.rating),
               games = games + 1, wins = wins + excluded.wins, losses = losses + excluded.losses,
               draws = draws + excluded.draws, updated_ms = excluded.updated_ms""",
        user_id, new, max(elo.START, new), win, loss, draw, at_ms,
    )


def leaderboard(limit: int = 50) -> list[sqlite3.Row]:
    """Accounts with at least one rated game that show up on leaderboards; ties: more games first."""
    return _all(
        """SELECT u.name, r.rating, r.peak, r.games, r.wins, r.losses, r.draws FROM chess_ratings r
           JOIN users u ON u.id = r.user_id WHERE u.leaderboards = 1 AND r.games > 0
           ORDER BY r.rating DESC, r.games DESC, u.name COLLATE NOCASE LIMIT ?""",
        limit,
    )


# ---------- games ----------


def insert_game(match: Match) -> None:
    """Stores a new game; with a stake every side pays it in the same transaction (or nothing is stored)."""
    with db.transaction():
        _insert(match)
        gamify.take_stakes("chess", match.id, [match.white.user_id, match.black.user_id], match.stake, match.created_ms, match.pledges)
        match.pot = gamify.pot_of("chess", match.id)


def _insert(match: Match) -> None:
    w, b = match.white, match.black
    base = match.base_ms or {}
    _run(
        """INSERT INTO chess_games (id, mode, rated, status, white_id, black_id, white_guest, black_guest,
               white_token, black_token, white_base_ms, black_base_ms, inc_ms, white_ms, black_ms,
               white_rating, black_rating, tournament_id, slot, armageddon, created_ms)
           VALUES (?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        match.id, match.mode, int(match.rated), w.user_id, b.user_id,
        w.name if w.guest else None, b.name if b.guest else None, w.token_hash, b.token_hash,
        base.get("white"), base.get("black"), match.inc_ms, match.clock.get("white"), match.clock.get("black"),
        w.rating, b.rating, match.tournament, match.slot, int(match.armageddon), match.created_ms,
    )


def save_moves(match: Match) -> None:
    _run(
        "UPDATE chess_games SET moves = ?, white_ms = ?, black_ms = ? WHERE id = ? AND status = 'active'",
        " ".join(match.position.uci), match.clock.get("white"), match.clock.get("black"), match.id,
    )


def _reward_seats(match: Match) -> list[dict]:
    """Who gets coins: both sides of a game with enough moves; a side that left gets none."""
    plies = len(match.position.uci)
    seats = []
    for color in ("white", "black"):
        points = score(match.result, color)
        outcome = "win" if points == 1 else "draw" if points == 0.5 else "loss"
        left = outcome == "loss" and match.reason in ("abandoned", "noshow")
        seats.append({
            "user_id": match.side(color).user_id, "outcome": outcome,
            "eligible": plies >= rewards.MATCHES["chess"]["min_plies"] and not left,
        })
    return seats


def finish(match: Match) -> bool:
    """Stores the end of the game and, for rated games, both rating changes (also written to the
    match's sides). False if the game had already been finished: then nothing changes."""
    with db.transaction():
        cur = _run(
            """UPDATE chess_games SET status = ?, result = ?, reason = ?, moves = ?, white_ms = ?, black_ms = ?,
                   finished_ms = ? WHERE id = ? AND status = 'active'""",
            match.status, match.result, match.reason, " ".join(match.position.uci),
            match.clock.get("white"), match.clock.get("black"), match.finished_ms, match.id,
        )
        if cur.rowcount != 1:
            return False
        w, b = match.white.user_id, match.black.user_id
        if match.rated and match.status == "finished" and w and b and db.user_by_id(w) and db.user_by_id(b):
            rw, rb = rating(w), rating(b)
            points = score(match.result, "white")
            dw = elo.change(rw["rating"], rb["rating"], points, rw["games"])
            dbl = elo.change(rb["rating"], rw["rating"], 1 - points, rb["games"])
            _apply(w, rw, dw, points, match.finished_ms)
            _apply(b, rb, dbl, 1 - points, match.finished_ms)
            _run(
                "UPDATE chess_games SET white_rating = ?, black_rating = ?, white_delta = ?, black_delta = ? WHERE id = ?",
                rw["rating"], rb["rating"], dw, dbl, match.id,
            )
            match.white.rating, match.white.delta = rw["rating"], dw
            match.black.rating, match.black.delta = rb["rating"], dbl
        if match.status == "finished":
            gamify.match_finished("chess", match.id, match.mode, _reward_seats(match), match.finished_ms)
        winner = None if match.status != "finished" or match.result == "1/2-1/2" else match.white if match.result == "1-0" else match.black
        gamify.settle_stakes("chess", match.id, [winner.user_id] if winner else [], match.finished_ms or 0)
    match.stored = True
    return True


def game(game_id: str) -> sqlite3.Row | None:
    return _one(f"SELECT g.*, {_NAMES} FROM chess_games g {_JOIN} WHERE g.id = ?", game_id)


def analysis(game_id: str, version: int) -> dict | None:
    """The stored review of a game, if there is one of this version."""
    row = _one("SELECT data FROM chess_analyses WHERE game_id = ?", game_id)
    data = json.loads(row["data"]) if row else None
    return data if data and data.get("version") == version else None


def save_analysis(game_id: str, data: dict, at_ms: int) -> None:
    _run(
        "INSERT INTO chess_analyses (game_id, data, created_ms) VALUES (?, ?, ?) "
        "ON CONFLICT(game_id) DO UPDATE SET data = excluded.data, created_ms = excluded.created_ms",
        game_id, json.dumps(data, separators=(",", ":")), at_ms,
    )


def active_games() -> list[sqlite3.Row]:
    return _all(f"SELECT g.*, {_NAMES} FROM chess_games g {_JOIN} WHERE g.status = 'active' ORDER BY g.created_ms")


def history(user_id: int, limit: int = 20, casual: bool = True) -> list[sqlite3.Row]:
    """Finished games of the account, newest first (aborted ones carry no result and are left out);
    without casual games for others' eyes."""
    return _all(
        f"""SELECT g.*, {_NAMES} FROM chess_games g {_JOIN}
            WHERE (g.white_id = ? OR g.black_id = ?) AND g.status = 'finished' AND (? OR g.mode != 'casual')
            ORDER BY g.finished_ms DESC LIMIT ?""",
        user_id, user_id, int(casual), limit,
    )


def counts(user_id: int) -> dict[str, int]:
    """Finished games per mode."""
    rows = _all(
        "SELECT mode, COUNT(*) AS n FROM chess_games WHERE (white_id = ? OR black_id = ?) AND status = 'finished' GROUP BY mode",
        user_id, user_id,
    )
    return {r["mode"]: r["n"] for r in rows}


# ---------- tournaments ----------


def create_tournament(tid: str, name: str, host_id: int, base_ms: int, inc_ms: int, rated: bool, seeding: str, at_ms: int) -> None:
    _run(
        """INSERT INTO chess_tournaments (id, name, host_id, base_ms, inc_ms, rated, seeding, created_ms)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        tid, name, host_id, base_ms, inc_ms, int(rated), seeding, at_ms,
    )


def tournament(tid: str) -> sqlite3.Row | None:
    return _one(
        "SELECT t.*, COALESCE(u.name, ?) AS host_name FROM chess_tournaments t LEFT JOIN users u ON u.id = t.host_id WHERE t.id = ?",
        GONE, tid,
    )


def open_tournaments() -> list[sqlite3.Row]:
    return _all("SELECT id FROM chess_tournaments WHERE status IN ('lobby', 'running')")


def entrants(tid: str) -> list[sqlite3.Row]:
    return _all(
        """SELECT e.*, COALESCE(u.name, ?) AS name FROM chess_entrants e LEFT JOIN users u ON u.id = e.user_id
           WHERE e.tournament_id = ? ORDER BY e.joined_ms, e.id""",
        GONE, tid,
    )


def add_entrant(tid: str, user_id: int, rating_now: int, at_ms: int) -> int:
    return _run(
        "INSERT INTO chess_entrants (tournament_id, user_id, rating, joined_ms) VALUES (?, ?, ?, ?)",
        tid, user_id, rating_now, at_ms,
    ).lastrowid


def remove_entrant(tid: str, user_id: int) -> None:
    _run("DELETE FROM chess_entrants WHERE tournament_id = ? AND user_id = ?", tid, user_id)


def remove_entrant_id(entrant_id: int) -> None:
    _run("DELETE FROM chess_entrants WHERE id = ?", entrant_id)


def user_tournament(user_id: int) -> sqlite3.Row | None:
    """The account's tournament that is still open or running, if any."""
    return _one(
        """SELECT t.* FROM chess_tournaments t JOIN chess_entrants e ON e.tournament_id = t.id
           WHERE e.user_id = ? AND t.status IN ('lobby', 'running') LIMIT 1""",
        user_id,
    )


def start_tournament(tid: str, bracket: dict, seeds: list[int], at_ms: int) -> bool:
    with db.transaction():
        cur = _run(
            "UPDATE chess_tournaments SET status = 'running', bracket = ?, started_ms = ? WHERE id = ? AND status = 'lobby'",
            json.dumps(bracket), at_ms, tid,
        )
        if cur.rowcount != 1:
            return False
        for i, entrant in enumerate(seeds, start=1):
            _run("UPDATE chess_entrants SET seed = ? WHERE id = ?", i, entrant)
    return True


def save_bracket(tid: str, bracket: dict) -> None:
    _run("UPDATE chess_tournaments SET bracket = ? WHERE id = ?", json.dumps(bracket), tid)


def finish_tournament(tid: str, bracket: dict, places: dict[int, int], at_ms: int) -> None:
    with db.transaction():
        _run(
            "UPDATE chess_tournaments SET status = 'finished', bracket = ?, finished_ms = ? WHERE id = ? AND status = 'running'",
            json.dumps(bracket), at_ms, tid,
        )
        for entrant, place in places.items():
            _run("UPDATE chess_entrants SET place = ? WHERE id = ?", place, entrant)
        users = {r["id"]: r["user_id"] for r in _all("SELECT id, user_id FROM chess_entrants WHERE tournament_id = ?", tid)}
        gamify.tournament_finished("chess", tid, [(users.get(e), p) for e, p in places.items()], at_ms)


def delete_tournament(tid: str) -> None:
    _run("DELETE FROM chess_tournaments WHERE id = ? AND status = 'lobby'", tid)


def medals(user_id: int) -> dict[str, int]:
    rows = _all(
        """SELECT e.place, COUNT(*) AS n FROM chess_entrants e JOIN chess_tournaments t ON t.id = e.tournament_id
           WHERE e.user_id = ? AND t.status = 'finished' AND e.place <= 3 GROUP BY e.place""",
        user_id,
    )
    return {str(r["place"]): r["n"] for r in rows}


# ---------- housekeeping and export ----------


def purge(now_ms: int) -> None:
    """Games with a guest go 7 days after their end, aborted games (no result) after a day,
    tournaments that never started after a day."""
    _run(
        "DELETE FROM chess_games WHERE (white_guest IS NOT NULL OR black_guest IS NOT NULL) AND status != 'active' AND finished_ms < ?",
        now_ms - GUEST_DAYS * DAY_MS,
    )
    _run("DELETE FROM chess_games WHERE status = 'aborted' AND finished_ms < ?", now_ms - DAY_MS)
    _run("DELETE FROM chess_tournaments WHERE status = 'lobby' AND created_ms < ?", now_ms - DAY_MS)


def export(user_id: int) -> dict:
    r = rating(user_id)
    games = _all(
        f"""SELECT g.*, {_NAMES} FROM chess_games g {_JOIN}
            WHERE (g.white_id = ? OR g.black_id = ?) AND g.status != 'active' ORDER BY g.created_ms""",
        user_id, user_id,
    )

    def entry(g: sqlite3.Row) -> dict:
        color = "weiss" if g["white_id"] == user_id else "schwarz"
        mine, theirs = ("white", "black") if color == "weiss" else ("black", "white")
        return {
            "id": g["id"], "modus": g["mode"], "gewertet": bool(g["rated"]), "farbe": color, "gegner": g[f"{theirs}_name"],
            "ergebnis": g["result"], "grund": g["reason"], "zuege": g["moves"], "wertungVorher": g[f"{mine}_rating"],
            "wertungAenderung": g[f"{mine}_delta"], "turnier": g["tournament_id"], "gestartetMs": g["created_ms"],
            "beendetMs": g["finished_ms"],
        }

    tournaments = _all(
        """SELECT t.id, t.name, t.status, e.seed, e.place, e.joined_ms FROM chess_entrants e
           JOIN chess_tournaments t ON t.id = e.tournament_id WHERE e.user_id = ? ORDER BY e.joined_ms""",
        user_id,
    )
    return {
        "wertung": {k: r[k] for k in ("rating", "peak", "games", "wins", "losses", "draws")},
        "partien": [entry(g) for g in games],
        "turniere": [dict(t) for t in tournaments],
    }
