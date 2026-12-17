"""The chess puzzle of the day (game id "chess-daily", see docs/games.md#schach-puzzles).

One pool puzzle a day, the same for everyone, drawn with the day's secret random numbers like the
other daily puzzles and stored with the day, so a later pool never changes it. It gets harder over
the week (Monday easy, Sunday hard, like the daily Sudoku). A wrong move counts as a mistake and
the position stays, so the puzzle can still be solved; the hint names the piece to move. Moves go
through POST /api/games/runs/{id}/chess (games.py).
"""

import daily
from chesspuzzles import Puzzle, judge, pick, solution, start_view
from errors import ApiError

ID = "chess-daily"
FORMAT = "chess"
MODES = ("daily",)
FIRST_DAY = "2026-12-17"

# Monday … Sunday: puzzle ratings
BANDS = ((900, 1200), (1100, 1400), (1300, 1600), (1500, 1800), (1700, 2000), (1900, 2200), (2100, 2400))


def daily_key(day: str) -> str:
    return f"{ID}:{day}"


def daily_level(day: str) -> str:
    low, high = BANDS[daily.weekday(day)]
    return f"{low}-{high}"


def new_puzzle(mode: str, day: str, difficulty: str | None) -> tuple[str, str | None, dict]:
    low, high = BANDS[daily.weekday(day)]
    puzzle = pick(daily.rng(daily_key(day)), low, high)
    return daily_key(day), daily_level(day), {"format": FORMAT, "difficulty": daily_level(day), "puzzle": puzzle.as_data()}


def initial_state(data: dict) -> dict:
    return {"moves": []}


def puzzle_of(data: dict) -> Puzzle:
    return Puzzle.from_data(data["puzzle"])


def move(state: dict, data: dict, uci: str) -> dict:
    """The answer to a move; `state` is changed in place when it was right."""
    result = judge(puzzle_of(data), state["moves"], uci)
    if result["status"] != "wrong":
        state["moves"] = [*state["moves"], uci]
    return result


def hint_square(state: dict, data: dict) -> str:
    puzzle = puzzle_of(data)
    if 2 * len(state["moves"]) >= len(puzzle.line):
        raise ApiError(409, "Das Puzzle ist schon gelöst.")
    return puzzle.line[2 * len(state["moves"])][:2]


def view(state: dict, data: dict, finished: bool, day: str) -> dict:
    """While playing: the position after the right moves so far. Once over: the start and the
    solution, for the browser to play through."""
    puzzle = puzzle_of(data)
    return {
        "format": FORMAT,
        "number": daily.number(day, FIRST_DAY),
        **start_view(puzzle, [] if finished else state["moves"]),
        "solution": solution(puzzle) if finished else None,
    }
