"""Builds the chess puzzles api/chess-puzzles.json (see docs/games.md#schach-puzzles).

    cd app && api/.venv/bin/python scripts/build-chess-puzzles.py

Every puzzle is a forced mate. A puzzle is either a position from a famous game (the moves of the
game up to the puzzle and the rest of the game as its solution) or a classic mating pattern set up
as a position (the solution is searched). The script checks each one with python-chess:

- the solution forces mate in exactly `mate` moves, no faster mate exists;
- every move of the solver on the way is the only one that still mates in time, so the server can
  refuse every other move; only the mating move itself may have alternatives (any mate counts);
- every reply of the defender in the solution holds out as long as possible.

Run it again after changing PUZZLES; the ids stay the same as long as the order does.
"""

import json
import os
import sys

import chess

OUT = os.path.join(os.path.dirname(__file__), "..", "api", "chess-puzzles.json")
MAX_MATE = 3

# name: [German, English]; either `game` (SAN from the start) + `line` (the solution in SAN),
# or `fen` (solution searched)
PUZZLES = [
    # --- mate in 1 ---
    {
        "name": ["Grundreihenmatt", "Back-rank mate"],
        "fen": "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1",
    },
    {
        "name": ["Ersticktes Matt", "Smothered mate"],
        "fen": "6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1",
    },
    {
        "name": ["Narrenmatt", "Fool’s mate"],
        "game": "f3 e5 g4",
        "line": "Qh4#",
    },
    {
        "name": ["Schäfermatt", "Scholar’s mate"],
        "game": "e4 e5 Bc4 Nc6 Qh5 Nf6",
        "line": "Qxf7#",
    },
    {
        "name": ["Arabisches Matt", "Arabian mate"],
        "fen": "7k/R7/5N2/8/8/8/8/K7 w - - 0 1",
    },
    {
        "name": ["Schwalbenschwanzmatt", "Swallow’s tail mate"],
        "fen": "3rkr2/8/3P4/8/7Q/8/8/6K1 w - - 0 1",
    },
    {
        "name": ["Englund-Gambit-Falle", "Englund Gambit trap"],
        "game": "d4 e5 dxe5 Nc6 Nf3 Qe7 Bf4 Qb4+ Bd2 Qxb2 Bc3 Bb4 Qd2 Bxc3 Qxc3",
        "line": "Qc1#",
    },
    {
        "name": ["Budapester Falle", "Budapest trap"],
        "game": "d4 Nf6 c4 e5 dxe5 Ng4 Bf4 Nc6 Nf3 Bb4+ Nbd2 Qe7 a3 Ngxe5 axb4",
        "line": "Nd3#",
    },
    {
        "name": ["Damianos Matt", "Damiano’s mate"],
        "fen": "5rk1/5p2/6P1/7Q/8/8/8/6K1 w - - 0 1",
    },
    {
        "name": ["Matt mit dem König", "Mate with the king"],
        "source": "Edward Lasker – George Thomas, London 1912",
        "game": "d4 e6 Nf3 f5 Nc3 Nf6 Bg5 Be7 Bxf6 Bxf6 e4 fxe4 Nxe4 b6 Ne5 O-O Bd3 Bb7 Qh5 Qe7 Qxh7+ Kxh7 Nxf6+ Kh6 Neg4+ Kg5 h4+ Kf4 g3+ Kf3 Be2+ Kg2 Rh2+ Kg1",
        "line": "Kd2#",
    },
    # --- mate in 2 ---
    {
        "name": ["Damenopfer auf der e-Linie", "Queen sacrifice on the e-file"],
        "fen": "3r2k1/2q2ppp/8/8/8/8/4QPPP/4R1K1 w - - 0 1",
    },
    {
        "name": ["Seekadettenmatt", "Légal’s mate"],
        "game": "e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6 Nxe5 Bxd1",
        "line": "Bxf7+ Ke7 Nd5#",
    },
    {
        "name": ["Philidors Erbe", "Philidor’s legacy"],
        "fen": "4r2k/6pp/7N/3Q4/8/8/6PP/6K1 w - - 0 1",
    },
    {
        "name": ["Bodens Matt", "Boden’s mate"],
        "fen": "2kr3r/pp1n1ppp/2n5/8/5B2/5Q2/PPP2PPP/R4BK1 w - - 0 1",
    },
    {
        "name": ["Blackburne-Shilling-Gambit", "Blackburne Shilling Gambit"],
        "game": "e4 e5 Nf3 Nc6 Bc4 Nd4 Nxe5 Qg5 Nxf7 Qxg2 Rf1 Qxe4+ Be2",
        "line": "Nf3#",
    },
    {
        "name": ["Die Opernpartie", "The Opera Game"],
        "source": "Paul Morphy – Herzog Karl & Graf Isouard, Paris 1858",
        "game": "e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7",
        "line": "Qb8+ Nxb8 Rd8#",
    },
    {
        "name": ["Die Unsterbliche", "The Immortal Game"],
        "source": "Adolf Anderssen – Lionel Kieseritzky, London 1851",
        "game": "e4 e5 f4 exf4 Bc4 Qh4+ Kf1 b5 Bxb5 Nf6 Nf3 Qh6 d3 Nh5 Nh4 Qg5 Nf5 c6 g4 Nf6 Rg1 cxb5 h4 Qg6 h5 Qg5 Qf3 Ng8 Bxf4 Qf6 Nc3 Bc5 Nd5 Qxb2 Bd6 Bxg1 e5 Qxa1+ Ke2 Na6 Nxg7+ Kd8",
        "line": "Qf6+ Nxf6 Be7#",
    },
    # --- mate in 3 ---
    {
        "name": ["Anastasias Matt", "Anastasia’s mate"],
        "fen": "5rk1/5ppp/8/3N3Q/8/4R3/1q3PPP/6K1 w - - 0 1",
    },
    {
        "name": ["Réti gegen Tartakower", "Réti vs Tartakower"],
        "source": "Richard Réti – Savielly Tartakower, Wien 1910",
        "game": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Qd3 e5 dxe5 Qa5+ Bd2 Qxe5 O-O-O Nxe4",
        "line": "Qd8+ Kxd8 Bg5+ Kc7 Bd8#",
    },
]


def mates(board: chess.Board, n: int) -> bool:
    """The side to move mates in at most `n` moves, whatever the other side does."""
    for move in board.legal_moves:
        if n == 1 and not board.gives_check(move):
            continue
        board.push(move)
        try:
            if board.is_checkmate() or (n > 1 and not board.is_game_over() and holds_not(board, n - 1)):
                return True
        finally:
            board.pop()
    return False


def holds_not(board: chess.Board, n: int) -> bool:
    """Every reply of the side to move loses to a mate in at most `n`."""
    for move in board.legal_moves:
        board.push(move)
        try:
            if not mates(board, n):
                return False
        finally:
            board.pop()
    return True


def winning(board: chess.Board, n: int) -> list[chess.Move]:
    """The moves of the side to move that mate in at most `n`."""
    found = []
    for move in board.legal_moves:
        board.push(move)
        if board.is_checkmate() or (n > 1 and not board.is_game_over() and holds_not(board, n - 1)):
            found.append(move)
        board.pop()
    return found


def depth(board: chess.Board) -> int | None:
    for n in range(1, MAX_MATE + 1):
        if mates(board, n):
            return n
    return None


def check(board: chess.Board, line: list[chess.Move], n: int, name: str) -> None:
    """Fails unless `line` is a mate in exactly `n` with a single solving move up to the mate."""
    board = board.copy()
    for step in range(n):
        left = n - step
        if mates(board, left - 1) if left > 1 else False:
            raise SystemExit(f"{name}: a faster mate exists at move {step + 1}")
        good = winning(board, left)
        move = line[2 * step]
        if move not in good:
            raise SystemExit(f"{name}: {board.san(move)} does not mate in {left}")
        if left > 1 and len(good) > 1:
            others = ", ".join(board.san(m) for m in good if m != move)
            raise SystemExit(f"{name}: move {step + 1} is not unique (also {others})")
        board.push(move)
        if left == 1:
            if not board.is_checkmate():
                raise SystemExit(f"{name}: the line does not end in mate")
            return
        reply = line[2 * step + 1]
        # the defender holds out: after the reply a faster mate than left - 1 is impossible
        board.push(reply)
        if left - 2 >= 1 and mates(board, left - 2):
            raise SystemExit(f"{name}: the reply {reply} gives up faster")
        board.pop()
        board.push(reply)


def searched(board: chess.Board, n: int, name: str) -> list[chess.Move]:
    """The solution of a set-up position: the unique solving move, then the reply after which the
    next solving move is unique too."""
    board = board.copy()
    line: list[chess.Move] = []
    for step in range(n):
        left = n - step
        good = winning(board, left)
        if left == 1:
            line.append(good[0])
            return line
        if len(good) != 1:
            raise SystemExit(f"{name}: {len(good)} solving moves at move {step + 1}")
        board.push(good[0])
        line.append(good[0])
        replies = []
        for reply in board.legal_moves:
            board.push(reply)
            hold = not (left - 2 >= 1 and mates(board, left - 2))
            unique = len(winning(board, left - 1)) == 1 or left - 1 == 1
            board.pop()
            if hold and unique:
                replies.append(reply)
        if not replies:
            raise SystemExit(f"{name}: no reply keeps the solution unique after move {step + 1}")
        # a capture first: it is the reply most people look at
        replies.sort(key=lambda m: (not board.is_capture(m), m.uci()))
        board.push(replies[0])
        line.append(replies[0])
    return line


def main() -> None:
    out = []
    for i, spec in enumerate(PUZZLES, 1):
        name = spec["name"][0]
        board = chess.Board(spec["fen"]) if "fen" in spec else chess.Board()
        for san in spec.get("game", "").split():
            board.push_san(san)
        n = depth(board)
        if n is None:
            raise SystemExit(f"{name}: no mate in {MAX_MATE}")
        if "line" in spec:
            probe = board.copy()
            line = [probe.push_san(san) for san in spec["line"].split()]
            if (len(line) + 1) // 2 != n:
                raise SystemExit(f"{name}: the line is {(len(line) + 1) // 2} moves, the mate {n}")
        else:
            line = searched(board, n, name)
        check(board, line, n, name)
        probe = board.copy()
        san = []
        for move in line:
            san.append(probe.san(move))
            probe.push(move)
        out.append(
            {
                "id": i,
                "name": spec["name"],
                "source": spec.get("source"),
                "fen": board.fen(),
                "mate": n,
                "line": [m.uci() for m in line],
            }
        )
        print(f"{i:>2} {name}: mate in {n}: {' '.join(san)}", file=sys.stderr)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
