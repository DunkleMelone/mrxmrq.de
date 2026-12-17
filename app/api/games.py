"""Routes of the browser games under /api/games/ (see docs/games.md).

Every game played is a run with the server's start time. The browser sends moves (a guess,
a grid, a path, Snake's steering, Pixelsweeper's clicks), the server checks them against the puzzle it keeps and ends
the run itself; scores, times and streaks are never taken from the browser.

Accounts are recognised by their session; guests get a run token with their run (kept in the
browser's local storage, only its HMAC is stored) and no other identity.
"""

import json
import logging
import secrets
import sqlite3
import threading
import time

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StrictBool

import boards
import chessdaily
import chessrush
import daily
import db
import gamedb
import gamify
import minesweeper
import security
import snake
import streaks
import sudoku
import wordle
import zipgame
from errors import ApiError
from limits import Limiter
from web import client_ip, current_session, too_many

log = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/games")

GAMES = {g.ID: g for g in (wordle, sudoku, zipgame, minesweeper, snake, chessdaily, chessrush)}
DAILY_GAMES = ("wordle", "sudoku", "puzzles", "pixelsweeper")
TOKEN_HEADER = "x-run-token"

MINUTE = 60
limits = {
    # new runs per visitor, and guest attempts at the same daily puzzle (IPs stay in memory at
    # most an hour, as the Datenschutzerklärung says)
    "start_ip": Limiter(120, 60 * MINUTE),
    "guest_daily": Limiter(4, 60 * MINUTE),
    # a free Minesweeper is over in seconds and every first click is a new run
    "sweep_ip": Limiter(600, 60 * MINUTE),
}

ACTIVE_MS = 60_000  # someone counts as playing while seen this recently
ENDLESS_IDLE_MS = 2 * 3600_000
FREE_IDLE_MS = 30 * 24 * 3600_000
STATE_MAX = 4096
POOL_SIZE = 5  # free Sudokus kept ready per difficulty

# ---------- request bodies ----------


class RunRef(BaseModel):
    id: str = Field(max_length=32)
    token: str = Field(max_length=64)


class Start(BaseModel):
    mode: str = Field(max_length=16)
    difficulty: str | None = Field(default=None, max_length=16)
    # a guest's earlier run of the same puzzle, to continue it
    resume: RunRef | None = None
    # free Sudoku: start a new one instead of continuing the open one
    new: StrictBool = False
    # only look for the run already going: opening a page must not start the clock
    peek: StrictBool = False
    # Wordle: the run starts with its first word, which counts right away
    guess: str | None = Field(default=None, max_length=16)
    # free Minesweeper: the run starts with its first click, the board is drawn around it
    reveal: int | None = None


class Guess(BaseModel):
    word: str = Field(max_length=16)


class Entries(BaseModel):
    entries: str = Field(max_length=256)  # 9 × 9 or the Malte mode's 16 × 16


class Moves(BaseModel):
    # Sudoku: the player's actions for the replay (sudoku.parse_moves), kept for accounts only
    moves: str | None = Field(default=None, max_length=60_000)


class Solve(Entries, Moves):
    pass


class Check(Entries, Moves):
    # Sudoku: `moves` only matters if the check takes the last heart (the replay of a lost game)
    pass


class Path(BaseModel):
    path: list[int] = Field(max_length=100)


class State(BaseModel):
    state: dict


class Sweep(BaseModel):
    # Minesweeper: `r<cell>` open, `f<cell>` flag, `c<cell>` chord (minesweeper.parse_moves)
    moves: list[str] = Field(max_length=minesweeper.MOVES_MAX)


class ChessMove(BaseModel):
    uci: str | None = Field(default=None, min_length=4, max_length=5)
    # the puzzle of the day: name the piece to move (counts as a hint)
    hint: StrictBool = False


class RushMove(BaseModel):
    uci: str | None = Field(default=None, min_length=4, max_length=5)
    # stop the run now (it keeps its score)
    end: StrictBool = False


class SnakeEnd(BaseModel):
    inputs: str = Field(max_length=60_000)
    ticks: int


# ---------- puzzles ----------

_generating = threading.Lock()


def _make_daily(game_id: str, day: str, lang: str | None = None) -> dict:
    """Today's (or another day's) puzzle of a game: generated once, then read from the database.
    `lang`: Wordle's language besides English (wordle.LANGUAGES)."""
    game = GAMES[game_id]
    key = wordle.daily_key(day, lang) if game is wordle else game.daily_key(day)
    data = gamedb.puzzle(key)
    if data:
        return data
    with _generating:
        data = gamedb.puzzle(key)
        if data:
            return data
        if game is sudoku:
            data, difficulty = sudoku.daily_puzzle(day), sudoku.daily_level(day)
        else:
            _key, difficulty, data = game.new_puzzle("daily", day, lang)
        return gamedb.save_puzzle(key, game_id, difficulty, data)


def _free_sudoku(difficulty: str) -> tuple[str, dict]:
    taken = gamedb.take_from_pool(sudoku.ID, difficulty)
    if taken:
        return taken
    key = sudoku.free_key()
    return key, gamedb.save_puzzle(key, sudoku.ID, difficulty, sudoku.free_puzzle(difficulty))


def prepare() -> None:
    """Generates today's and tomorrow's puzzles and fills the Sudoku pool, so nobody waits."""
    day = daily.today()
    for d in (day, daily.shift(day, 1)):
        for game_id in DAILY_GAMES:
            _make_daily(game_id, d)
        for lang in wordle.LANGUAGES:
            _make_daily(wordle.ID, d, lang)
    for difficulty in sudoku.DIFFICULTIES:
        while gamedb.pool_size(sudoku.ID, difficulty) < POOL_SIZE:
            gamedb.save_puzzle(sudoku.free_key(), sudoku.ID, difficulty, sudoku.free_puzzle(difficulty), taken=False)


def start_preparing() -> None:
    def loop():
        while True:
            try:
                prepare()
                housekeeping()
            except Exception as err:  # never stop the thread; try again later
                log.error("preparing puzzles failed: %s", type(err).__name__)
            time.sleep(10 * MINUTE)

    threading.Thread(target=loop, name="puzzles", daemon=True).start()


_last_cleanup = 0.0


def housekeeping(force: bool = False) -> None:
    """At most once an hour: expired sessions go, unfinished runs count as abandoned, old guest
    runs are deleted."""
    global _last_cleanup
    if not force and time.monotonic() - _last_cleanup < 3600:
        return
    _last_cleanup = time.monotonic()
    now = daily.now_ms()
    db.purge_sessions()
    settle_rushes(now)
    gamedb.abandon_stale(daily.today(), now - ENDLESS_IDLE_MS, now - FREE_IDLE_MS)
    gamedb.purge_guests(now - boards.GUEST_DAYS * 24 * 3600_000)
    gamify.catch_up()


# ---------- runs ----------

_GUEST_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"


def _guest_name() -> str:
    return "Gast · " + "".join(secrets.choice(_GUEST_ALPHABET) for _ in range(4))


def _game(game_id: str):
    game = GAMES.get(game_id)
    if not game:
        raise ApiError(404, "Dieses Spiel gibt es nicht.")
    return game


def _puzzle_of(run: sqlite3.Row) -> dict | None:
    return None if run["game"] == snake.ID else gamedb.puzzle(run["puzzle_key"])


def present(run: sqlite3.Row, token: str | None = None, **extra) -> dict:
    """A run as the browser sees it: its own progress, never the solution before the end."""
    game = GAMES[run["game"]]
    state = json.loads(run["state"])
    finished = run["status"] != "playing"
    now = daily.now_ms()
    today = daily.today()
    puzzle = snake.view(state, finished) if game is snake else game.view(state, _puzzle_of(run), finished, run["day"])
    out = {
        "run": {
            "id": run["id"],
            "game": run["game"],
            "mode": run["mode"],
            "difficulty": run["difficulty"],
            "day": run["day"],
            "status": run["status"],
            "startedAt": run["started_ms"],
            "finishedAt": run["finished_ms"],
            "elapsedMs": (run["finished_ms"] or now) - run["started_ms"],
            "durationMs": run["duration_ms"],
            "score": run["score"],
            "attempts": run["attempts"],
            "mistakes": run["mistakes"],
            "hints": run["hints"],
            "guest": run["user_id"] is None,
            "guestName": run["guest_name"],
        },
        "puzzle": puzzle,
        "today": today,
        "nextAt": daily.start_ms(daily.shift(today, 1)),
        "serverNow": now,
        **extra,
    }
    if token:
        out["run"]["token"] = token
    if run["user_id"] is not None and run["mode"] == "daily":
        out["streak"] = streaks.public(streaks.load(run["user_id"], run["game"]), today)
    if finished and run["user_id"] is not None:
        out["reward"] = gamify.run_reward(run)
    return out


def owned_run(request: Request, run_id: str) -> sqlite3.Row:
    """The run, if the request may act on it: the account's session, or the guest's run token."""
    run = gamedb.run(run_id)
    if run and run["user_id"] is not None:
        session = current_session(request)
        if session and session["id"] == run["user_id"]:
            return run
    elif run:
        token = request.headers.get(TOKEN_HEADER, "")
        if token and security.same_secret(security.hash_secret(token), run["token_hash"]):
            return run
    raise ApiError(404, "Diese Partie gibt es nicht (mehr).")


def playing(run: sqlite3.Row) -> None:
    if run["status"] != "playing":
        raise ApiError(409, "Diese Partie ist schon vorbei.")
    if run["mode"] == "daily" and run["day"] != daily.today():
        # housekeeping() marks it as abandoned
        raise ApiError(409, "Das Rätsel dieses Tages ist abgelaufen. Das neue wartet schon.")


def finish(run: sqlite3.Row, status: str, state: dict, **metrics) -> sqlite3.Row:
    """Ends a run once, with the server's time; a solved daily puzzle counts for the streak in
    the same transaction. Repeated calls (refresh, reconnect) change nothing."""
    now = daily.now_ms()
    metrics.setdefault("duration_ms", now - run["started_ms"])
    with db.transaction():
        if gamedb.finish(run["id"], status, now, state, **metrics):
            if status == "won" and run["mode"] == "daily" and run["user_id"] is not None:
                streaks.record(run["user_id"], run["game"], run["day"])
            # coins, quests and badges (gamify.py); never spoils the result itself
            gamify.run_finished(gamedb.run(run["id"]))
    return gamedb.run(run["id"])


def _guest_resume(ref: RunRef | None, game_id: str, mode: str, key: str | None) -> sqlite3.Row | None:
    if not ref:
        return None
    run = gamedb.run(ref.id)
    if not run or run["user_id"] is not None or run["game"] != game_id or run["mode"] != mode:
        return None
    if not security.same_secret(security.hash_secret(ref.token), run["token_hash"]):
        return None
    if mode == "daily":
        return run if run["puzzle_key"] == key else None
    return run if run["status"] == "playing" else None


@router.post("/{game_id}/start")
def start(game_id: str, body: Start, request: Request):
    """A new run, or the one already going: an account plays each daily puzzle once."""
    game = _game(game_id)
    housekeeping()
    if body.mode not in game.MODES:
        raise ApiError(400, "Diesen Modus gibt es hier nicht.")
    difficulty = None
    if body.mode == "free":
        if body.difficulty not in game.DIFFICULTIES:
            raise ApiError(400, "Unbekannte Schwierigkeit.")
        difficulty = body.difficulty
    # Wordle: English, or another language with its own word of the day (kept as the difficulty)
    lang = wordle.language(body.difficulty) if game is wordle else None
    sweeping = game is minesweeper and body.mode == "free"
    if body.reveal is not None:
        if not sweeping:
            raise ApiError(400, "Nur beim ersten Klick von Pixelsweeper.")
        minesweeper.check_cell(difficulty, body.reveal)
    elif sweeping and not body.peek:
        raise ApiError(400, "Der erste Klick startet das Spiel.")
    if body.guess is not None:
        if game is not wordle:
            raise ApiError(400, "Nur bei Wordle.")
        wordle.check(body.guess, lang)  # a refused word starts nothing and uses up no limit
    session = current_session(request)
    user_id = session["id"] if session else None

    def going(run: sqlite3.Row) -> dict:
        """The run that already exists; a first word from a second tab is its next word."""
        if body.guess is not None and run["status"] == "playing":
            with db.transaction():
                run = _guess(run, body.guess)
        return present(run)

    if game is snake and user_id is None:
        raise ApiError(401, "Ohne Konto zählt Snake nur in deinem Browser.")
    if game is chessrush:
        if user_id is None:
            raise ApiError(401, "Puzzle Rush gibt es mit Konto.")
        settle_rushes(daily.now_ms(), user_id)

    day = daily.today()
    key = (wordle.daily_key(day, lang) if game is wordle else game.daily_key(day)) if body.mode == "daily" else None
    if user_id is not None:
        if body.mode == "daily":
            if run := gamedb.daily_run(user_id, key):
                return going(run)
        elif body.mode == "free":
            if run := gamedb.open_run(user_id, game.ID, "free", difficulty):
                if not body.new:
                    return present(run)
                if game is chessrush:  # a new rush ends the old one with what it had
                    _end_rush(run, json.loads(run["state"]), daily.now_ms())
                else:
                    finish(run, "abandoned", json.loads(run["state"]))
    else:
        if run := _guest_resume(body.resume, game.ID, body.mode, key):
            return going(run)

    if body.peek:
        peeked = {"run": None, "today": day, "nextAt": daily.start_ms(daily.shift(day, 1)), "serverNow": daily.now_ms()}
        if body.mode == "daily" and hasattr(game, "daily_level"):
            peeked["difficulty"] = game.daily_level(day)
        if game is wordle:  # nothing to hide before the first word: an empty board to type on
            peeked["puzzle"] = wordle.view(wordle.initial_state({}), {"lang": lang} if lang else {}, False, day)
        if sweeping:  # nor before the first click, which draws the board
            peeked["puzzle"] = minesweeper.blank(difficulty)
        return peeked

    ip = client_ip(request)
    limiter = limits["sweep_ip" if sweeping else "start_ip"]
    if wait := limiter.blocked(ip):
        raise too_many(wait)
    if user_id is None and key:
        if wait := limits["guest_daily"].blocked(f"{ip}:{key}"):
            raise too_many(wait)
        limits["guest_daily"].hit(f"{ip}:{key}")
    limiter.hit(ip)

    if body.mode == "daily":
        data = _make_daily(game.ID, day, lang)
        difficulty = lang if game is wordle else data.get("difficulty")
        state = game.initial_state(data)
    elif game is sudoku:
        key, data = _free_sudoku(difficulty)
        state = sudoku.initial_state(data)
    elif game is chessrush:  # the clock starts now: the run is created by the start button
        key, state = f"{chessrush.ID}:{secrets.token_hex(8)}", chessrush.new_state(difficulty, secrets.randbits(32))
    elif sweeping:  # the board lives in the run, nobody else plays it
        key, state = f"{minesweeper.ID}:free:{secrets.token_hex(8)}", minesweeper.free_state(difficulty, body.reveal)
    else:  # Snake: a fresh board for every round
        key, state = f"{snake.ID}:{secrets.token_hex(8)}", {"seed": secrets.randbits(32) or 1}

    token = security.new_token()
    run_id = secrets.token_urlsafe(12)
    try:
        run = gamedb.create_run(
            run_id, security.hash_secret(token), game.ID, body.mode, key, difficulty, day, user_id,
            None if user_id is not None else _guest_name(), daily.now_ms(), state,
        )
    except sqlite3.IntegrityError:  # the same account started the daily puzzle twice at once
        return going(gamedb.daily_run(user_id, key))
    if body.guess is not None:
        with db.transaction():
            run = _guess(run, body.guess)
    if sweeping:  # the first click has opened its region: it counts, and it may even have won
        with db.transaction():
            run = _sweep(run, [], clicked=1)
    return present(run, token=token if user_id is None else None)


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request):
    return present(owned_run(request, run_id))


@router.post("/runs/{run_id}/state")
def save_state(run_id: str, body: State, request: Request):
    """Progress of a puzzle (Sudoku entries and notes, the Zip path), to continue elsewhere."""
    with db.transaction():
        run = owned_run(request, run_id)
        playing(run)
        game = GAMES[run["game"]]
        if not hasattr(game, "clean_state"):
            raise ApiError(400, "Dieses Spiel speichert keinen Zwischenstand.")
        state = game.clean_state(body.state, _puzzle_of(run))
        # what only the server writes (Sudoku's hearts) stays as it is
        old = json.loads(run["state"])
        state.update({k: old[k] for k in getattr(game, "SERVER_KEYS", ()) if k in old})
        if len(json.dumps(state)) > STATE_MAX:
            raise ApiError(400, "Der Spielstand ist zu groß.")
        gamedb.save_state(run["id"], state, daily.now_ms())
    return {"ok": True}


@router.post("/runs/{run_id}/give-up")
def give_up(run_id: str, request: Request, body: Moves | None = None):
    """Ends a puzzle without solving it; the solution is shown, it counts as not solved."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] in (snake.ID, chessrush.ID):
            raise ApiError(400, "Dieses Spiel endet von selbst.")
        playing(run)
        state = json.loads(run["state"])
        metrics = {}
        if run["game"] == sudoku.ID and body:
            state.update(_replay(run, body.moves, solved=False))
        if run["game"] == minesweeper.ID:
            metrics["score"], metrics["mistakes"] = minesweeper.figures(state, _puzzle_of(run))
        run = finish(run, "lost", state, **metrics)
    return present(run)


def _replay(run: sqlite3.Row, moves: str | None, solved: bool) -> dict:
    """The replay a finished Sudoku keeps in its state (accounts that record replays), or nothing."""
    if run["user_id"] is None or not moves or not db.user_by_id(run["user_id"])["replays"]:
        return {}
    return sudoku.clean_moves(moves, _puzzle_of(run), daily.now_ms() - run["started_ms"], solved) or {}


# ---------- Wordle ----------


def _guess(run: sqlite3.Row, word: str) -> sqlite3.Row:
    state, outcome = wordle.play(json.loads(run["state"]), _puzzle_of(run), word)
    attempts = len(state["guesses"])
    if outcome:
        return finish(run, outcome, state, attempts=attempts)
    gamedb.save_state(run["id"], state, daily.now_ms(), attempts=attempts)
    return gamedb.run(run["id"])


@router.post("/runs/{run_id}/guess")
def guess(run_id: str, body: Guess, request: Request):
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != wordle.ID:
            raise ApiError(400, "Nur bei Wordle.")
        playing(run)
        run = _guess(run, body.word)
    return present(run)


# per puzzle key (one per language): when it was read, and the rows
_activity_cache: dict[str, tuple[int, list[sqlite3.Row]]] = {}
_activity_lock = threading.Lock()


def _activity_rows(key: str, now: int) -> list[sqlite3.Row]:
    with _activity_lock:
        at, rows = _activity_cache.get(key, (0, []))
        if now - at > 2000:
            rows = gamedb.active_runs(key, now - ACTIVE_MS)
            # yesterday's keys go with the first read of a new day
            for old in [k for k in _activity_cache if k != key and k.rsplit(":", 1)[-1] != key.rsplit(":", 1)[-1]]:
                del _activity_cache[old]
            _activity_cache[key] = (now, rows)
        return rows


@router.get("/wordle/activity")
def activity(request: Request, run: str | None = None, lang: str | None = None):
    """Who is playing today's Wordle (in `lang`): names and colour patterns only, never letters.

    Accounts that keep off the leaderboards and guests are never named (guests are counted).
    Asking with one's own run counts as being there (the page asks every few seconds).
    """
    now = daily.now_ms()
    key = wordle.daily_key(daily.today(), wordle.language(lang))
    viewer = None
    if run:
        try:
            mine = owned_run(request, run)
        except ApiError:
            mine = None
        if mine and mine["puzzle_key"] == key:
            gamedb.touch(mine["id"], now)
            viewer = mine["user_id"] if mine["user_id"] is not None else mine["id"]
    if viewer is None and (session := current_session(request)):
        viewer = session["id"]

    playing_now, done, guests = [], [], 0
    for r in _activity_rows(key, now):
        if r["user_id"] is None:
            if r["status"] == "playing" and r["id"] != viewer:
                guests += 1
            continue
        if not r["listed"] or r["user_id"] == viewer or r["status"] == "abandoned":
            continue
        entry = {"name": r["user_name"], "status": r["status"], "rows": wordle.pattern(json.loads(r["state"]))}
        if r["status"] == "playing":
            playing_now.append((r["seen_ms"], entry))
        else:
            done.append((r["finished_ms"], entry))
    playing_now.sort(key=lambda e: -e[0])
    done.sort(key=lambda e: -e[0])
    return {
        "playing": [e for _, e in playing_now[:30]],
        "finished": [e for _, e in done[:30]],
        "guests": guests,
        "activeMs": ACTIVE_MS,
    }


# ---------- Sudoku ----------


@router.post("/runs/{run_id}/check")
def check(run_id: str, body: Check, request: Request):
    """Marks wrong entries without revealing right ones. Every wrong cell not caught before costs a
    heart and counts as a mistake; the last heart lost ends the Sudoku as lost (sudoku.HEARTS)."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != sudoku.ID:
            raise ApiError(400, "Nur bei Sudoku.")
        playing(run)
        data = _puzzle_of(run)
        state = json.loads(run["state"])
        state["entries"] = sudoku._grid(body.entries, data["givens"])
        wrong = sudoku.wrong_cells(state["entries"], data)
        taken = sudoku.charge(state, wrong)
        counters = {"mistakes": run["mistakes"] + taken, "hints": run["hints"] + 1}
        if sudoku.hearts_left(state):
            gamedb.save_state(run["id"], state, daily.now_ms(), **counters)
            run = gamedb.run(run["id"])
        else:
            state.update(_replay(run, body.moves, solved=False))
            run = finish(run, "lost", state, **counters)
    return present(run, wrong=wrong, heartsTaken=taken)


@router.post("/runs/{run_id}/solve")
def solve_sudoku(run_id: str, body: Solve, request: Request):
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != sudoku.ID:
            raise ApiError(400, "Nur bei Sudoku.")
        playing(run)
        data = _puzzle_of(run)
        entries = sudoku._grid(body.entries, data["givens"])
        state = {**json.loads(run["state"]), "entries": entries}
        if "0" in entries:
            raise ApiError(400, "Es sind noch Felder frei.")
        attempts = (run["attempts"] or 0) + 1
        wrong = entries != data["solution"]
        if wrong:  # counted, so the error is raised after the transaction
            gamedb.save_state(run["id"], state, daily.now_ms(), attempts=attempts)
        else:
            state.update(_replay(run, body.moves, solved=True))
            run = finish(run, "won", state, attempts=attempts)
    if wrong:
        raise ApiError(422, "Noch nicht ganz richtig.")
    return present(run)


REPLAYS_LOCKED = "Die Replays von heute siehst du, sobald du das Tages-Sudoku selbst beendet hast."


def _replays_locked(day: str, session: sqlite3.Row | None) -> bool:
    """Today's replays show the solution: only for those who finished today's Sudoku themselves."""
    if day < daily.today():
        return False
    run = gamedb.daily_run(session["id"], sudoku.daily_key(day)) if session else None
    return not run or run["status"] not in ("won", "lost")


@router.get("/sudoku/replays")
def sudoku_replays(request: Request, mode: str = "daily", day: str | None = None, level: str | None = None):
    """Replays of a day's daily Sudoku, or the latest of free Sudokus (all levels or one)."""
    today = daily.today()
    session = current_session(request)
    if mode == "free":
        if level is not None and level not in sudoku.DIFFICULTIES:
            raise ApiError(400, "Diese Stufe gibt es nicht.")
        rows = gamedb.sudoku_replays_free(level, session["id"] if session else None)
        return {"mode": mode, "today": today, "locked": None, "replays": [_replay_row(r, session) for r in rows]}
    if mode != "daily":
        raise ApiError(400, "Unbekannter Modus.")
    day = day or today
    if len(day) != 10 or not (day[:4] + day[5:7] + day[8:]).isdigit() or day > today:
        raise ApiError(400, "Ungültiger Tag.")
    if _replays_locked(day, session):
        return {"mode": mode, "day": day, "today": today, "locked": REPLAYS_LOCKED, "replays": []}
    rows = gamedb.sudoku_replays_daily(sudoku.daily_key(day), session["id"] if session else None)
    return {"mode": mode, "day": day, "today": today, "locked": None, "replays": [_replay_row(r, session) for r in rows]}


def _replay_row(r: sqlite3.Row, session: sqlite3.Row | None) -> dict:
    return {
        "id": r["id"], "name": r["name"], "mode": r["mode"], "day": r["day"], "difficulty": r["difficulty"],
        "solved": r["status"] == "won", "durationMs": r["duration_ms"], "moves": r["move_count"],
        "mistakes": r["mistakes"], "checks": r["hints"], "me": bool(session and r["user_id"] == session["id"]),
    }


@router.get("/sudoku/replays/{run_id}")
def sudoku_replay(run_id: str, request: Request):
    run = gamedb.run(run_id)
    state = json.loads(run["state"]) if run else {}
    owner = db.user_by_id(run["user_id"]) if run and run["user_id"] is not None else None
    session = current_session(request)
    mine = bool(owner and session and owner["id"] == session["id"])
    if (not run or run["game"] != sudoku.ID or run["status"] not in ("won", "lost") or "moves" not in state
            or not owner or not ((owner["leaderboards"] and owner["replays"]) or mine)):
        raise ApiError(404, "Dieses Replay gibt es nicht.")
    if run["mode"] == "daily" and _replays_locked(run["day"], session):
        raise ApiError(403, REPLAYS_LOCKED)
    data = _puzzle_of(run)
    return {
        "id": run["id"], "name": owner["name"], "mode": run["mode"], "day": run["day"], "difficulty": data["difficulty"],
        "solved": run["status"] == "won", "givens": data["givens"], "solution": data["solution"], "moves": state["moves"],
        "moveCount": state.get("moveCount"), "durationMs": run["duration_ms"], "mistakes": run["mistakes"], "checks": run["hints"],
        # played with hearts (since 13 Nov 2026): the player shows them going
        "hearts": sudoku.HEARTS if "heartsLost" in state else None,
    }


# ---------- Zip ----------


@router.post("/runs/{run_id}/path")
def submit_path(run_id: str, body: Path, request: Request):
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != zipgame.ID:
            raise ApiError(400, "Nur beim Logikrätsel.")
        playing(run)
        data = _puzzle_of(run)
        state = {"path": zipgame._path(body.path, data["size"])}
        attempts = (run["attempts"] or 0) + 1
        problem = zipgame.problem(state["path"], data)
        if problem:  # counted, so the error is raised after the transaction
            gamedb.save_state(run["id"], state, daily.now_ms(), attempts=attempts)
        else:
            run = finish(run, "won", state, attempts=attempts)
    if problem:
        raise ApiError(422, problem)
    return present(run)


@router.post("/runs/{run_id}/hint")
def hint(run_id: str, body: Path, request: Request):
    """The next piece of the path; the drawn path is cut back to its correct start."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != zipgame.ID:
            raise ApiError(400, "Nur beim Logikrätsel.")
        playing(run)
        data = _puzzle_of(run)
        keep, nxt = zipgame.hint(zipgame._path(body.path, data["size"]), data)
        state = {"path": [*body.path[:keep], *nxt]}
        gamedb.save_state(run["id"], state, daily.now_ms(), hints=run["hints"] + 1)
        run = gamedb.run(run["id"])
    return present(run, keep=keep, next=nxt)


# ---------- Pixelsweeper (Minesweeper) ----------


def _sweep(run: sqlite3.Row, moves: list[tuple[str, int]], clicked: int = 0) -> sqlite3.Row:
    """Plays moves on the run; the end counts the mines flagged right and those that went off."""
    data = _puzzle_of(run)
    state, clicks = minesweeper.play(json.loads(run["state"]), data, moves)
    attempts = (run["attempts"] or 0) + clicked + clicks
    if outcome := minesweeper.outcome(state, data):
        found, exploded = minesweeper.figures(state, data)
        return finish(run, outcome, state, attempts=attempts, score=found, mistakes=exploded)
    gamedb.save_state(run["id"], state, daily.now_ms(), attempts=attempts)
    return gamedb.run(run["id"])


@router.post("/runs/{run_id}/sweep")
def sweep(run_id: str, body: Sweep, request: Request):
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != minesweeper.ID:
            raise ApiError(400, "Nur bei Pixelsweeper.")
        playing(run)
        board = minesweeper.board_of(json.loads(run["state"]), _puzzle_of(run))
        run = _sweep(run, minesweeper.parse_moves(body.moves, board))
    return present(run)


# ---------- Snake ----------


@router.post("/runs/{run_id}/end")
def end_snake(run_id: str, body: SnakeEnd, request: Request):
    """Replays the round from its inputs; score and time come from the replay."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != snake.ID:
            raise ApiError(400, "Nur bei Snake.")
        if run["status"] != "playing":
            return present(run)  # sent twice: the first one counted
        state = json.loads(run["state"])
        result = snake.replay(state["seed"], body.inputs, body.ticks, daily.now_ms() - run["started_ms"])
        state = {**state, "ticks": body.ticks, "supers": result["supers"]}
        run = finish(run, "done", state, score=result["score"], duration_ms=result["durationMs"])
    return present(run, result=result)


# ---------- chess puzzles ----------


@router.post("/runs/{run_id}/chess")
def chess_move(run_id: str, body: ChessMove, request: Request):
    """The puzzle of the day: a move (a wrong one is a mistake, the position stays) or a hint."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != chessdaily.ID:
            raise ApiError(400, "Nur beim Schach-Puzzle des Tages.")
        playing(run)
        data = _puzzle_of(run)
        state = json.loads(run["state"])
        now = daily.now_ms()
        if body.hint:
            square = chessdaily.hint_square(state, data)
            gamedb.save_state(run["id"], state, now, hints=(run["hints"] or 0) + 1)
            return present(gamedb.run(run["id"]), hint=square)
        if not body.uci:
            raise ApiError(400, "Hier fehlt der Zug.")
        result = chessdaily.move(state, data, body.uci)
        if result["status"] == "solved":
            run = finish(run, "won", state)
        else:
            counters = {"mistakes": (run["mistakes"] or 0) + 1} if result["status"] == "wrong" else {}
            gamedb.save_state(run["id"], state, now, **counters)
            run = gamedb.run(run["id"])
    return present(run, result=result)


def _end_rush(run: sqlite3.Row, state: dict, at_ms: int) -> sqlite3.Row:
    """Ends a rush with its score; a timed one never counts past its deadline."""
    end = chessrush.deadline(run["started_ms"], run["difficulty"])
    at_ms = min(at_ms, end) if end is not None else at_ms
    return finish(run, "done", state, score=state["solved"], mistakes=state["strikes"], duration_ms=max(0, at_ms - run["started_ms"]))


def settle_rushes(now: int, user_id: int | None = None) -> None:
    """Rush runs whose time is up (or, survival, that nobody plays any more) end with their score."""
    who, args = ("AND user_id = ?", [user_id]) if user_id is not None else ("", [])
    for run in db._all(f"SELECT * FROM runs WHERE game = ? AND status = 'playing' {who}", chessrush.ID, *args):
        end = chessrush.deadline(run["started_ms"], run["difficulty"])
        if (end is not None and now > end + chessrush.GRACE_MS) or (end is None and now - run["seen_ms"] > chessrush.IDLE_MS):
            with db.transaction():
                _end_rush(run, json.loads(run["state"]), now if end is None else end)


@router.post("/runs/{run_id}/rush")
def rush_move(run_id: str, body: RushMove, request: Request):
    """Puzzle Rush: a move, or stopping. A move after the deadline ends the run instead."""
    with db.transaction():
        run = owned_run(request, run_id)
        if run["game"] != chessrush.ID:
            raise ApiError(400, "Nur bei Puzzle Rush.")
        if run["status"] != "playing":
            return present(run, result={"status": "over"})
        state = json.loads(run["state"])
        now = daily.now_ms()
        end = chessrush.deadline(run["started_ms"], run["difficulty"])
        if end is not None and now > end + chessrush.GRACE_MS:
            return present(_end_rush(run, state, end), result={"status": "time"})
        if body.end:
            return present(_end_rush(run, state, now), result={"status": "ended"})
        if not body.uci:
            raise ApiError(400, "Hier fehlt der Zug.")
        result = chessrush.move(state, body.uci)
        if chessrush.over(state):
            run = _end_rush(run, state, now)
        else:
            gamedb.save_state(run["id"], state, now, score=state["solved"], mistakes=state["strikes"])
            run = gamedb.run(run["id"])
    return present(run, result=result)


# ---------- statistics ----------


def _daily_stats(runs: list[sqlite3.Row]) -> dict:
    done = [r for r in runs if r["mode"] == "daily" and r["status"] != "playing"]
    won = [r for r in done if r["status"] == "won"]
    times = [r["duration_ms"] for r in won if r["duration_ms"] is not None]
    return {
        "played": len(done),
        "won": len(won),
        "winRate": round(100 * len(won) / len(done)) if done else None,
        "bestMs": min(times) if times else None,
        "averageMs": round(sum(times) / len(times)) if times else None,
        "history": [
            {"day": r["day"], "status": r["status"], "durationMs": r["duration_ms"], "attempts": r["attempts"],
             "mistakes": r["mistakes"], "hints": r["hints"]}
            for r in done[:30]
        ],
    }


def _sweeper_stats(rows: list[sqlite3.Row]) -> dict:
    """Pixelsweeper over all games, daily and free (both need no guess, so a level is a level)."""
    def total(column: str, statuses: tuple[str, ...], level: str | None = None) -> int:
        return sum(r[column] or 0 for r in rows if r["status"] in statuses and level in (None, r["difficulty"]))

    def average(level: str | None = None) -> int | None:
        wins = total("games", ("won",), level)
        return round(total("total_ms", ("won",), level) / wins) if wins else None

    played = total("games", ("won", "lost", "abandoned"))
    won = total("games", ("won",))
    return {
        "played": played,
        "won": won,
        "lost": total("games", ("lost",)),
        "abandoned": total("games", ("abandoned",)),
        "winRate": round(100 * won / played) if played else None,
        # time spent in games that were played to their end
        "totalMs": total("total_ms", ("won", "lost")),
        "averageMs": average(),
        "found": total("found", ("won", "lost")),
        "exploded": total("exploded", ("won", "lost")),
        "levels": {
            level: {
                "played": total("games", ("won", "lost", "abandoned"), level),
                "won": total("games", ("won",), level),
                "bestMs": min((r["best_ms"] for r in rows if r["status"] == "won" and r["difficulty"] == level), default=None),
                "averageMs": average(level),
            }
            for level in minesweeper.DIFFICULTIES
        },
    }


@router.get("/{game_id}/stats")
def stats(game_id: str, request: Request):
    """The player's own numbers: streak, results over time and personal bests."""
    game = _game(game_id)
    session = current_session(request)
    if not session:
        raise ApiError(401, "Mit einem Konto siehst du hier deine Statistik.")
    runs = gamedb.user_runs(session["id"], game.ID)
    out: dict = {"game": game.ID}
    if "daily" in game.MODES:
        out["streak"] = streaks.public(streaks.load(session["id"], game.ID), daily.today())
        out["daily"] = _daily_stats(runs)
    if game is wordle:
        won = [r for r in runs if r["status"] == "won"]
        out["distribution"] = [sum(1 for r in won if r["attempts"] == n) for n in range(1, wordle.TRIES + 1)]
    if game is sudoku:
        free = [r for r in runs if r["mode"] == "free" and r["status"] != "playing"]
        out["free"] = {
            level: {
                "played": sum(1 for r in free if r["difficulty"] == level),
                "won": sum(1 for r in free if r["difficulty"] == level and r["status"] == "won"),
                "bestMs": min((r["duration_ms"] for r in free if r["difficulty"] == level and r["status"] == "won"), default=None),
            }
            for level in sudoku.DIFFICULTIES
        }
    if game is minesweeper:
        out["minesweeper"] = _sweeper_stats(gamedb.run_totals(session["id"], game.ID))
    if game is chessrush:
        done = [r for r in runs if r["status"] == "done"]
        out["rush"] = {
            mode: {
                "games": sum(1 for r in done if r["difficulty"] == mode),
                "best": max((r["score"] for r in done if r["difficulty"] == mode), default=None),
                "recent": [{"score": r["score"], "at": r["finished_ms"]} for r in done if r["difficulty"] == mode][:10],
            }
            for mode in chessrush.DIFFICULTIES
        }
    if game is snake:
        done = [r for r in runs if r["status"] == "done"]
        out["snake"] = {
            "games": len(done),
            "bestScore": max((r["score"] for r in done), default=None),
            "longestMs": max((r["duration_ms"] for r in done), default=None),
            "averageScore": round(sum(r["score"] for r in done) / len(done), 1) if done else None,
            "recent": [{"score": r["score"], "durationMs": r["duration_ms"], "at": r["finished_ms"]} for r in done[:10]],
        }
    return out


@router.get("/today")
def today_overview(request: Request):
    """For the games page: today's day and, for accounts, what they have played today."""
    today = daily.today()
    session = current_session(request)
    games = {}
    for game_id in DAILY_GAMES:
        game = GAMES[game_id]
        entry: dict = {"key": game.daily_key(today)}
        if session:
            run = gamedb.daily_run(session["id"], game.daily_key(today))
            if game is wordle:  # either language: a solved one first, then the one going
                found = [r for r in (run, *(gamedb.daily_run(session["id"], wordle.daily_key(today, lang)) for lang in wordle.LANGUAGES)) if r]
                run = min(found, key=lambda r: ("won", "playing").index(r["status"]) if r["status"] in ("won", "playing") else 2, default=None)
            entry["status"] = run["status"] if run else None
            entry["streak"] = streaks.public(streaks.load(session["id"], game_id), today)["current"]
        games[game_id] = entry
    return {"today": today, "nextAt": daily.start_ms(daily.shift(today, 1)), "games": games}


# ---------- leaderboards ----------


@router.get("/{game_id}/boards")
def game_boards(game_id: str):
    game = _game(game_id)
    return {"boards": [boards.meta(b) for b in boards.for_game(game.ID)], "today": daily.today()}


@router.get("/boards/{board_id}")
def board(board_id: str, request: Request, day: str | None = None, run: str | None = None):
    found = boards.BY_ID.get(board_id)
    if not found:
        raise ApiError(404, "Diese Bestenliste gibt es nicht.")
    today = daily.today()
    day = day or today
    if len(day) != 10 or not (day[:4] + day[5:7] + day[8:]).isdigit() or day > today:
        raise ApiError(400, "Ungültiger Tag.")
    if (oldest := boards.oldest_day(found, today)) and day < oldest:
        raise ApiError(400, "So weit zurück gibt es keine Gäste-Ergebnisse.")
    session = current_session(request)
    return boards.ranking(found, day, me_user=session["id"] if session else None, me_run=run[:32] if run else None)


# ---------- for the account export ----------


def _exported_state(run: sqlite3.Row) -> dict:
    state = json.loads(run["state"])
    game = GAMES.get(run["game"])
    return game.exported(state, run["status"] != "playing") if hasattr(game, "exported") else state


def export(user_id: int) -> dict:
    return {
        "partien": [
            {"spiel": r["game"], "modus": r["mode"], "tag": r["day"], "schwierigkeit": r["difficulty"], "status": r["status"],
             "gestartetMs": r["started_ms"], "beendetMs": r["finished_ms"], "dauerMs": r["duration_ms"], "punkte": r["score"],
             "versuche": r["attempts"], "fehler": r["mistakes"], "hinweise": r["hints"], "spielstand": _exported_state(r)}
            for r in gamedb.user_runs(user_id, limit=100_000)
        ],
        "serien": [
            {"spiel": s["game"], "aktuell": s["current"], "beste": s["best"], "gesamt": s["total"], "zuletzt": s["last_day"]}
            for s in gamedb.user_streaks(user_id)
        ],
    }
