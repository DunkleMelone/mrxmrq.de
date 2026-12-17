"""Builds the rated chess puzzle pool api/chess-puzzle-pool.tsv (see docs/games.md#schach-puzzles).

    pip install zstandard chess
    python3 scripts/build-chess-pool.py <lichess_db_puzzle.csv.zst>

<lichess_db_puzzle.csv.zst>  the puzzle database of Lichess, https://database.lichess.org/#puzzles
                             (released under CC0: free to use, change and pass on)

The pool feeds the puzzle of the day, the rated puzzles and Puzzle Rush. It takes well-liked,
often played puzzles with a settled rating (Lichess rates each one like a player, by the
attempts to solve it), at most PER_BUCKET in every 50 rating points from 400 to 2950, so every
level has enough of them. Puzzles of more than MAX_PLIES half-moves are left out: on a phone a
long line is no fun.

One puzzle per line, tab separated: id, FEN, moves (UCI), rating, themes. As in the Lichess
file, the FEN is the position before the opponent's move and the first move is that move; the
solver answers it. Every solving move is the only good one, except that any mate counts.
"""

import csv
import io
import os
import sys

import chess
import zstandard

OUT = os.path.join(os.path.dirname(__file__), "..", "api", "chess-puzzle-pool.tsv")
LOW, HIGH, STEP = 400, 3000, 50
PER_BUCKET = 400
MAX_PLIES = 8
MIN_PLAYS = 500
MIN_POPULARITY = 90
MAX_DEVIATION = 80


def main(path: str) -> None:
    buckets: dict[int, list[list[str]]] = {}
    seen = 0
    with open(path, "rb") as raw:
        reader = csv.reader(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(raw), encoding="utf-8"))
        header = next(reader)
        col = {name: i for i, name in enumerate(header)}
        for row in reader:
            seen += 1
            rating = int(row[col["Rating"]])
            if not LOW <= rating < HIGH:
                continue
            if int(row[col["RatingDeviation"]]) > MAX_DEVIATION or int(row[col["Popularity"]]) < MIN_POPULARITY:
                continue
            if int(row[col["NbPlays"]]) < MIN_PLAYS:
                continue
            moves = row[col["Moves"]].split()
            if len(moves) > MAX_PLIES or len(moves) < 2:
                continue
            bucket = buckets.setdefault((rating - LOW) // STEP, [])
            if len(bucket) < PER_BUCKET:
                bucket.append([row[col["PuzzleId"]], row[col["FEN"]], " ".join(moves), str(rating), row[col["Themes"]]])
            if seen % 500_000 == 0:
                print(f"{seen:>9} read, {sum(map(len, buckets.values()))} taken", file=sys.stderr)
    taken = [p for key in sorted(buckets) for p in buckets[key]]
    # every line must be legal from its position (a broken row would break a run)
    for pid, fen, moves, _rating, _themes in taken:
        board = chess.Board(fen)
        for uci in moves.split():
            move = chess.Move.from_uci(uci)
            if move not in board.legal_moves:
                raise SystemExit(f"{pid}: {uci} is not legal")
            board.push(move)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        for line in taken:
            f.write("\t".join(line) + "\n")
    print(f"{len(taken)} puzzles from {seen} ({min(buckets)} … {max(buckets)} buckets)", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
