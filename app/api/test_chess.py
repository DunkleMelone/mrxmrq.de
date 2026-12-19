"""Chess: rules, Elo, clocks and forfeits, matchmaking, brackets, storing results once, and the
lobbies, the queue and tournaments over HTTP and WebSockets (ChessApiTest).

    cd app/api && .venv/bin/python -m unittest -v test_chess
"""

import asyncio
import os
import random
import secrets
import tempfile
import threading
import unittest
from unittest import mock

os.environ.setdefault("ACCOUNTS_PEPPER", secrets.token_hex(32))
os.environ.setdefault("ACCOUNTS_DB", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ.setdefault("COOKIE_SECURE", "0")
os.environ.setdefault("QUIZ_MEDIA_DIR", os.path.join(tempfile.mkdtemp(), "quiz-media"))
os.environ.setdefault("GAMES_PREPARE", "0")

import chess  # noqa: E402

import chesstournament as cup  # noqa: E402
import elo  # noqa: E402
from chessgame import FIRST_MOVE_MS, GRACE_MS, IDLE_MS, Match, Side  # noqa: E402
from chessqueue import CONFIRM_MS, Entry, Queue, search_range  # noqa: E402
from chessrules import Position  # noqa: E402
from errors import ApiError  # noqa: E402

FOOLS_MATE = ["f2f3", "e7e5", "g2g4", "d8h4"]
STALEMATE = "e2e3 a7a5 d1h5 a8a6 h5a5 h7h5 h2h4 a6h6 a5c7 f7f6 c7d7 e8f7 d7b7 d8d3 b7b8 d3h7 b8c8 f7g6 c8e6".split()
TO_PROMOTION = "a2a4 b7b5 a4b5 a7a6 b5a6 c8b7 a6b7 h7h6".split()


class RulesTest(unittest.TestCase):
    def test_legal_and_illegal_moves(self):
        p = Position()
        self.assertEqual(len(p.legal()), 20)
        self.assertEqual(p.push("e2e4"), "e4")
        self.assertEqual(p.turn, "black")
        for bad in ("e2e4", "e7e4", "e8e7", "zz", "", "a1a1", "e7e5q"):
            with self.subTest(bad=bad), self.assertRaises(ApiError):
                p.push(bad)
        self.assertEqual(p.ply, 1)  # refused moves change nothing

    def test_castling(self):
        p = Position()
        with self.assertRaises(ApiError):
            p.push("e1g1")  # pieces in between
        p = Position("e2e4 e7e5 g1f3 b8c6 f1c4 g8f6".split())
        self.assertEqual(p.push("e1g1"), "O-O")
        self.assertEqual(p.board.piece_at(chess.F1).symbol(), "R")
        # through an attacked square: not allowed
        p = Position("e2e4 e7e5 g1f3 d7d6 f1c4 c8g4 d2d3 g4f3 d1f3 g8f6 b1c3 f8e7 c1g5 b8c6 a2a3 c6d4 f3d1".split())
        p.push("d4f3")  # knight check from f3: the king may not castle out of check
        with self.assertRaises(ApiError):
            p.push("e1g1")

    def test_en_passant(self):
        p = Position("e2e4 a7a6 e4e5 d7d5".split())
        self.assertEqual(p.push("e5d6"), "exd6")
        self.assertIsNone(p.board.piece_at(chess.D5))
        # only right after the double step
        p = Position("e2e4 a7a6 e4e5 d7d5 h2h3 h7h6".split())
        with self.assertRaises(ApiError):
            p.push("e5d6")

    def test_promotion(self):
        p = Position(TO_PROMOTION)
        with self.assertRaises(ApiError) as caught:
            p.push("b7a8")
        self.assertIn("Bauer", caught.exception.message)
        self.assertEqual(p.push("b7a8n"), "bxa8=N")
        self.assertEqual(Position([*TO_PROMOTION, "b7a8q"]).san[-1], "bxa8=Q")

    def test_checkmate_and_check(self):
        p = Position(FOOLS_MATE[:3])
        self.assertIsNone(p.outcome())
        p.push(FOOLS_MATE[3])
        self.assertEqual(p.outcome(), ("0-1", "checkmate"))
        self.assertTrue(p.view(True)["check"])
        self.assertEqual(p.view(True)["legal"], [])
        self.assertEqual(p.san[-1], "Qh4#")

    def test_draws(self):
        self.assertEqual(Position(STALEMATE).outcome(), ("1/2-1/2", "stalemate"))
        shuffle = "g1f3 g8f6 f3g1 f6g8".split()
        p = Position(shuffle)
        self.assertIsNone(p.outcome())  # twice
        p = Position(shuffle * 2)
        self.assertEqual(p.outcome(), ("1/2-1/2", "repetition"))
        p = Position()
        p.board = chess.Board("8/8/8/4k3/8/8/R7/4K3 w - - 99 80")
        p.push("a2a3")
        self.assertEqual(p.outcome(), ("1/2-1/2", "fifty"))
        p.board = chess.Board("8/8/8/4k3/8/8/8/4K1B1 w - - 0 1")
        self.assertEqual(p.outcome(), ("1/2-1/2", "insufficient"))

    def test_timeout_against_bare_king_is_a_draw(self):
        p = Position()
        p.board = chess.Board("4k3/8/8/8/8/8/8/4K2Q w - - 0 1")
        self.assertEqual(p.timeout("white"), ("1-0" if False else "1/2-1/2", "timeout-draw"))
        self.assertEqual(p.timeout("black"), ("1-0", "timeout"))


class EloTest(unittest.TestCase):
    def test_expected_and_changes(self):
        self.assertAlmostEqual(elo.expected(1200, 1200), 0.5)
        self.assertAlmostEqual(elo.expected(1600, 1200), 10 / 11)
        self.assertEqual(elo.change(1200, 1200, 1, 0), 20)  # K 40 while provisional
        self.assertEqual(elo.change(1200, 1200, 0, 0), -20)
        self.assertEqual(elo.change(1200, 1200, 0.5, 0), 0)
        self.assertEqual(elo.change(1500, 1500, 1, 30), 10)  # K 20
        self.assertEqual(elo.change(2500, 2500, 1, 50), 5)  # K 10
        self.assertEqual(elo.change(1400, 1200, 0.5, 40), -5)  # the stronger one loses points with a draw
        self.assertEqual(elo.change(1200, 1400, 0.5, 40), 5)

    def test_floor(self):
        self.assertEqual(elo.change(110, 110, 0, 0), -10)
        self.assertEqual(elo.change(100, 100, 0, 0), 0)


def make(mode="casual", time=(60_000, 0), connected=True) -> Match:
    base = {"white": time[0], "black": time[0]} if time else None
    m = Match("G", mode, mode == "ranked", Side(1, "Anna"), Side(2, "Ben"), base, time[1] if time else 0, created_ms=1)
    if connected:
        m.white.socket = m.black.socket = object()
    return m


class MatchTest(unittest.TestCase):
    def test_turns_and_stale_moves(self):
        m = make()
        with self.assertRaises(ApiError) as caught:
            m.move("black", "e7e5", 0, 10)
        self.assertIn("nicht am Zug", caught.exception.message)
        m.move("white", "e2e4", 0, 10)
        with self.assertRaises(ApiError):
            m.move("white", "d2d4", 1, 20)  # not white's turn any more
        with self.assertRaises(ApiError):
            m.move("black", "e7e5", 0, 20)  # sent twice / outdated
        m.move("black", "e7e5", 1, 20)
        self.assertEqual(m.position.san, ["e4", "e5"])

    def test_clocks_start_after_both_moved_and_get_the_increment(self):
        m = make(time=(60_000, 2000))
        m.move("white", "e2e4", 0, 10_000)
        m.move("black", "e7e5", 1, 30_000)
        self.assertEqual((m.clock["white"], m.clock["black"]), (60_000, 60_000))  # first moves are free
        self.assertEqual(m.left("white", 35_000), 55_000)
        m.move("white", "g1f3", 2, 35_000)
        self.assertEqual(m.clock["white"], 57_000)
        self.assertEqual(m.left("black", 40_000), 55_000)

    def test_flag_and_the_draw_against_a_bare_king(self):
        m = make(time=(60_000, 0))
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        self.assertFalse(m.tick(60_001))
        self.assertTrue(m.tick(60_003))
        self.assertEqual((m.result, m.reason, m.clock["white"]), ("0-1", "timeout", 0))
        self.assertEqual(m.next_deadline(70_000), None)

    def test_first_move_window(self):
        m = make("ranked")
        self.assertFalse(m.tick(FIRST_MOVE_MS["ranked"]))
        self.assertTrue(m.tick(FIRST_MOVE_MS["ranked"] + 2))
        self.assertEqual((m.status, m.result, m.reason), ("aborted", None, "first-move"))
        # black too, counted from white's first move
        m = make("ranked")
        m.move("white", "e2e4", 0, 1000)
        self.assertFalse(m.tick(FIRST_MOVE_MS["ranked"] + 500))
        self.assertTrue(m.tick(FIRST_MOVE_MS["ranked"] + 1001))
        # tournaments: whoever doesn't move loses
        m = make("tournament")
        self.assertTrue(m.tick(FIRST_MOVE_MS["tournament"] + 2))
        self.assertEqual((m.status, m.result, m.reason), ("finished", "0-1", "noshow"))
        # untimed casual games have no window
        m = make(time=None)
        self.assertFalse(m.tick(10 * FIRST_MOVE_MS["casual"]))

    def test_abort_and_resign(self):
        m = make("ranked")
        m.move("white", "e2e4", 0, 1)
        m.abort("black", 2)
        self.assertEqual(m.status, "aborted")
        m = make("ranked")
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        with self.assertRaises(ApiError):
            m.abort("white", 3)
        m.resign("white", 3)
        self.assertEqual((m.result, m.reason), ("0-1", "resign"))
        with self.assertRaises(ApiError):
            m.resign("black", 4)  # over
        with self.assertRaises(ApiError):
            make("tournament").abort("white", 1)

    def test_draw_offers(self):
        m = make()
        with self.assertRaises(ApiError):
            m.offer_draw("white", 1)  # not before both moved
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        m.offer_draw("white", 3)
        with self.assertRaises(ApiError):
            m.answer_draw("white", True, 3)  # not one's own offer
        m.answer_draw("black", False, 4)
        with self.assertRaises(ApiError):
            m.offer_draw("white", 5)  # turned down: not again before the next own move
        m.offer_draw("black", 5)
        m.move("white", "g1f3", 2, 6)  # moving declines
        self.assertIsNone(m.draw_offer)
        m.offer_draw("white", 7)  # allowed again after the move
        m.offer_draw("black", 8)  # both offered: agreed
        self.assertEqual((m.result, m.reason), ("1/2-1/2", "agreement"))

    def test_disconnects(self):
        m = make(time=(600_000, 0))
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        m.black.socket, m.black.gone_ms = None, 1000
        self.assertEqual(m.view("white", 1000)["opponentGrace"], GRACE_MS)
        self.assertFalse(m.tick(1000 + GRACE_MS))
        m.black.socket, m.black.gone_ms = object(), None  # back in time
        self.assertFalse(m.tick(5000 + GRACE_MS))
        m.black.socket, m.black.gone_ms = None, 10_000
        self.assertTrue(m.tick(10_001 + GRACE_MS))
        self.assertEqual((m.result, m.reason), ("1-0", "abandoned"))

    def test_both_gone_the_clock_decides(self):
        m = make(time=(120_000, 0))
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        for side in (m.white, m.black):
            side.socket, side.gone_ms = None, 10
        self.assertFalse(m.tick(GRACE_MS + 30_000))  # nobody is there to win by it
        self.assertTrue(m.tick(120_003))
        self.assertEqual(m.reason, "timeout")

    def test_idle_untimed_game(self):
        m = make(time=None)
        m.move("white", "e2e4", 0, 1)
        m.move("black", "e7e5", 1, 2)
        for side in (m.white, m.black):
            side.socket, side.gone_ms = None, 10
        self.assertFalse(m.tick(IDLE_MS))
        self.assertTrue(m.tick(IDLE_MS + 11))
        self.assertEqual((m.status, m.reason), ("aborted", "idle"))

    def test_views(self):
        m = make()
        self.assertEqual(len(m.view("white", 1)["position"]["legal"]), 20)
        self.assertEqual(m.view("black", 1)["position"]["legal"], [])  # not to move
        self.assertEqual(m.view(None, 1)["position"]["legal"], [])
        self.assertTrue(m.view("white", 1)["canAbort"])


class QueueTest(unittest.TestCase):
    def test_ranges_widen_with_waiting(self):
        e = Entry(1, "A", 1200, 0)
        self.assertEqual(search_range(e, 0), 100)
        self.assertEqual(search_range(e, 10_000), 150)
        self.assertEqual(search_range(e, 10_000_000), 1000)

    def test_pairing(self):
        q = Queue()
        q.join(Entry(1, "A", 1200, 0))
        q.join(Entry(2, "B", 1500, 0))
        self.assertEqual(q.pair(0), [])  # 300 apart
        q.join(Entry(3, "C", 1250, 1000))
        offers = q.pair(1000)
        self.assertEqual([{e.user_id for e in o.entries()} for o in offers], [{1, 3}])
        self.assertEqual(q.pair(1000), [])  # nobody twice
        # B and a newcomer far apart meet once both ranges reach the gap
        q.join(Entry(4, "D", 1900, 0))
        self.assertEqual(q.pair(30_000), [])
        self.assertEqual(len(q.pair(110_000)), 1)  # both ±400 after 110 s… B 1500 vs D 1900

    def test_one_entry_per_account(self):
        q = Queue()
        first = Entry(1, "A", 1200, 0)
        q.join(first)
        again = Entry(1, "A", 1200, 5000)
        self.assertIs(q.join(again), first)
        self.assertEqual(list(q.entries), [1])
        self.assertEqual(again.joined_ms, 0)  # keeps the place

    def test_accept_decline_expire(self):
        q = Queue()
        for uid in (1, 2):
            q.join(Entry(uid, str(uid), 1200, 0))
        offer = q.pair(0)[0]
        self.assertIsNone(q.accept(1))
        self.assertIs(q.accept(2), offer)
        self.assertEqual(q.entries, {})
        # declining: the other waits again
        for uid in (1, 2):
            q.join(Entry(uid, str(uid), 1200, 0))
        q.pair(0)
        opponent = q.decline(1)
        self.assertEqual(opponent.user_id, 2)
        self.assertEqual([e.user_id for e in q.waiting()], [2])
        # running out: whoever accepted stays
        q.join(Entry(3, "3", 1200, 0))
        offer = q.pair(0)[0]
        q.accept(3)
        expired = q.expire(CONFIRM_MS)
        self.assertEqual([e.user_id for e in expired[0][1]], [2])
        self.assertEqual([e.user_id for e in q.waiting()], [3])

    def test_leaving_cancels_the_offer(self):
        q = Queue()
        for uid in (1, 2):
            q.join(Entry(uid, str(uid), 1200, 0))
        q.pair(0)
        q.leave(1)
        self.assertEqual(q.offers, {})
        self.assertEqual([e.user_id for e in q.waiting()], [2])


def game(white, black, result, armageddon=False):
    return {"id": secrets.token_hex(4), "white": white, "black": black, "result": result, "armageddon": armageddon}


def play(bracket, mid, winner, rng=random.Random(1)):
    """Plays a match decisively for `winner`."""
    m = cup.match(bracket, mid)
    white, black, arm = cup.next_game(m, rng)
    cup.record(bracket, mid, game(white, black, "1-0" if winner == white else "0-1", arm))


class TournamentTest(unittest.TestCase):
    def test_seeding(self):
        entrants = [{"id": 1, "rating": 1200}, {"id": 2, "rating": 1500}, {"id": 3, "rating": 1300}]
        self.assertEqual(cup.seeds(entrants, "rating", random.Random(1)), [2, 3, 1])
        drawn = {tuple(cup.seeds(entrants, "random", random.Random(i))) for i in range(30)}
        self.assertGreater(len(drawn), 1)

    def test_two_players(self):
        b = cup.build([1, 2])
        self.assertEqual([m["id"] for m in b["matches"]], ["final"])
        play(b, "final", 2)
        self.assertTrue(cup.done(b))
        self.assertEqual(cup.places(b), {2: 1, 1: 2})

    def test_three_players_with_a_bye(self):
        b = cup.build([1, 2, 3])
        self.assertEqual(b["bye"], 1)
        self.assertEqual([m["id"] for m in cup.playable(b)], ["sf"])  # the final waits
        play(b, "sf", 3)
        final = cup.match(b, "final")
        self.assertEqual((final["a"], final["b"]), (1, 3))
        self.assertEqual(cup.match(b, "sf")["games"].__len__(), 1)
        self.assertEqual(final["games"], [])  # the bye is no game
        play(b, "final", 3)
        self.assertEqual(cup.places(b), {3: 1, 1: 2, 2: 3})

    def test_four_players(self):
        b = cup.build([1, 2, 3, 4])
        sf1, sf2 = cup.match(b, "sf1"), cup.match(b, "sf2")
        self.assertEqual(({sf1["a"], sf1["b"]}, {sf2["a"], sf2["b"]}), ({1, 4}, {2, 3}))
        self.assertEqual([m["id"] for m in cup.playable(b)], ["sf1", "sf2"])
        play(b, "sf1", 4)
        self.assertEqual([m["id"] for m in cup.playable(b)], ["sf2"])  # final and third wait for sf2
        play(b, "sf2", 2)
        self.assertEqual([m["id"] for m in cup.playable(b)], ["final", "third"])
        play(b, "final", 2)
        play(b, "third", 1)
        self.assertEqual(cup.places(b), {2: 1, 4: 2, 1: 3, 3: 4})

    def test_draw_goes_to_armageddon(self):
        b = cup.build([1, 2])
        m = cup.match(b, "final")
        white, black, arm = cup.next_game(m, random.Random(3))
        self.assertFalse(arm)
        cup.record(b, "final", game(white, black, "1/2-1/2"))
        self.assertIsNone(m["winner"])
        self.assertEqual(cup.playable(b), [m])
        w2, b2, arm = cup.next_game(m, random.Random(3))
        self.assertEqual((w2, b2, arm), (black, white, True))  # colours swapped
        cup.record(b, "final", game(w2, b2, "1/2-1/2", True))
        self.assertEqual(m["winner"], b2)  # a draw sends Black through
        self.assertTrue(cup.done(b))


import time  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

import chessdb  # noqa: E402
import chessroutes  # noqa: E402
import daily  # noqa: E402
import db  # noqa: E402
import main  # noqa: E402

PASSWORD = "gutesPasswort9"


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.a = db.create_user(f"a{secrets.token_hex(3)}", "x", "y")
        self.b = db.create_user(f"b{secrets.token_hex(3)}", "x", "y")

    def tearDown(self):
        db._run("DELETE FROM chess_games")
        for user in db.list_users():
            db.delete_user(user["id"])

    def ranked(self, gid="R1") -> Match:
        m = Match(gid, "ranked", True, Side(self.a, "A", rating=1200), Side(self.b, "B", rating=1200), {"white": 600_000, "black": 600_000}, 5000, 1)
        chessdb.insert_game(m)
        for i, move in enumerate(FOOLS_MATE):
            m.move(m.position.turn, move, i, 10 + i)
        return m

    def test_result_and_rating_are_stored_once(self):
        m = self.ranked()
        self.assertEqual((m.result, m.reason), ("0-1", "checkmate"))
        self.assertTrue(chessdb.finish(m))
        self.assertFalse(chessdb.finish(m))  # again: nothing
        self.assertEqual((m.white.delta, m.black.delta), (-20, 20))
        a, b = chessdb.rating(self.a), chessdb.rating(self.b)
        self.assertEqual((a["rating"], a["games"], a["losses"], a["peak"]), (1180, 1, 1, 1200))
        self.assertEqual((b["rating"], b["games"], b["wins"], b["peak"]), (1220, 1, 1, 1220))
        row = chessdb.game("R1")
        self.assertEqual((row["status"], row["result"], row["white_delta"], row["moves"]), ("finished", "0-1", -20, " ".join(FOOLS_MATE)))

    def test_simultaneous_finishes(self):
        m = self.ranked()
        results = []
        threads = [threading.Thread(target=lambda: results.append(chessdb.finish(m))) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), [False] * 7 + [True])
        self.assertEqual(chessdb.rating(self.b)["games"], 1)

    def test_casual_and_aborted_games_leave_ratings_alone(self):
        m = Match("C1", "casual", False, Side(self.a, "A"), Side(self.b, "B"), None, 0, 1)
        chessdb.insert_game(m)
        m.resign("white", 5)
        chessdb.finish(m)
        m = Match("R2", "ranked", True, Side(self.a, "A"), Side(self.b, "B"), {"white": 1, "black": 1}, 0, 1)
        chessdb.insert_game(m)
        m.abort("white", 2)
        chessdb.finish(m)
        self.assertEqual(chessdb.rating(self.a)["games"], 0)
        self.assertEqual(len(chessdb.history(self.a)), 1)  # the aborted one is no result

    def test_deleted_account(self):
        m = self.ranked()
        db.delete_user(self.a)
        chessdb.finish(m)  # still stored, but unrated (nobody to rate)
        self.assertEqual(chessdb.rating(self.b)["games"], 0)
        self.assertEqual(chessdb.game("R1")["white_name"], chessdb.GONE)


def receive(ws, kind: str, until=lambda msg: True, limit: int = 60) -> dict:
    """The next message of a type (that fits `until`), skipping the others."""
    for _ in range(limit):
        msg = ws.receive_json()
        if msg["type"] == kind and until(msg):
            return msg
    raise AssertionError(f"no {kind} message")


class ChessApiTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(db, "close"))
        for limiter in [*main.limits.values(), *chessroutes.limits.values()]:
            limiter._hits.clear()
        chessroutes.lobbies.clear()
        chessroutes.matches.clear()
        chessroutes.queue.entries.clear()
        chessroutes.queue.offers.clear()
        chessroutes.watchers.clear()
        daily.offset_ms = 0

    def tearDown(self):
        daily.offset_ms = 0
        db._run("DELETE FROM chess_games")
        db._run("DELETE FROM chess_tournaments")
        for user in db.list_users():
            db.delete_user(user["id"])

    def account(self, name: str) -> TestClient:
        client = TestClient(main.app)
        res = client.post("/api/register", json={"name": name, "password": PASSWORD, "adult": True})
        self.assertEqual(res.status_code, 201, res.text)
        return client

    @staticmethod
    def cookie(client: TestClient) -> dict:
        return {"cookie": f"session={client.cookies.get('session')}"}

    def lobby(self, host: TestClient, **body) -> dict:
        res = host.post("/api/chess/lobbies", json={"time": "5+3", "color": "white", **body})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_a_lobby_survives_a_deleted_account(self):
        host, guest = self.account("Host1"), self.account("Gast1")
        lobby = self.lobby(host, time="5+3")
        res = guest.post(f"/api/chess/lobbies/{lobby['id']}/join", json={})
        self.assertEqual(res.status_code, 200, res.text)
        room = chessroutes.lobbies[lobby["id"]]
        self.assertEqual(guest.post("/api/delete", json={"password": PASSWORD}).status_code, 200)
        asyncio.run(chessroutes._start_lobby(room))
        self.assertIn(lobby["id"], chessroutes.lobbies)
        self.assertIsNone(room.guest)
        self.assertEqual(len(chessroutes.matches), 0)

    def test_private_game_with_a_guest(self):
        host = self.account("Anna")
        guest = TestClient(main.app)
        self.assertEqual(guest.post("/api/chess/lobbies", json={"time": "5+3"}).status_code, 401)
        lobby = self.lobby(host)
        gid = lobby["id"]
        self.assertEqual(guest.get(f"/api/chess/lobbies/{gid}").json()["status"], "open")
        self.assertEqual(guest.post(f"/api/chess/lobbies/{gid}/join", json={"name": "anna"}).status_code, 409)  # host's name
        self.assertEqual(guest.post(f"/api/chess/lobbies/{gid}/join", json={"name": "!"}).status_code, 400)
        seat = guest.post(f"/api/chess/lobbies/{gid}/join", json={"name": "Ben"}).json()
        self.assertEqual(TestClient(main.app).post(f"/api/chess/lobbies/{gid}/join", json={"name": "Cleo"}).status_code, 409)  # full

        with TestClient(main.app) as client:
            url = f"/api/chess/ws/game/{gid}"
            with client.websocket_connect(url, headers=self.cookie(host)) as h, client.websocket_connect(url) as g:
                h.send_json({})
                self.assertEqual(receive(h, "lobby")["you"], "host")
                g.send_json({"token": seat["token"]})
                view = receive(g, "lobby", lambda m: m["guest"] and m["guest"]["connected"])
                self.assertEqual((view["you"], view["guest"]["name"]), ("guest", "Ben"))
                h.send_json({"type": "start"})
                self.assertIn("bereit", receive(h, "error")["error"])
                g.send_json({"type": "start"})  # only the host starts
                receive(g, "error")
                g.send_json({"type": "ready", "ready": True})
                receive(h, "lobby", lambda m: m["ready"])
                h.send_json({"type": "start"})
                state = receive(h, "state")["game"]
                self.assertEqual((state["you"], state["mode"], state["rated"], state["white"]["name"]), ("white", "casual", False, "Anna"))
                self.assertEqual(len(state["position"]["legal"]), 20)
                self.assertEqual(receive(g, "state")["game"]["position"]["legal"], [])

                g.send_json({"type": "move", "uci": "e7e5", "ply": 0})  # not black's turn
                self.assertIn("nicht am Zug", receive(g, "error")["error"])
                h.send_json({"type": "move", "uci": "e2e5", "ply": 0})
                self.assertIn("nicht erlaubt", receive(h, "error")["error"])
                h.send_json({"type": "move", "uci": "f2f3", "ply": 0})
                h.send_json({"type": "move", "uci": "f3f4", "ply": 0})  # a double click: refused
                self.assertIn("geändert", receive(h, "error")["error"])
                receive(g, "state", lambda m: m["game"]["position"]["ply"] == 1)
                g.send_json({"type": "move", "uci": "e7e5", "ply": 1})
                h.send_json({"type": "move", "uci": "g2g4", "ply": 2})
                receive(g, "state", lambda m: m["game"]["position"]["ply"] == 3)
                g.send_json({"type": "move", "uci": "d8h4", "ply": 3})
                end = receive(h, "state", lambda m: m["game"]["status"] == "finished")["game"]
                self.assertEqual((end["result"], end["reason"], end["position"]["san"][-1]), ("0-1", "checkmate", "Qh4#"))
                self.assertIsNone(end["white"]["delta"])  # casual: no rating

                # rematch with swapped colours; the guest's token stays valid
                g.send_json({"type": "rematch"})
                receive(h, "state", lambda m: m["game"]["rematch"]["black"])
                h.send_json({"type": "rematch"})
                new = receive(g, "rematch")["game"]
            with client.websocket_connect(f"/api/chess/ws/game/{new}") as g:
                g.send_json({"token": seat["token"]})
                self.assertEqual(receive(g, "state")["game"]["you"], "white")

        self.assertEqual(chessdb.rating(db.user_by_name("Anna")["id"])["games"], 0)
        res = guest.get(f"/api/chess/games/{gid}", headers={"x-chess-token": seat["token"]})
        self.assertEqual(res.json()["game"]["you"], "black")
        self.assertEqual(TestClient(main.app).get(f"/api/chess/games/{gid}").status_code, 403)

    def test_strangers_other_sites_and_reconnects(self):
        host = self.account("Anna")
        lobby = self.lobby(host)
        seat = TestClient(main.app).post(f"/api/chess/lobbies/{lobby['id']}/join", json={"name": "Ben"}).json()
        with TestClient(main.app) as client:
            url = f"/api/chess/ws/game/{lobby['id']}"
            with client.websocket_connect(url) as ws:
                ws.send_json({"token": "falsch"})
                self.assertEqual(ws.receive_json()["type"], "closed")
            stranger = self.account("Mallory")
            with client.websocket_connect(url, headers=self.cookie(stranger)) as ws:
                ws.send_json({})
                self.assertEqual(ws.receive_json()["type"], "closed")
            with self.assertRaises(Exception):
                with client.websocket_connect(url, headers={"origin": "https://evil.example"}) as ws:
                    ws.receive_json()
            with client.websocket_connect(url, headers=self.cookie(host)) as h:
                h.send_json({})
                with client.websocket_connect(url) as g:
                    g.send_json({"token": seat["token"]})
                    g.send_json({"type": "ready", "ready": True})
                    receive(h, "lobby", lambda m: m["ready"])
                    h.send_json({"type": "start"})
                    receive(g, "state")
                    h.send_json({"type": "move", "uci": "e2e4", "ply": 0})
                    receive(g, "state", lambda m: m["game"]["position"]["ply"] == 1)
                # the guest dropped: the host sees it; a refresh brings the same seat back
                gone = receive(h, "state", lambda m: not m["game"]["black"]["connected"])
                self.assertEqual(gone["game"]["position"]["san"], ["e4"])
                with client.websocket_connect(url) as g:
                    g.send_json({"token": seat["token"]})
                    back = receive(g, "state")["game"]
                    self.assertEqual((back["you"], back["position"]["san"], len(back["position"]["legal"])), ("black", ["e4"], 20))
                    receive(h, "state", lambda m: m["game"]["black"]["connected"])
                    # a second window of the same seat takes over
                    with client.websocket_connect(url) as g2:
                        g2.send_json({"token": seat["token"]})
                        self.assertIn("anderen Fenster", receive(g, "closed")["reason"])

    def test_ranked_matchmaking_and_ratings(self):
        anna, ben = self.account("Anna"), self.account("Ben")
        guest = TestClient(main.app)
        with TestClient(main.app) as client:
            with client.websocket_connect("/api/chess/ws/queue") as ws:
                self.assertIn("Konto", ws.receive_json()["reason"])
            with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(anna)) as a:
                self.assertEqual(receive(a, "queue")["rating"], 1200)
                # a second window of the same account replaces the first entry
                with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(anna)) as a2:
                    self.assertIn("anderen Fenster", receive(a, "closed")["reason"])
                    receive(a2, "queue")
                    self.assertEqual(len(chessroutes.queue.entries), 1)
                    with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(ben)) as b:
                        offer = receive(b, "offer")
                        self.assertEqual(offer["opponent"], {"name": "Anna", "rating": 1200})
                        receive(a2, "offer")
                        b.send_json({"type": "accept"})
                        receive(b, "accepted")
                        a2.send_json({"type": "accept"})
                        gid = receive(a2, "matched")["game"]
                        self.assertEqual(receive(b, "matched")["game"], gid)
            self.assertEqual(chessroutes.queue.entries, {})
            match = chessroutes.matches[gid]
            self.assertEqual((match.mode, match.rated, match.base_ms["white"], match.inc_ms), ("ranked", True, 600_000, 5000))

            # one ranked game at a time
            with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(anna)) as a:
                closed = receive(a, "closed")
                self.assertEqual(closed["game"], gid)

            players = {match.white.name: "white", match.black.name: "black"}
            loser = anna if players["Anna"] == "white" else ben
            winner = ben if loser is anna else anna
            url = f"/api/chess/ws/game/{gid}"
            with client.websocket_connect(url, headers=self.cookie(loser)) as w, client.websocket_connect(url, headers=self.cookie(winner)) as k:
                w.send_json({})
                k.send_json({})
                with client.websocket_connect(url) as nobody:  # a guest can't sit down in a ranked game
                    nobody.send_json({"token": ""})
                    self.assertEqual(nobody.receive_json()["type"], "closed")
                for i, move in enumerate(FOOLS_MATE):
                    ws = w if i % 2 == 0 else k
                    receive(ws, "state", lambda m: m["game"]["position"]["ply"] == i)
                    if i == 0:
                        k.send_json({"type": "move", "uci": move, "ply": 0})  # Black moving for White: refused
                        self.assertIn("nicht am Zug", receive(k, "error")["error"])
                    ws.send_json({"type": "move", "uci": move, "ply": i})
                end = receive(w, "state", lambda m: m["game"]["status"] == "finished")["game"]
                self.assertEqual((end["white"]["delta"], end["black"]["delta"]), (-20, 20))
                # a result can't be sent: the client has no say over it
                k.send_json({"type": "resign"})
                self.assertIn("vorbei", receive(k, "error")["error"])

        win = guest.get("/api/chess/players/" + ("Ben" if winner is ben else "Anna")).json()
        self.assertEqual((win["rating"], win["peak"], win["games"], win["wins"], win["winRate"]), (1220, 1220, 1, 1, 1.0))
        self.assertEqual(win["recent"][0]["delta"], 20)
        me = loser.get("/api/chess/me").json()["me"]
        self.assertEqual((me["rating"], me["losses"], me["active"]), (1180, 1, []))
        board = guest.get("/api/chess/leaderboard").json()["players"]
        self.assertEqual([p["rating"] for p in board], [1220, 1180])
        # ratings can't be set through the API
        self.assertEqual(winner.post("/api/chess/players/Anna", json={"rating": 3000}).status_code, 405)

    def test_queue_expiry_and_cleanup(self):
        anna, ben = self.account("Anna"), self.account("Ben")
        with TestClient(main.app) as client:
            with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(anna)) as a:
                receive(a, "queue")
                with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(ben)) as b:
                    receive(b, "offer")
                    receive(a, "offer")
                    a.send_json({"type": "accept"})
                    daily.offset_ms = CONFIRM_MS + 1000  # Ben lets it run out
                    self.assertIn("rechtzeitig", receive(b, "closed")["reason"])
                    self.assertIn("nicht angenommen", receive(a, "requeued")["reason"])
                self.assertEqual(list(chessroutes.queue.entries), [db.user_by_name("Anna")["id"]])
            # closing the page leaves the queue at once
            time.sleep(0.1)
            self.assertEqual(chessroutes.queue.entries, {})

    def test_restart_keeps_running_games(self):
        host = self.account("Anna")
        lobby = self.lobby(host, time="none")
        seat = TestClient(main.app).post(f"/api/chess/lobbies/{lobby['id']}/join", json={"name": "Ben"}).json()
        url = f"/api/chess/ws/game/{lobby['id']}"
        with TestClient(main.app) as client:
            with client.websocket_connect(url, headers=self.cookie(host)) as h, client.websocket_connect(url) as g:
                h.send_json({})
                g.send_json({"token": seat["token"]})
                g.send_json({"type": "ready", "ready": True})
                receive(h, "lobby", lambda m: m["ready"])
                h.send_json({"type": "start"})
                h.send_json({"type": "move", "uci": "e2e4", "ply": 0})
                receive(g, "state", lambda m: m["game"]["position"]["ply"] == 1)
                g.send_json({"type": "move", "uci": "c7c5", "ply": 1})
                receive(h, "state", lambda m: m["game"]["position"]["ply"] == 2)
        chessroutes.matches.clear()  # the api restarts
        with TestClient(main.app) as client:
            self.assertIn(lobby["id"], chessroutes.matches)
            with client.websocket_connect(url) as g:
                g.send_json({"token": seat["token"]})
                state = receive(g, "state")["game"]
                self.assertEqual((state["you"], state["position"]["san"]), ("black", ["e4", "c5"]))

    def test_tournament_with_three_players(self):
        anna, ben, cleo = self.account("Anna"), self.account("Ben"), self.account("Cleo")
        dora = self.account("Dora")
        self.assertEqual(TestClient(main.app).post("/api/chess/tournaments", json={"name": "Cup", "time": "5+3"}).status_code, 401)
        self.assertEqual(anna.post("/api/chess/tournaments", json={"name": "Cup", "time": "none"}).status_code, 400)  # always timed
        tid = anna.post("/api/chess/tournaments", json={"name": "Herbst-Cup", "time": "5+3", "seeding": "rating"}).json()["id"]
        self.assertEqual(anna.post(f"/api/chess/tournaments/{tid}/start").status_code, 409)  # alone
        for c in (ben, cleo):
            self.assertEqual(c.post(f"/api/chess/tournaments/{tid}/join").status_code, 200)
        self.assertEqual(ben.post(f"/api/chess/tournaments/{tid}/join").status_code, 409)  # twice
        self.assertEqual(ben.post(f"/api/chess/tournaments/{tid}/start").status_code, 403)  # not the host
        # Anna is rated highest: she gets the bye
        db._run("INSERT INTO chess_ratings (user_id, rating, peak, updated_ms) VALUES (?, 1400, 1400, 0)", db.user_by_name("Anna")["id"])
        db._run("UPDATE chess_entrants SET rating = 1400 WHERE user_id = ?", db.user_by_name("Anna")["id"])
        view = anna.post(f"/api/chess/tournaments/{tid}/start").json()
        self.assertEqual(dora.post(f"/api/chess/tournaments/{tid}/join").status_code, 409)  # running
        names = {e["id"]: e["name"] for e in view["entrants"]}
        self.assertEqual(names[view["bracket"]["bye"]], "Anna")
        sf = cup.match(view["bracket"], "sf")
        self.assertIsNotNone(sf["playing"])
        self.assertIsNone(view["you"]["game"])  # Anna waits in the final

        def finish(game_id: str, winner_name: str):
            match = chessroutes.matches[game_id]
            loser = match.white if match.black.name == winner_name else match.black
            clients = {"Anna": anna, "Ben": ben, "Cleo": cleo}
            with TestClient(main.app) as client:
                with client.websocket_connect(f"/api/chess/ws/game/{game_id}", headers=self.cookie(clients[loser.name])) as ws:
                    ws.send_json({})
                    receive(ws, "state")
                    ws.send_json({"type": "resign"})
                    receive(ws, "state", lambda m: m["game"]["status"] == "finished")

        # Dora is no entrant: she may not watch
        with TestClient(main.app) as client:
            with client.websocket_connect(f"/api/chess/ws/game/{sf['playing']['id']}", headers=self.cookie(dora)) as ws:
                ws.send_json({})
                self.assertEqual(ws.receive_json()["type"], "closed")
            with client.websocket_connect(f"/api/chess/ws/game/{sf['playing']['id']}", headers=self.cookie(anna)) as ws:
                ws.send_json({})
                self.assertIsNone(receive(ws, "state")["game"]["you"])  # Anna watches
                ws.send_json({"type": "resign"})
                self.assertIn("zu", receive(ws, "error")["error"])

        finish(sf["playing"]["id"], "Cleo")
        view = anna.get(f"/api/chess/tournaments/{tid}").json()
        final = cup.match(view["bracket"], "final")
        self.assertEqual({names[final["a"]], names[final["b"]]}, {"Anna", "Cleo"})
        self.assertEqual(view["you"]["game"], final["playing"]["id"])
        finish(final["playing"]["id"], "Anna")
        view = ben.get(f"/api/chess/tournaments/{tid}").json()
        self.assertEqual(view["status"], "finished")
        self.assertEqual({e["name"]: e["place"] for e in view["entrants"]}, {"Anna": 1, "Cleo": 2, "Ben": 3})
        self.assertEqual(anna.get("/api/chess/players/Anna").json()["medals"], {"1": 1})
        self.assertEqual(chessdb.rating(db.user_by_name("Ben")["id"])["games"], 0)  # unrated tournament
        export = anna.get("/api/export").json()["schach"]
        self.assertEqual(len(export["partien"]), 1)
        self.assertEqual(export["turniere"][0]["place"], 1)

    def test_tournament_lobby_rules(self):
        anna, ben = self.account("Anna"), self.account("Ben")
        tid = anna.post("/api/chess/tournaments", json={"name": "Cup", "time": "3+2"}).json()["id"]
        self.assertEqual(anna.post("/api/chess/tournaments", json={"name": "Noch einer", "time": "3+2"}).status_code, 409)
        ben.post(f"/api/chess/tournaments/{tid}/join")
        with TestClient(main.app) as client:
            # entrants of an open tournament can't queue for ranked games
            with client.websocket_connect("/api/chess/ws/queue", headers=self.cookie(ben)) as b:
                self.assertIn("Turnier", receive(b, "closed")["reason"])
            with client.websocket_connect(f"/api/chess/ws/tournament/{tid}", headers=self.cookie(ben)) as b:
                seen = receive(b, "tournament")
                self.assertTrue(next(e for e in seen["entrants"] if e["name"] == "Ben")["online"])
                self.assertEqual(ben.post(f"/api/chess/tournaments/{tid}/leave").status_code, 200)
                left = receive(b, "tournament", lambda m: len(m["entrants"]) == 1)
                self.assertIsNone(left["you"]["entrant"])
                ben.post(f"/api/chess/tournaments/{tid}/join")
                entrant = next(e["id"] for e in receive(b, "tournament", lambda m: len(m["entrants"]) == 2)["entrants"] if e["name"] == "Ben")
                self.assertEqual(ben.post(f"/api/chess/tournaments/{tid}/kick", json={"entrant": entrant}).status_code, 403)
                self.assertEqual(anna.post(f"/api/chess/tournaments/{tid}/kick", json={"entrant": entrant}).status_code, 200)
                receive(b, "tournament", lambda m: len(m["entrants"]) == 1)
                self.assertEqual(anna.post(f"/api/chess/tournaments/{tid}/cancel").status_code, 200)
                self.assertIn("abgesagt", receive(b, "closed")["reason"])
        self.assertEqual(anna.get(f"/api/chess/tournaments/{tid}").status_code, 404)

    def test_private_profiles(self):
        anna = self.account("Anna")
        anna.post("/api/settings", json={"leaderboards": False})
        self.assertEqual(TestClient(main.app).get("/api/chess/players/Anna").status_code, 404)
        self.assertTrue(anna.get("/api/chess/players/Anna").json()["own"])


if __name__ == "__main__":
    unittest.main()


# ---------- game review (Stockfish replaced by a scripted engine) ----------

import chess.engine  # noqa: E402

import chessanalysis  # noqa: E402

FOOLS_MATE = ["f2f3", "e7e5", "g2g4", "d8h4"]


class ScriptedEngine:
    """Answers like Stockfish would, from a script per ply: White's score and the best move."""

    SCORES = {0: chess.engine.Cp(20), 1: chess.engine.Cp(-60), 2: chess.engine.Cp(-50), 3: chess.engine.Mate(-1)}
    BEST = {1: "e7e5", 3: "d8h4"}
    opened = 0

    def __init__(self):
        ScriptedEngine.opened += 1

    def analyse(self, board, limit):
        ply = len(board.move_stack)
        best = chess.Move.from_uci(self.BEST[ply]) if ply in self.BEST else sorted(board.legal_moves, key=str)[0]
        return {"score": chess.engine.PovScore(self.SCORES[ply], chess.WHITE), "pv": [best]}

    def quit(self):
        pass


class AnalysisTest(unittest.TestCase):
    def test_grades_and_accuracy(self):
        r = chessanalysis.review(FOOLS_MATE, ScriptedEngine)
        self.assertEqual([m["grade"] for m in r["moves"]], ["inaccuracy", "best", "blunder", "best"])  # f3 costs 7 points
        self.assertEqual(r["positions"][4], {"cp": -chessanalysis.MATE, "mate": 0, "best": None, "bestSan": None})
        self.assertEqual(r["positions"][2]["bestSan"], "a3")
        self.assertEqual(r["counts"]["white"]["blunder"], 1)
        self.assertGreater(r["accuracy"]["black"], 95)
        self.assertLess(r["accuracy"]["white"], 60)

    def test_formulas(self):
        self.assertAlmostEqual(chessanalysis.win_chance(0), 50)
        self.assertGreater(chessanalysis.win_chance(300), 75)
        self.assertAlmostEqual(chessanalysis.win_chance(chessanalysis.MATE), 100, places=3)
        self.assertAlmostEqual(chessanalysis.move_accuracy(0), 100, places=0)
        self.assertEqual(chessanalysis.move_accuracy(100), 0)
        self.assertEqual([chessanalysis.grade(x, False) for x in (1, 3, 7, 12, 25)], ["excellent", "good", "inaccuracy", "mistake", "blunder"])
        # the edges: from 5 an inaccuracy, from 10 a mistake, from 15 a blunder (Lichess)
        self.assertEqual([chessanalysis.grade(x, False) for x in (4.9, 5, 9.9, 10, 14.9, 15)], ["good", "inaccuracy", "inaccuracy", "mistake", "mistake", "blunder"])


class AnalysisApiTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(db, "close"))
        for limiter in [*main.limits.values(), *chessroutes.limits.values()]:
            limiter._hits.clear()
        chessroutes.matches.clear()
        self.enterContext(mock.patch.object(chessanalysis, "stockfish", ScriptedEngine))
        self.enterContext(mock.patch.object(chessanalysis, "available", lambda: True))
        ScriptedEngine.opened = 0

    def tearDown(self):
        db._run("DELETE FROM chess_games")
        for user in db.list_users():
            db.delete_user(user["id"])

    def account(self, name: str) -> TestClient:
        client = TestClient(main.app)
        res = client.post("/api/register", json={"name": name, "password": PASSWORD, "adult": True})
        self.assertEqual(res.status_code, 201, res.text)
        return client

    def stored(self, gid: str, status: str = "finished") -> None:
        a, b = db.user_by_name("Anna")["id"], db.user_by_name("Ben")["id"]
        db._run(
            "INSERT INTO chess_games (id, mode, rated, status, white_id, black_id, moves, result, reason, created_ms, finished_ms) "
            "VALUES (?, 'casual', 0, ?, ?, ?, ?, '0-1', 'checkmate', 1, 2)",
            gid, status, a, b, " ".join(FOOLS_MATE),
        )

    def test_review_once_for_the_players_only(self):
        anna, ben = self.account("Anna"), self.account("Ben")
        self.stored("AN1")
        res = anna.get("/api/chess/games/AN1/analysis")
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["game"]["you"], "white")
        self.assertEqual(body["analysis"]["moves"][2]["grade"], "blunder")
        # stored: the second look (by the other player) doesn't start the engine again
        self.assertEqual(ben.get("/api/chess/games/AN1/analysis").json()["analysis"], body["analysis"])
        self.assertEqual(ScriptedEngine.opened, 1)
        self.assertEqual(TestClient(main.app).get("/api/chess/games/AN1/analysis").status_code, 403)
        self.assertEqual(self.account("Cleo").get("/api/chess/games/AN1/analysis").status_code, 403)
        self.assertEqual(anna.get("/api/chess/games/NOPE/analysis").status_code, 404)

    def test_only_finished_games_and_only_with_an_engine(self):
        anna, _ = self.account("Anna"), self.account("Ben")
        self.stored("AN2", status="active")
        self.assertEqual(anna.get("/api/chess/games/AN2/analysis").status_code, 409)
        self.stored("AN3")
        with mock.patch.object(chessanalysis, "available", lambda: False):
            self.assertEqual(anna.get("/api/chess/games/AN3/analysis").status_code, 503)
