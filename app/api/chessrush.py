"""Puzzle Rush (game id "chess-rush", see docs/games.md#schach-puzzles): as many pool puzzles as
possible, one after the other, each a little harder than the last. Three wrong puzzles end the
run; "3" and "5" also end after 3 or 5 minutes, "survival" has no clock. Accounts only.

The clock is the server's: the run started when it was created, a move after the deadline (plus
a short grace for the way over the network) ends the run instead of counting. The score is the
number of puzzles solved, never sent by the browser. Moves go through
POST /api/games/runs/{id}/rush (games.py).
"""

import random

from chesspuzzles import Puzzle, judge, pick, solution, start_view

ID = "chess-rush"
FORMAT = "rush"
MODES = ("free",)
DIFFICULTIES = ("3", "5", "survival")
LIMITS_MS = {"3": 180_000, "5": 300_000, "survival": None}
GRACE_MS = 1500
STRIKES = 3
# survival runs nobody plays any more end after this long (with the score they have)
IDLE_MS = 2 * 3600_000
# the n-th puzzle (0 …) is rated about FIRST + STEP × n, never above TOP
FIRST, STEP, TOP, SPREAD = 500, 45, 2700, 60


def _puzzle(seed: int, index: int, seen: list[str]) -> Puzzle:
    target = min(TOP, FIRST + STEP * index)
    return pick(random.Random(f"{seed}:{index}"), target - SPREAD, target + SPREAD, set(seen))


def new_state(difficulty: str, seed: int) -> dict:
    first = _puzzle(seed, 0, [])
    return {"seed": seed, "limitMs": LIMITS_MS[difficulty], "index": 0, "current": first.as_data(), "moves": [], "solved": 0, "strikes": 0, "log": []}


def deadline(started_ms: int, difficulty: str) -> int | None:
    limit = LIMITS_MS[difficulty]
    return None if limit is None else started_ms + limit


def over(state: dict) -> bool:
    return state["strikes"] >= STRIKES


def _next(state: dict, ok: bool) -> None:
    current = Puzzle.from_data(state["current"])
    state["log"].append({"id": current.id, "rating": current.rating, "ok": ok})
    if ok:
        state["solved"] += 1
    else:
        state["strikes"] += 1
    state["index"] += 1
    state["moves"] = []
    if not over(state):
        state["current"] = _puzzle(state["seed"], state["index"], [e["id"] for e in state["log"]]).as_data()


def move(state: dict, uci: str) -> dict:
    """The answer to a move; `state` is changed in place. On a solved or missed puzzle the next one
    comes along (unless that was the third miss)."""
    current = Puzzle.from_data(state["current"])
    result = judge(current, state["moves"], uci)
    if result["status"] == "right":
        state["moves"] = [*state["moves"], uci]
        return result
    solved = result["status"] == "solved"
    if not solved:
        result["missed"] = solution(current)
    _next(state, solved)
    if not over(state):
        result["next"] = start_view(Puzzle.from_data(state["current"]))
    return result


def view(state: dict, data: dict | None, finished: bool, day: str) -> dict:
    return {
        "format": FORMAT,
        "limitMs": state["limitMs"],
        "solved": state["solved"],
        "strikes": state["strikes"],
        "index": state["index"],
        "log": state["log"],
        "puzzle": None if finished or over(state) else start_view(Puzzle.from_data(state["current"]), state["moves"]),
    }


def exported(state: dict, finished: bool) -> dict:
    return {"geloest": state["solved"], "fehler": state["strikes"], "puzzles": state["log"]}
