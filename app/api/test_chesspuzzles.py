"""Chess puzzles: the classics, the pool, rated puzzles, the puzzle of the day and Puzzle Rush.

    cd app/api && .venv/bin/python -m unittest -v test_chesspuzzles
"""

import json
import os
import random
import secrets
import tempfile
import time
import unittest
from datetime import datetime
from unittest import mock

os.environ.setdefault("ACCOUNTS_PEPPER", secrets.token_hex(32))
os.environ.setdefault("ACCOUNTS_DB", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ.setdefault("COOKIE_SECURE", "0")
os.environ.setdefault("QUIZ_MEDIA_DIR", os.path.join(tempfile.mkdtemp(), "quiz-media"))
os.environ.setdefault("GAMES_PREPARE", "0")

import chess  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import chessdaily  # noqa: E402
import chesspuzzles  # noqa: E402
import chessrush  # noqa: E402
import daily  # noqa: E402
import db  # noqa: E402
import games  # noqa: E402
import main  # noqa: E402
from chesspuzzles import Puzzle, judge  # noqa: E402
from db import _run  # noqa: E402

ANASTASIA = 18  # mate in 3: Ne7+ Kh8 Qxh7+ Kxh7 Rh3#
FOOLS_MATE = 3  # black mates in 1: Qh4#
PASSWORD = "gutesPasswort9"


def at(when: str) -> None:
    daily.offset_ms = int(datetime.fromisoformat(when).timestamp() * 1000) - time.time_ns() // 1_000_000


def wrong_move(view: dict, right: str) -> str:
    """A legal move of the position that is neither the solution's nor a mate."""
    board = chess.Board(view["position"]["fen"])
    for uci in view["position"]["legal"]:
        board.push(chess.Move.from_uci(uci))
        mate = board.is_checkmate()
        board.pop()
        if uci != right and not mate:
            return uci
    raise AssertionError("no wrong move")


class PuzzleDataTest(unittest.TestCase):
    def test_every_classic_mates(self):
        self.assertGreaterEqual(len(chesspuzzles.CLASSICS), 15)
        for pid, puzzle in chesspuzzles.CLASSICS.items():
            with self.subTest(pid=pid):
                board = chess.Board(puzzle["fen"])
                self.assertTrue(board.is_valid())
                self.assertEqual(len(puzzle["line"]), 2 * puzzle["mate"] - 1)
                for uci in puzzle["line"]:
                    move = chess.Move.from_uci(uci)
                    self.assertIn(move, board.legal_moves)
                    board.push(move)
                self.assertTrue(board.is_checkmate())

    def test_pool(self):
        self.assertGreater(len(chesspuzzles.POOL), 10_000)
        ratings = [p.rating for p in chesspuzzles.POOL]
        self.assertEqual(ratings, sorted(ratings))
        self.assertLess(ratings[0], 700)
        self.assertGreater(ratings[-1], 2400)
        for p in random.Random(1).sample(chesspuzzles.POOL, 300):  # every line plays from its position
            board = chess.Board(p.fen)
            for uci in p.moves:
                board.push_uci(uci)

    def test_pick_stays_in_range_and_avoids_seen(self):
        rng = random.Random(7)
        for _ in range(50):
            self.assertTrue(1200 <= chesspuzzles.pick(rng, 1200, 1300).rating <= 1300)
        some = chesspuzzles.pick(rng, 1500, 1500)
        self.assertNotEqual(chesspuzzles.pick(random.Random(1), 1500, 1500, {some.id}).id, some.id)

    def test_pool_puzzle_starts_with_the_opponents_move(self):
        p = chesspuzzles.POOL[5000]
        view = chesspuzzles.start_view(p)
        self.assertEqual(view["setup"]["uci"], p.moves[0])
        board = chess.Board(p.fen)
        board.push_uci(p.moves[0])
        self.assertEqual(view["position"]["fen"], board.fen())
        self.assertEqual(view["color"], "white" if board.turn else "black")
        self.assertIn(p.line[0], view["position"]["legal"])

    def test_judge_any_mate_counts(self):
        # a mate in one with two mating moves, the stored line only knows one
        p = Puzzle("x", "6k1/5ppp/8/8/8/8/5PPP/RR4K1 w - - 0 1", ("a1a8",), False)
        self.assertEqual(judge(p, [], "b1b8")["status"], "solved")
        self.assertEqual(judge(p, [], "a1a8")["status"], "solved")
        self.assertEqual(judge(p, [], "g1f1")["status"], "wrong")

    def test_daily_classic_goes_round(self):
        ids = sorted(chesspuzzles.CLASSICS)
        self.assertEqual(chesspuzzles.daily_id(chesspuzzles.FIRST_DAY), ids[0])
        self.assertEqual(chesspuzzles.daily_id("2026-12-18"), ids[1])


class Api(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(db, "close"))
        for limiter in [*chesspuzzles.limits.values(), *games.limits.values(), *main.limits.values()]:
            limiter._hits.clear()
        self.client = TestClient(main.app)

    def tearDown(self):
        daily.offset_ms = 0
        for user in db.list_users():
            db.delete_user(user["id"])
        _run("DELETE FROM runs")

    def user(self, name: str) -> TestClient:
        client = TestClient(main.app)
        res = client.post("/api/register", json={"name": name, "password": PASSWORD, "adult": True})
        self.assertEqual(res.status_code, 201, res.text)
        return client


class ClassicApiTest(Api):
    def moves(self, pid: int, moves: list[str]):
        return self.client.post(f"/api/chess/puzzles/{pid}/moves", json={"moves": moves})

    def test_list_and_get(self):
        res = self.client.get("/api/chess/puzzles").json()
        self.assertEqual(len(res["puzzles"]), len(chesspuzzles.CLASSICS))
        self.assertNotIn("line", res["puzzles"][0])
        one = self.client.get(f"/api/chess/puzzles/{FOOLS_MATE}").json()
        self.assertEqual(one["color"], "black")
        self.assertIn("d8h4", one["position"]["legal"])
        self.assertEqual(self.client.get("/api/chess/puzzles/999").status_code, 404)

    def test_solving_step_by_step(self):
        res = self.moves(ANASTASIA, ["d5e7"]).json()
        self.assertEqual((res["status"], res["reply"]["uci"]), ("right", "g8h8"))
        self.assertEqual(self.moves(ANASTASIA, ["d5e7", "h5h7"]).json()["status"], "right")
        res = self.moves(ANASTASIA, ["d5e7", "h5h7", "e3h3"]).json()
        self.assertEqual((res["status"], res["san"]), ("solved", "Rh3#"))

    def test_wrong_move_keeps_the_position(self):
        start = self.client.get(f"/api/chess/puzzles/{ANASTASIA}").json()["position"]
        res = self.moves(ANASTASIA, ["h5h7"]).json()
        self.assertEqual((res["status"], res["position"]["fen"]), ("wrong", start["fen"]))

    def test_any_mate_counts(self):
        pid = next(p["id"] for p in chesspuzzles.CLASSICS.values() if p["name"][0] == "Matt mit dem König")
        self.assertEqual(self.moves(pid, ["e1c1"]).json()["status"], "solved")
        self.assertEqual(self.moves(pid, ["e1d2"]).json()["status"], "solved")

    def test_refused(self):
        self.assertEqual(self.moves(ANASTASIA, ["a1a8"]).status_code, 400)  # not legal
        self.assertEqual(self.moves(ANASTASIA, ["h5h7", "e3h3"]).status_code, 400)  # earlier move was wrong
        self.assertEqual(self.moves(FOOLS_MATE, ["d8h4", "a2a3"]).status_code, 409)  # already solved
        self.assertEqual(self.moves(ANASTASIA, []).status_code, 400)

    def test_solution(self):
        res = self.client.get(f"/api/chess/puzzles/{ANASTASIA}/solution").json()
        self.assertEqual(res["san"], ["Ne7+", "Kh8", "Qxh7+", "Kxh7", "Rh3#"])


class RatedTest(Api):
    def next(self, client: TestClient) -> dict:
        res = client.post("/api/chess/puzzles/rated/next")
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def move(self, client: TestClient, uci: str) -> dict:
        res = client.post("/api/chess/puzzles/rated/move", json={"uci": uci})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def solve(self, client: TestClient) -> dict:
        view = self.next(client)
        line = chesspuzzles.POOL_BY_ID[view["id"]].line
        for i in range(0, len(line), 2):
            res = self.move(client, line[i])
        return res

    def test_accounts_only(self):
        self.assertEqual(self.client.post("/api/chess/puzzles/rated/next").status_code, 401)
        self.assertEqual(self.client.get("/api/chess/puzzles/rated").status_code, 401)

    def test_solve_raises_rating_and_fail_lowers_it(self):
        alice = self.user("Alice")
        self.assertEqual(alice.get("/api/chess/puzzles/rated").json()["rating"], chesspuzzles.START)
        res = self.solve(alice)
        self.assertEqual(res["status"], "solved")
        self.assertGreater(res["delta"], 0)
        after = alice.get("/api/chess/puzzles/rated").json()
        self.assertEqual(after["rating"], chesspuzzles.START + res["delta"])
        self.assertEqual((after["solved"], after["streak"], after["open"]), (1, 1, False))

        view = self.next(alice)
        right = chesspuzzles.POOL_BY_ID[view["id"]].line[0]
        res = self.move(alice, wrong_move(view, right))
        self.assertEqual(res["status"], "wrong")
        self.assertLess(res["delta"], 0)
        self.assertEqual(res["solution"]["line"][0], right)
        profile = alice.get("/api/chess/puzzles/rated").json()
        self.assertEqual((profile["failed"], profile["streak"], profile["bestStreak"]), (1, 0, 1))
        self.assertEqual(len(profile["recent"]), 2)

    def test_open_puzzle_comes_back_and_is_near_the_rating(self):
        bob = self.user("Bob")
        first = self.next(bob)
        self.assertEqual(self.next(bob)["id"], first["id"])  # no skipping
        self.assertLessEqual(abs(first["rating"] - chesspuzzles.START), 250)

    def test_no_puzzle_twice(self):
        cleo = self.user("Cleo")
        seen = set()
        for _ in range(5):
            res = self.solve(cleo)
            self.assertEqual(res["status"], "solved")
            row = db._one("SELECT puzzle_id FROM chess_puzzle_attempts WHERE user_id = (SELECT id FROM users WHERE name = 'Cleo') ORDER BY id DESC")
            self.assertNotIn(row["puzzle_id"], seen)
            seen.add(row["puzzle_id"])

    def test_leaderboard_and_export(self):
        dora = self.user("Dora")
        for _ in range(10):
            self.solve(dora)
        rows = self.client.get("/api/chess/puzzles/rated/leaderboard").json()["players"]
        self.assertEqual(rows[0]["name"], "Dora")
        export = dora.get("/api/export").json()
        self.assertEqual(len(export["schachPuzzles"]["versuche"]), 10)


class DailyTest(Api):
    def start(self, client: TestClient) -> dict:
        res = client.post("/api/games/chess-daily/start", json={"mode": "daily"})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def act(self, client: TestClient, run: dict, **body) -> dict:
        headers = {"x-run-token": run["run"]["token"]} if run["run"].get("token") else {}
        res = client.post(f"/api/games/runs/{run['run']['id']}/chess", json=body, headers=headers)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_same_puzzle_for_everyone_and_harder_on_sunday(self):
        at("2026-12-21T10:00:00+01:00")  # Monday
        a = self.start(self.user("Alice"))["puzzle"]
        b = self.start(TestClient(main.app))["puzzle"]
        self.assertEqual(a["id"], b["id"])
        self.assertTrue(900 <= a["rating"] <= 1200)
        at("2026-12-27T10:00:00+01:00")  # Sunday
        self.assertGreaterEqual(self.start(TestClient(main.app))["puzzle"]["rating"], 2100)

    def test_mistake_hint_and_solve_count_for_the_streak(self):
        alice = self.user("Alice")
        run = self.start(alice)
        line = chesspuzzles.POOL_BY_ID[run["puzzle"]["id"]].line
        self.assertIsNone(run["puzzle"]["solution"])
        res = self.act(alice, run, uci=wrong_move(run["puzzle"], line[0]))
        self.assertEqual((res["result"]["status"], res["run"]["mistakes"]), ("wrong", 1))
        res = self.act(alice, run, hint=True)
        self.assertEqual((res["hint"], res["run"]["hints"]), (line[0][:2], 1))
        for i in range(0, len(line), 2):
            res = self.act(alice, run, uci=line[i])
        self.assertEqual((res["result"]["status"], res["run"]["status"]), ("solved", "won"))
        self.assertEqual(res["streak"]["current"], 1)
        self.assertEqual(res["puzzle"]["solution"]["line"], list(line))
        board = alice.get("/api/games/boards/chess-daily-fastest").json()
        self.assertEqual(board["rows"][0]["name"], "Alice")

    def test_guest_plays_with_token(self):
        guest = TestClient(main.app)
        run = self.start(guest)
        self.assertTrue(run["run"]["guest"])
        line = chesspuzzles.POOL_BY_ID[run["puzzle"]["id"]].line
        self.assertIn(self.act(guest, run, uci=line[0])["result"]["status"], ("right", "solved"))
        res = guest.post(f"/api/games/runs/{run['run']['id']}/chess", json={"uci": line[0]})  # without the token
        self.assertEqual(res.status_code, 404)


class RushTest(Api):
    def start(self, client: TestClient, mode: str = "3") -> dict:
        res = client.post("/api/games/chess-rush/start", json={"mode": "free", "difficulty": mode})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def move(self, client: TestClient, run: dict, **body) -> dict:
        res = client.post(f"/api/games/runs/{run['run']['id']}/rush", json=body)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def solve_current(self, client: TestClient, run: dict) -> dict:
        line = chesspuzzles.POOL_BY_ID[run["puzzle"]["puzzle"]["id"]].line
        for i in range(0, len(line), 2):
            res = self.move(client, run, uci=line[i])
        return res

    def miss_current(self, client: TestClient, run: dict) -> dict:
        view = run["puzzle"]["puzzle"]
        return self.move(client, run, uci=wrong_move(view, chesspuzzles.POOL_BY_ID[view["id"]].line[0]))

    def test_accounts_only(self):
        res = self.client.post("/api/games/chess-rush/start", json={"mode": "free", "difficulty": "3"})
        self.assertEqual(res.status_code, 401)

    def test_three_misses_end_the_run_and_harder_puzzles_follow(self):
        alice = self.user("Alice")
        run = self.start(alice, "survival")
        first = run["puzzle"]["puzzle"]["rating"]
        run = self.solve_current(alice, run)
        self.assertEqual((run["result"]["status"], run["puzzle"]["solved"]), ("solved", 1))
        for _ in range(6):
            run = self.solve_current(alice, run)
        self.assertGreater(run["puzzle"]["puzzle"]["rating"], first + 150)
        for n in range(3):
            run = self.miss_current(alice, run)
            self.assertEqual(run["result"]["status"], "wrong")
            self.assertIn("missed", run["result"])
        self.assertEqual((run["run"]["status"], run["run"]["score"], run["run"]["mistakes"]), ("done", 7, 3))
        self.assertIsNone(run["puzzle"]["puzzle"])
        board = alice.get("/api/games/boards/chess-rush-survival").json()
        self.assertEqual((board["rows"][0]["name"], board["rows"][0]["score"]), ("Alice", 7))

    def test_missed_puzzles_can_be_replayed_after_the_run(self):
        dana = self.user("Dana")
        run = self.start(dana, "survival")
        missed = run["puzzle"]["puzzle"]["id"]
        run = self.miss_current(dana, run)
        running = run["puzzle"]["puzzle"]["id"]
        # not while the run goes on: the ids of a running run would give the solutions away
        self.assertEqual(dana.get(f"/api/chess/puzzles/replay/{missed}").status_code, 404)
        self.assertEqual(dana.get(f"/api/chess/puzzles/replay/{running}/solution").status_code, 404)
        run = self.miss_current(dana, run)
        run = self.miss_current(dana, run)
        self.assertEqual(run["run"]["status"], "done")
        start = dana.get(f"/api/chess/puzzles/replay/{missed}").json()
        self.assertEqual(start["id"], missed)
        self.assertIsNotNone(start["setup"])
        line = chesspuzzles.POOL_BY_ID[missed].line
        wrong = dana.post(f"/api/chess/puzzles/replay/{missed}/moves", json={"moves": [wrong_move(start, line[0])]}).json()
        self.assertEqual(wrong["status"], "wrong")
        moves = []
        for i in range(0, len(line), 2):
            moves.append(line[i])
            res = dana.post(f"/api/chess/puzzles/replay/{missed}/moves", json={"moves": moves}).json()
        self.assertEqual(res["status"], "solved")
        self.assertEqual(dana.get(f"/api/chess/puzzles/replay/{missed}/solution").json()["line"], list(line))
        # only one's own runs, only with an account
        self.assertEqual(self.user("Emil").get(f"/api/chess/puzzles/replay/{missed}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/chess/puzzles/replay/{missed}").status_code, 401)
        self.assertEqual(dana.get("/api/chess/puzzles/replay/nichtda").status_code, 404)

    def test_the_clock_is_the_servers(self):
        bob = self.user("Bob")
        run = self.start(bob, "3")
        run = self.solve_current(bob, run)
        daily.offset_ms += chessrush.LIMITS_MS["3"] + chessrush.GRACE_MS + 1000
        line = chesspuzzles.POOL_BY_ID[run["puzzle"]["puzzle"]["id"]].line
        res = self.move(bob, run, uci=line[0])  # too late: does not count
        self.assertEqual((res["result"]["status"], res["run"]["status"], res["run"]["score"]), ("time", "done", 1))
        self.assertEqual(res["run"]["durationMs"], chessrush.LIMITS_MS["3"])

    def test_an_expired_run_is_settled_when_starting_again(self):
        cleo = self.user("Cleo")
        old = self.start(cleo, "5")
        self.solve_current(cleo, old)
        daily.offset_ms += chessrush.LIMITS_MS["5"] + 10_000
        new = self.start(cleo, "5")
        self.assertNotEqual(new["run"]["id"], old["run"]["id"])
        self.assertEqual(new["run"]["status"], "playing")
        stats = cleo.get("/api/games/chess-rush/stats").json()
        self.assertEqual(stats["rush"]["5"]["best"], 1)

    def test_stopping_keeps_the_score(self):
        dora = self.user("Dora")
        run = self.start(dora, "5")
        run = self.solve_current(dora, run)
        res = self.move(dora, run, end=True)
        self.assertEqual((res["run"]["status"], res["run"]["score"]), ("done", 1))
        self.assertEqual(dora.post(f"/api/games/runs/{run['run']['id']}/give-up").status_code, 400)


if __name__ == "__main__":
    unittest.main()
