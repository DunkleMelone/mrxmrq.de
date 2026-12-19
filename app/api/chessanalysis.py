"""Game review with Stockfish: every position of a finished game is evaluated, every move is graded
by how much of its winning chance it gave away, and both players get an accuracy.

Stockfish (GPL-3.0-or-later) is a separate program on the server, spoken to over UCI by python-chess;
nothing of it reaches the browser. Where it lives: STOCKFISH_PATH, else `stockfish` on the PATH
(the Docker image installs Alpine's package). Without it the review is just not offered.

The grading follows Lichess' published formulas: centipawns become a winning chance (0–100 %)
for the side to move, a move loses the difference, and a move's accuracy falls off exponentially
with that loss. A game's accuracy is the mean over the player's moves.
"""

import math
import os
import shutil
import threading
from collections.abc import Callable

import chess
import chess.engine

# per position: the depth to reach, and how long it may take at most (whichever comes first)
DEPTH = int(os.environ.get("CHESS_ANALYSIS_DEPTH", "16"))
SECONDS = float(os.environ.get("CHESS_ANALYSIS_SECONDS", "0.3"))
# a long game gets less time per position, so a review never takes much more than this
BUDGET = float(os.environ.get("CHESS_ANALYSIS_BUDGET", "45"))
VERSION = 1

# grades from the winning chance a move gave away (percentage points), best first
GRADES = ("best", "excellent", "good", "inaccuracy", "mistake", "blunder")
# a move is graded by the first limit its loss stays under. Lichess compares 0.1 / 0.2 / 0.3 on
# its −1 … +1 scale (`winningChances` in modules/tree/src/main/Advice.scala): 5 / 10 / 15 points here
LIMITS = (("excellent", 2), ("good", 5), ("inaccuracy", 10), ("mistake", 15))

MATE = 100_000

# one engine at a time: the server has few cores, and a second review waits its turn
lock = threading.Lock()


def engine_path() -> str | None:
    return os.environ.get("STOCKFISH_PATH") or shutil.which("stockfish")


def available() -> bool:
    path = engine_path()
    return bool(path and os.path.exists(path))


def win_chance(cp: int) -> float:
    """White's winning chance in percent for an evaluation in centipawns (White's view)."""
    cp = max(-MATE, min(MATE, cp))
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def move_accuracy(loss: float) -> float:
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * loss) - 3.1669))


def grade(loss: float, best: bool) -> str:
    """The engine's own move is 'best'; otherwise the grade below the first limit the loss stays under."""
    if best:
        return "best"
    for name, limit in LIMITS:
        if loss < limit:
            return name
    return "blunder"


def _terminal(board: chess.Board) -> dict | None:
    """The evaluation of a position without moves: mate, or a draw."""
    if board.is_checkmate():
        return {"cp": -MATE if board.turn == chess.WHITE else MATE, "mate": 0, "best": None, "bestSan": None}
    if board.is_game_over(claim_draw=False):
        return {"cp": 0, "mate": None, "best": None, "bestSan": None}
    return None


def _evaluate(engine, board: chess.Board, seconds: float) -> dict:
    info = engine.analyse(board, chess.engine.Limit(depth=DEPTH, time=seconds))
    score = info["score"].white()
    pv = info.get("pv") or []
    best = pv[0] if pv else None
    return {
        "cp": score.score(mate_score=MATE),
        "mate": score.mate(),
        "best": best.uci() if best else None,
        "bestSan": board.san(best) if best else None,
    }


def review(moves: list[str], open_engine: Callable[[], object]) -> dict:
    """The review of a game given as UCI moves from the start position."""
    board = chess.Board()
    seconds = max(0.05, min(SECONDS, BUDGET / (len(moves) + 1)))
    positions = []
    engine = open_engine()
    try:
        for i in range(len(moves) + 1):
            positions.append(_terminal(board) or _evaluate(engine, board, seconds))
            if i < len(moves):
                board.push_uci(moves[i])
    finally:
        engine.quit()

    graded = []
    totals = {"white": [], "black": []}
    counts = {c: {g: 0 for g in GRADES} for c in ("white", "black")}
    for i, uci in enumerate(moves):
        color = "white" if i % 2 == 0 else "black"
        before = win_chance(positions[i]["cp"])
        after = win_chance(positions[i + 1]["cp"])
        if color == "black":
            before, after = 100 - before, 100 - after
        loss = max(0.0, before - after)
        name = grade(loss, uci == positions[i]["best"])
        graded.append({"grade": name, "loss": round(loss, 1)})
        totals[color].append(move_accuracy(loss))
        counts[color][name] += 1

    return {
        "version": VERSION,
        "depth": DEPTH,
        "positions": positions,
        "moves": graded,
        "accuracy": {c: round(sum(v) / len(v), 1) if v else None for c, v in totals.items()},
        "counts": counts,
    }


def stockfish():
    engine = chess.engine.SimpleEngine.popen_uci(engine_path())
    engine.configure({"Threads": 1, "Hash": 32})
    return engine
