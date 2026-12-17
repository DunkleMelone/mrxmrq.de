"""Chess puzzles: every puzzle is a forced mate as stored, and the API checks moves.

    cd app/api && .venv/bin/python -m unittest -v test_chesspuzzles
"""

import os
import secrets
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("ACCOUNTS_PEPPER", secrets.token_hex(32))
os.environ.setdefault("ACCOUNTS_DB", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ.setdefault("COOKIE_SECURE", "0")
os.environ.setdefault("QUIZ_MEDIA_DIR", os.path.join(tempfile.mkdtemp(), "quiz-media"))
os.environ.setdefault("GAMES_PREPARE", "0")

import chess  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import chesspuzzles  # noqa: E402
import db  # noqa: E402
import main  # noqa: E402

ANASTASIA = 18  # mate in 3: Ne7+ Kh8 Qxh7+ Kxh7 Rh3#
FOOLS_MATE = 3  # black mates in 1: Qh4#


class PuzzleDataTest(unittest.TestCase):
    def test_every_solution_is_legal_and_mates(self):
        self.assertGreaterEqual(len(chesspuzzles.PUZZLES), 15)
        for pid, puzzle in chesspuzzles.PUZZLES.items():
            with self.subTest(pid=pid):
                board = chess.Board(puzzle["fen"])
                self.assertTrue(board.is_valid())
                self.assertEqual(len(puzzle["line"]), 2 * puzzle["mate"] - 1)
                for uci in puzzle["line"]:
                    move = chess.Move.from_uci(uci)
                    self.assertIn(move, board.legal_moves)
                    board.push(move)
                self.assertTrue(board.is_checkmate())

    def test_daily_puzzle_goes_round(self):
        ids = sorted(chesspuzzles.PUZZLES)
        self.assertEqual(chesspuzzles.daily_id(chesspuzzles.FIRST_DAY), ids[0])
        self.assertEqual(chesspuzzles.daily_id("2026-12-18"), ids[1])
        self.assertIn(chesspuzzles.daily_id("2031-05-01"), ids)


class PuzzleApiTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(db, "close"))
        for limiter in chesspuzzles.limits.values():
            limiter._hits.clear()
        self.client = TestClient(main.app)

    def moves(self, pid: int, moves: list[str]):
        return self.client.post(f"/api/chess/puzzles/{pid}/moves", json={"moves": moves})

    def test_list_and_get(self):
        res = self.client.get("/api/chess/puzzles").json()
        self.assertEqual(len(res["puzzles"]), len(chesspuzzles.PUZZLES))
        self.assertIn(res["daily"], chesspuzzles.PUZZLES)
        self.assertNotIn("line", res["puzzles"][0])  # no solution in the list
        one = self.client.get(f"/api/chess/puzzles/{FOOLS_MATE}").json()
        self.assertEqual(one["color"], "black")
        self.assertIn("d8h4", one["position"]["legal"])
        self.assertEqual(self.client.get("/api/chess/puzzles/999").status_code, 404)

    def test_solving_step_by_step(self):
        res = self.moves(ANASTASIA, ["d5e7"]).json()
        self.assertEqual(res["status"], "right")
        self.assertEqual(res["reply"]["uci"], "g8h8")
        self.assertIn("h5h7", res["position"]["legal"])
        res = self.moves(ANASTASIA, ["d5e7", "h5h7"]).json()
        self.assertEqual(res["status"], "right")
        res = self.moves(ANASTASIA, ["d5e7", "h5h7", "e3h3"]).json()
        self.assertEqual(res["status"], "solved")
        self.assertEqual(res["san"], "Rh3#")
        self.assertEqual(res["position"]["legal"], [])

    def test_wrong_move_keeps_the_position(self):
        start = self.client.get(f"/api/chess/puzzles/{ANASTASIA}").json()["position"]
        res = self.moves(ANASTASIA, ["h5h7"]).json()
        self.assertEqual(res["status"], "wrong")
        self.assertEqual(res["san"], "Qxh7+")
        self.assertEqual(res["position"]["fen"], start["fen"])

    def test_any_mate_counts(self):
        # the Lasker–Thomas finish: 18.Kd2# in the game, castling long mates as well
        pid = next(p["id"] for p in chesspuzzles.PUZZLES.values() if p["name"][0] == "Matt mit dem König")
        self.assertEqual(self.moves(pid, ["e1c1"]).json()["status"], "solved")
        self.assertEqual(self.moves(pid, ["e1d2"]).json()["status"], "solved")

    def test_refused(self):
        self.assertEqual(self.moves(ANASTASIA, ["a1a8"]).status_code, 400)  # not legal
        self.assertEqual(self.moves(ANASTASIA, ["h5h7", "e3h3"]).status_code, 400)  # earlier move was wrong
        self.assertEqual(self.moves(FOOLS_MATE, ["d8h4", "a2a3"]).status_code, 400)  # already solved
        self.assertEqual(self.moves(ANASTASIA, []).status_code, 400)

    def test_solution(self):
        res = self.client.get(f"/api/chess/puzzles/{ANASTASIA}/solution").json()
        self.assertEqual(res["san"], ["Ne7+", "Kh8", "Qxh7+", "Kxh7", "Rh3#"])


if __name__ == "__main__":
    unittest.main()
