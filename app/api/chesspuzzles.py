"""Chess puzzles: find the forced mate (see docs/games.md#schach-puzzles).

The puzzles come from chess-puzzles.json, built and checked by scripts/build-chess-puzzles.py:
each is a position, the number of moves to mate and the solution in UCI (the solver's moves and
the defender's replies in turn). The browser has no chess rules, as in the games: it sends the
solver's moves so far and gets back whether the last one was right, the defender's reply, the new
position and its legal moves. Nothing is stored: progress stays in the browser.

Every solving move on the way is the only one that mates in time (the build script checks it), so
any other move is wrong; a mate is always right, even another one than the solution's.
"""

import json
import os

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

import daily
from chessrules import Position
from errors import ApiError
from limits import Limiter
from web import client_ip, too_many

router = APIRouter(prefix="/api/chess/puzzles")

with open(os.path.join(os.path.dirname(__file__), "chess-puzzles.json"), encoding="utf-8") as f:
    PUZZLES: dict[int, dict] = {p["id"]: p for p in json.load(f)}

# the first daily puzzle; from then on one a day, in turn
FIRST_DAY = "2026-12-17"

limits = {"move_ip": Limiter(600, 15 * 60)}


def daily_id(day: str) -> int:
    ids = sorted(PUZZLES)
    return ids[(daily.number(day, FIRST_DAY) - 1) % len(ids)]


def _puzzle(pid: int) -> dict:
    puzzle = PUZZLES.get(pid)
    if not puzzle:
        raise ApiError(404, "Dieses Puzzle gibt es nicht.")
    return puzzle


def _color(puzzle: dict) -> str:
    return "white" if puzzle["fen"].split()[1] == "w" else "black"


def _summary(puzzle: dict) -> dict:
    return {
        "id": puzzle["id"],
        "name": puzzle["name"],
        "source": puzzle["source"],
        "mate": puzzle["mate"],
        "color": _color(puzzle),
    }


@router.get("")
async def list_puzzles():
    return {"puzzles": [_summary(p) for p in PUZZLES.values()], "daily": daily_id(daily.today())}


@router.get("/{pid}")
async def get_puzzle(pid: int):
    puzzle = _puzzle(pid)
    return {**_summary(puzzle), "position": Position(fen=puzzle["fen"]).view(legal=True)}


class MovesBody(BaseModel):
    # the solver's moves so far, the newest last (UCI)
    moves: list[str] = Field(min_length=1, max_length=8)


@router.post("/{pid}/moves")
async def check_moves(pid: int, body: MovesBody, request: Request):
    """Checks the solver's newest move. Earlier moves must be the solution's (the browser only
    sends on after a right move). Answers `right` (with the defender's reply), `solved` or `wrong`
    (the position stays before the wrong move, so it can be tried again)."""
    ip = client_ip(request)
    if wait := limits["move_ip"].blocked(ip):
        raise too_many(wait)
    limits["move_ip"].hit(ip)
    puzzle = _puzzle(pid)
    line = puzzle["line"]
    if len(body.moves) > puzzle["mate"]:
        raise ApiError(400, "Das Puzzle ist schon gelöst.")
    position = Position(fen=puzzle["fen"])
    for step, move in enumerate(body.moves[:-1]):
        if move != line[2 * step]:
            raise ApiError(400, "Dieser Weg ist nicht die Lösung.")
        position.push(line[2 * step])
        position.push(line[2 * step + 1])
    step = len(body.moves) - 1
    before = position.view(legal=True)
    san = position.push(body.moves[-1])  # ApiError if the move is not legal
    if position.board.is_checkmate():
        return {"status": "solved", "san": san, "position": position.view(legal=False)}
    if body.moves[-1] != line[2 * step]:
        return {"status": "wrong", "san": san, "position": before}
    reply = line[2 * step + 1]
    reply_san = position.push(reply)
    return {"status": "right", "san": san, "reply": {"uci": reply, "san": reply_san}, "position": position.view(legal=True)}


@router.get("/{pid}/solution")
async def solution(pid: int):
    """The whole solution, for "show the solution" and hints (the browser shows only what was asked)."""
    puzzle = _puzzle(pid)
    position = Position(fen=puzzle["fen"])
    san = [position.push(move) for move in puzzle["line"]]
    return {"line": puzzle["line"], "san": san}
