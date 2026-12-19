"""SQLite database of the accounts and the browser games (Python's sqlite3, no ORM).

Accounts only hold a name, hashes and timestamps. Game results live in `runs` (one row per game
played) and `streaks`; everything belonging to a user is removed with the user (ON DELETE
CASCADE). The game queries are in gamedb.py.
"""

import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

FILE = os.environ.get("ACCOUNTS_DB", "/data/accounts.db")

# Schema steps; the database remembers how many it has applied (PRAGMA user_version)
MIGRATIONS = [
    """
    CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        recovery_hash TEXT NOT NULL,
        leaderboards INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        password_changed_at TEXT NOT NULL
    );
    CREATE TABLE sessions (
        token_hash TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL,
        expires_at TEXT NOT NULL
    );
    CREATE INDEX sessions_user ON sessions(user_id);
    """,
    # browser games: generated puzzles, one row per game played, daily streaks
    """
    CREATE TABLE puzzles (
        key TEXT PRIMARY KEY,
        game TEXT NOT NULL,
        difficulty TEXT,
        data TEXT NOT NULL,
        created_at TEXT NOT NULL,
        taken INTEGER NOT NULL DEFAULT 1
    );
    CREATE INDEX puzzles_pool ON puzzles(game, difficulty, taken);
    CREATE TABLE runs (
        id TEXT PRIMARY KEY,
        token_hash TEXT NOT NULL,
        game TEXT NOT NULL,
        mode TEXT NOT NULL,
        puzzle_key TEXT NOT NULL,
        difficulty TEXT,
        day TEXT NOT NULL,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        guest_name TEXT,
        status TEXT NOT NULL DEFAULT 'playing',
        started_ms INTEGER NOT NULL,
        finished_ms INTEGER,
        seen_ms INTEGER NOT NULL,
        state TEXT NOT NULL DEFAULT '{}',
        score INTEGER,
        duration_ms INTEGER,
        attempts INTEGER,
        mistakes INTEGER NOT NULL DEFAULT 0,
        hints INTEGER NOT NULL DEFAULT 0
    );
    CREATE UNIQUE INDEX runs_daily_user ON runs(user_id, puzzle_key) WHERE user_id IS NOT NULL AND mode = 'daily';
    CREATE INDEX runs_board ON runs(puzzle_key, status, duration_ms);
    CREATE INDEX runs_best ON runs(game, mode, difficulty, status, duration_ms);
    CREATE INDEX runs_score ON runs(game, status, score);
    CREATE INDEX runs_user ON runs(user_id, game, started_ms);
    CREATE INDEX runs_open ON runs(status, day);
    CREATE TABLE streaks (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        game TEXT NOT NULL,
        current INTEGER NOT NULL,
        best INTEGER NOT NULL,
        total INTEGER NOT NULL,
        last_day TEXT NOT NULL,
        PRIMARY KEY (user_id, game)
    );
    CREATE INDEX streaks_board ON streaks(game, last_day, current);
    """,
    # chess: games (casual, ranked, tournament), Elo ratings, tournaments; queries in chessdb.py.
    # Games and tournaments outlive a deleted account (SET NULL): the opponent keeps the game,
    # the deleted side shows as "Gelöschtes Konto".
    """
    CREATE TABLE chess_ratings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        rating INTEGER NOT NULL,
        peak INTEGER NOT NULL,
        games INTEGER NOT NULL DEFAULT 0,
        wins INTEGER NOT NULL DEFAULT 0,
        losses INTEGER NOT NULL DEFAULT 0,
        draws INTEGER NOT NULL DEFAULT 0,
        updated_ms INTEGER NOT NULL
    );
    CREATE INDEX chess_ratings_board ON chess_ratings(rating);
    CREATE TABLE chess_tournaments (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        host_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        status TEXT NOT NULL DEFAULT 'lobby',
        base_ms INTEGER NOT NULL,
        inc_ms INTEGER NOT NULL,
        rated INTEGER NOT NULL DEFAULT 0,
        seeding TEXT NOT NULL,
        bracket TEXT,
        created_ms INTEGER NOT NULL,
        started_ms INTEGER,
        finished_ms INTEGER
    );
    CREATE INDEX chess_tournaments_open ON chess_tournaments(status);
    CREATE TABLE chess_entrants (
        id INTEGER PRIMARY KEY,
        tournament_id TEXT NOT NULL REFERENCES chess_tournaments(id) ON DELETE CASCADE,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        rating INTEGER NOT NULL,
        seed INTEGER,
        place INTEGER,
        joined_ms INTEGER NOT NULL
    );
    CREATE UNIQUE INDEX chess_entrants_once ON chess_entrants(tournament_id, user_id);
    CREATE INDEX chess_entrants_user ON chess_entrants(user_id);
    CREATE TABLE chess_games (
        id TEXT PRIMARY KEY,
        mode TEXT NOT NULL,
        rated INTEGER NOT NULL,
        status TEXT NOT NULL,
        white_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        black_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        white_guest TEXT,
        black_guest TEXT,
        white_token TEXT,
        black_token TEXT,
        white_base_ms INTEGER,
        black_base_ms INTEGER,
        inc_ms INTEGER NOT NULL DEFAULT 0,
        moves TEXT NOT NULL DEFAULT '',
        white_ms INTEGER,
        black_ms INTEGER,
        result TEXT,
        reason TEXT,
        white_rating INTEGER,
        black_rating INTEGER,
        white_delta INTEGER,
        black_delta INTEGER,
        tournament_id TEXT REFERENCES chess_tournaments(id) ON DELETE CASCADE,
        slot TEXT,
        armageddon INTEGER NOT NULL DEFAULT 0,
        created_ms INTEGER NOT NULL,
        finished_ms INTEGER
    );
    CREATE INDEX chess_games_white ON chess_games(white_id, finished_ms);
    CREATE INDEX chess_games_black ON chess_games(black_id, finished_ms);
    CREATE INDEX chess_games_status ON chess_games(status, finished_ms);
    CREATE INDEX chess_games_tournament ON chess_games(tournament_id);
    """,
    # Kniffel: games (casual lobbies, tournament matches) with their seats, tournaments; queries in
    # kniffeldb.py. A running game's state (dice, sheets, turn) is a JSON column without names;
    # like chess, games and tournaments outlive a deleted account (SET NULL).
    """
    CREATE TABLE kniffel_tournaments (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        host_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        status TEXT NOT NULL DEFAULT 'lobby',
        bracket TEXT,
        created_ms INTEGER NOT NULL,
        started_ms INTEGER,
        finished_ms INTEGER
    );
    CREATE INDEX kniffel_tournaments_open ON kniffel_tournaments(status);
    CREATE TABLE kniffel_entrants (
        id INTEGER PRIMARY KEY,
        tournament_id TEXT NOT NULL REFERENCES kniffel_tournaments(id) ON DELETE CASCADE,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        seed INTEGER,
        place INTEGER,
        joined_ms INTEGER NOT NULL
    );
    CREATE UNIQUE INDEX kniffel_entrants_once ON kniffel_entrants(tournament_id, user_id);
    CREATE INDEX kniffel_entrants_user ON kniffel_entrants(user_id);
    CREATE TABLE kniffel_games (
        id TEXT PRIMARY KEY,
        mode TEXT NOT NULL,
        status TEXT NOT NULL,
        reason TEXT,
        state TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 0,
        tournament_id TEXT REFERENCES kniffel_tournaments(id) ON DELETE CASCADE,
        slot TEXT,
        created_ms INTEGER NOT NULL,
        finished_ms INTEGER
    );
    CREATE INDEX kniffel_games_status ON kniffel_games(status, finished_ms);
    CREATE INDEX kniffel_games_tournament ON kniffel_games(tournament_id);
    CREATE TABLE kniffel_players (
        game_id TEXT NOT NULL REFERENCES kniffel_games(id) ON DELETE CASCADE,
        seat INTEGER NOT NULL,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        guest_name TEXT,
        token_hash TEXT,
        total INTEGER,
        place INTEGER,
        out TEXT,
        filled INTEGER NOT NULL DEFAULT 0,
        kniffels INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (game_id, seat)
    );
    CREATE INDEX kniffel_players_user ON kniffel_players(user_id, game_id);
    """,
    # Kniffel is called Pixel-Pasch ("Kniffel" is a trademark): tables, the counter column, the
    # indexes and the box "kniffel" (now "five_kind") in the stored states get the new names.
    """
    ALTER TABLE kniffel_tournaments RENAME TO pasch_tournaments;
    ALTER TABLE kniffel_entrants RENAME TO pasch_entrants;
    ALTER TABLE kniffel_games RENAME TO pasch_games;
    ALTER TABLE kniffel_players RENAME TO pasch_players;
    ALTER TABLE pasch_players RENAME COLUMN kniffels TO five_kinds;
    DROP INDEX kniffel_tournaments_open;
    DROP INDEX kniffel_entrants_once;
    DROP INDEX kniffel_entrants_user;
    DROP INDEX kniffel_games_status;
    DROP INDEX kniffel_games_tournament;
    DROP INDEX kniffel_players_user;
    CREATE INDEX pasch_tournaments_open ON pasch_tournaments(status);
    CREATE UNIQUE INDEX pasch_entrants_once ON pasch_entrants(tournament_id, user_id);
    CREATE INDEX pasch_entrants_user ON pasch_entrants(user_id);
    CREATE INDEX pasch_games_status ON pasch_games(status, finished_ms);
    CREATE INDEX pasch_games_tournament ON pasch_games(tournament_id);
    CREATE INDEX pasch_players_user ON pasch_players(user_id, game_id);
    UPDATE pasch_games SET state = replace(replace(replace(state,
        '"kniffel": ', '"five_kind": '), '"kniffels": ', '"fiveKinds": '), '"box": "kniffel"', '"box": "five_kind"');
    """,
    # Pixel-Link (short links under /s/); queries in linkdb.py. A link belongs to an account and
    # goes with it. Statistics are counters per day and per referring domain, never per visitor.
    """
    CREATE TABLE links (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE COLLATE NOCASE,
        target TEXT NOT NULL,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        custom INTEGER NOT NULL DEFAULT 0,
        enabled INTEGER NOT NULL DEFAULT 1,
        blocked INTEGER NOT NULL DEFAULT 0,
        expires_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        clicks INTEGER NOT NULL DEFAULT 0,
        bot_hits INTEGER NOT NULL DEFAULT 0,
        last_click_at TEXT,
        reports INTEGER NOT NULL DEFAULT 0,
        reported_at TEXT
    );
    CREATE INDEX links_user ON links(user_id, created_at);
    CREATE INDEX links_reported ON links(reports) WHERE reports > 0;
    CREATE TABLE link_days (
        link_id INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
        day TEXT NOT NULL,
        clicks INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (link_id, day)
    ) WITHOUT ROWID;
    CREATE TABLE link_referrers (
        link_id INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
        host TEXT NOT NULL,
        clicks INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (link_id, host)
    ) WITHOUT ROWID;
    """,
    # Pixel-Ships (naval battle for two); queries in shipsdb.py. The fleets and every shot are in
    # `state` (JSON); the figures of a seat are columns for statistics and the leaderboard.
    """
    CREATE TABLE ships_games (
        id TEXT PRIMARY KEY,
        mode TEXT NOT NULL,
        status TEXT NOT NULL,
        reason TEXT,
        state TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 0,
        turns INTEGER NOT NULL DEFAULT 0,
        created_ms INTEGER NOT NULL,
        finished_ms INTEGER
    );
    CREATE INDEX ships_games_status ON ships_games(status, finished_ms);
    CREATE TABLE ships_players (
        game_id TEXT NOT NULL REFERENCES ships_games(id) ON DELETE CASCADE,
        seat INTEGER NOT NULL,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        guest_name TEXT,
        token_hash TEXT,
        character TEXT,
        place INTEGER,
        out TEXT,
        shots INTEGER NOT NULL DEFAULT 0,
        hits INTEGER NOT NULL DEFAULT 0,
        sunk INTEGER NOT NULL DEFAULT 0,
        abilities INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (game_id, seat)
    );
    CREATE INDEX ships_players_user ON ships_players(user_id, game_id);
    """,
    # Sudoku replays can be switched off per account (on by default, as before)
    """
    ALTER TABLE users ADD COLUMN replays INTEGER NOT NULL DEFAULT 1;
    """,
    # Gamecenter (docs/gamecenter.md): coins with every booking, quests, badges, the days someone
    # played, notifications and the slot machine's spins. Everything goes with the account.
    # A booking with a `ref` exists once per account and kind (the unique index), so a reward can
    # never be paid twice, whoever asks how often.
    """
    CREATE TABLE wallets (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        balance INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0),
        earned INTEGER NOT NULL DEFAULT 0,
        -- 0 until the first evaluation has caught up on the games played before (gamify.evaluate)
        ready INTEGER NOT NULL DEFAULT 0,
        created_ms INTEGER NOT NULL,
        updated_ms INTEGER NOT NULL
    );
    CREATE INDEX wallets_earned ON wallets(earned);
    CREATE TABLE coin_tx (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        amount INTEGER NOT NULL,
        balance INTEGER NOT NULL,
        kind TEXT NOT NULL,
        ref TEXT,
        detail TEXT NOT NULL DEFAULT '{}',
        at_ms INTEGER NOT NULL
    );
    CREATE UNIQUE INDEX coin_tx_once ON coin_tx(user_id, kind, ref) WHERE ref IS NOT NULL;
    CREATE INDEX coin_tx_user ON coin_tx(user_id, id);
    CREATE INDEX coin_tx_day ON coin_tx(user_id, kind, at_ms);
    CREATE TABLE quests_done (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        quest TEXT NOT NULL,
        period TEXT NOT NULL,
        reward INTEGER NOT NULL,
        at_ms INTEGER NOT NULL,
        PRIMARY KEY (user_id, quest, period)
    ) WITHOUT ROWID;
    CREATE TABLE badges (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        badge TEXT NOT NULL,
        at_ms INTEGER NOT NULL,
        PRIMARY KEY (user_id, badge)
    ) WITHOUT ROWID;
    CREATE TABLE active_days (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        day TEXT NOT NULL,
        PRIMARY KEY (user_id, day)
    ) WITHOUT ROWID;
    CREATE TABLE notifications (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        data TEXT NOT NULL,
        at_ms INTEGER NOT NULL,
        seen INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX notifications_user ON notifications(user_id, id);
    CREATE TABLE slot_spins (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        bet INTEGER NOT NULL,
        payout INTEGER NOT NULL,
        reels TEXT NOT NULL,
        line TEXT,
        at_ms INTEGER NOT NULL
    );
    CREATE INDEX slot_spins_user ON slot_spins(user_id, id);
    """,
    # slot wins count as earned with their profit over the bet (wallet.book `earns`): the spins
    # before this get it added once
    """
    UPDATE wallets SET earned = earned + COALESCE(
        (SELECT SUM(payout - bet) FROM slot_spins s WHERE s.user_id = wallets.user_id AND payout > bet), 0
    );
    """,
    # the Giga-Slots (giga.py): one row per spin with its free spins; `win` is what the spin paid,
    # `payout` what is left after "double or nothing" (`gamble` rounds; `open` while allowed)
    """
    CREATE TABLE giga_spins (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        bet INTEGER NOT NULL,
        win INTEGER NOT NULL,
        payout INTEGER NOT NULL,
        times INTEGER NOT NULL,
        label TEXT,
        pattern TEXT,
        free INTEGER NOT NULL DEFAULT 0,
        gamble INTEGER NOT NULL DEFAULT 0,
        open INTEGER NOT NULL DEFAULT 0,
        at_ms INTEGER NOT NULL
    );
    CREATE INDEX giga_spins_user ON giga_spins(user_id, id);
    """,
    # Daily Coins (gamify.claim_daily): the day of the last claim and how many days in a row
    """
    ALTER TABLE wallets ADD COLUMN daily_day TEXT;
    ALTER TABLE wallets ADD COLUMN daily_streak INTEGER NOT NULL DEFAULT 0;
    """,
    # Blackjack (blackjack.py): one row per hand; `state` holds the shoe and the cards while it is
    # played (at most one open hand per account), `payout` and `label` are set when it is over
    """
    CREATE TABLE bj_hands (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        bet INTEGER NOT NULL,
        staked INTEGER NOT NULL,
        payout INTEGER,
        label TEXT,
        state TEXT NOT NULL,
        at_ms INTEGER NOT NULL,
        done_ms INTEGER
    );
    CREATE INDEX bj_hands_user ON bj_hands(user_id, id);
    CREATE UNIQUE INDEX bj_hands_open ON bj_hands(user_id) WHERE done_ms IS NULL;
    """,
    # Pixellette (rouletteroutes.py): one row per player and round, paid when it was spun;
    # `straight` marks a win on a single number, `players` how many had chips in that round
    """
    CREATE TABLE rl_rounds (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        table_id TEXT NOT NULL,
        number INTEGER NOT NULL,
        staked INTEGER NOT NULL,
        payout INTEGER NOT NULL,
        bets TEXT NOT NULL,
        straight INTEGER NOT NULL DEFAULT 0,
        players INTEGER NOT NULL DEFAULT 1,
        at_ms INTEGER NOT NULL
    );
    CREATE INDEX rl_rounds_user ON rl_rounds(user_id, id);
    """,
    # rated chess puzzles (chesspuzzles.py): a puzzle rating per account and every attempt; the
    # puzzle itself is copied into the attempt, so a later pool never changes a past one
    """
    CREATE TABLE chess_puzzle_ratings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        rating INTEGER NOT NULL,
        peak INTEGER NOT NULL,
        solved INTEGER NOT NULL DEFAULT 0,
        failed INTEGER NOT NULL DEFAULT 0,
        streak INTEGER NOT NULL DEFAULT 0,
        best_streak INTEGER NOT NULL DEFAULT 0,
        updated_ms INTEGER NOT NULL
    );
    CREATE INDEX chess_puzzle_ratings_board ON chess_puzzle_ratings(rating);
    CREATE TABLE chess_puzzle_attempts (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        puzzle_id TEXT NOT NULL,
        puzzle TEXT NOT NULL,
        puzzle_rating INTEGER NOT NULL,
        rating_before INTEGER NOT NULL,
        status TEXT NOT NULL,
        moves TEXT NOT NULL,
        delta INTEGER,
        started_ms INTEGER NOT NULL,
        finished_ms INTEGER
    );
    CREATE INDEX chess_puzzle_attempts_user ON chess_puzzle_attempts(user_id, id);
    CREATE UNIQUE INDEX chess_puzzle_attempts_open ON chess_puzzle_attempts(user_id) WHERE status = 'open';
    """,
    # chess game reviews: Stockfish's result per finished game, made once and kept with the game
    """
    CREATE TABLE chess_analyses (
        game_id TEXT PRIMARY KEY REFERENCES chess_games(id) ON DELETE CASCADE,
        data TEXT NOT NULL,
        created_ms INTEGER NOT NULL
    );
    """,
]


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(FILE) or ".", exist_ok=True)
    conn = sqlite3.connect(FILE, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i in range(version, len(MIGRATIONS)):
        conn.executescript(f"BEGIN; {MIGRATIONS[i]} PRAGMA user_version = {i + 1}; COMMIT;")
    return conn


_conn = _connect()
# one connection shared by the request threads, one statement at a time; reentrant so the
# helpers below also work inside transaction()
_lock = threading.RLock()


_depth = 0  # open transaction() blocks, guarded by _lock


@contextmanager
def transaction():
    """Several statements as one unit: nobody else writes in between, all or nothing.
    A transaction() inside another one simply joins it."""
    global _depth
    with _lock:
        if _depth:
            _depth += 1
            try:
                yield
            finally:
                _depth -= 1
            return
        _conn.execute("BEGIN IMMEDIATE")
        _depth = 1
        try:
            yield
        except BaseException:
            _depth = 0
            _conn.execute("ROLLBACK")
            raise
        _depth = 0
        _conn.execute("COMMIT")


@contextmanager
def savepoint(name: str):
    """Part of the open transaction that may fail on its own: an error rolls back only this part
    and is raised again (the caller decides whether the rest goes on)."""
    with _lock:
        if not _depth:
            raise RuntimeError("savepoint() needs an open transaction()")
        _conn.execute(f"SAVEPOINT {name}")
        try:
            yield
        except BaseException:
            _conn.execute(f"ROLLBACK TO {name}")
            _conn.execute(f"RELEASE {name}")
            raise
        _conn.execute(f"RELEASE {name}")


def _run(sql: str, *args):
    with _lock:
        return _conn.execute(sql, args)


def _one(sql: str, *args) -> sqlite3.Row | None:
    with _lock:
        return _conn.execute(sql, args).fetchone()


def _all(sql: str, *args) -> list[sqlite3.Row]:
    with _lock:
        return _conn.execute(sql, args).fetchall()


def iso(at: datetime) -> str:
    return at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now() -> str:
    return iso(datetime.now(timezone.utc))


def in_days(days: float) -> str:
    return iso(datetime.now(timezone.utc) + timedelta(days=days))


def close() -> None:
    with _lock:
        _conn.close()


# ---------- users ----------


def user_by_name(name: str):
    return _one("SELECT * FROM users WHERE name = ?", name)


def user_by_id(user_id: int):
    return _one("SELECT * FROM users WHERE id = ?", user_id)


def create_user(name: str, password_hash: str, recovery_hash: str) -> int:
    at = now()
    cur = _run(
        "INSERT INTO users (name, password_hash, recovery_hash, created_at, password_changed_at) VALUES (?, ?, ?, ?, ?)",
        name, password_hash, recovery_hash, at, at,
    )
    return cur.lastrowid


def set_password(user_id: int, password_hash: str, changed: bool = True) -> None:
    if changed:
        _run("UPDATE users SET password_hash = ?, password_changed_at = ? WHERE id = ?", password_hash, now(), user_id)
    else:  # same password, stronger hash
        _run("UPDATE users SET password_hash = ? WHERE id = ?", password_hash, user_id)


def set_recovery(user_id: int, recovery_hash: str) -> None:
    _run("UPDATE users SET recovery_hash = ? WHERE id = ?", recovery_hash, user_id)


def set_leaderboards(user_id: int, on: bool) -> None:
    _run("UPDATE users SET leaderboards = ? WHERE id = ?", 1 if on else 0, user_id)


def set_replays(user_id: int, on: bool) -> None:
    _run("UPDATE users SET replays = ? WHERE id = ?", 1 if on else 0, user_id)


def rename_user(user_id: int, name: str) -> None:
    _run("UPDATE users SET name = ? WHERE id = ?", name, user_id)


def delete_user(user_id: int) -> None:
    """Removes the account and, through the foreign keys, everything that belongs to it."""
    _run("DELETE FROM users WHERE id = ?", user_id)


def list_users() -> list[sqlite3.Row]:
    return _all("SELECT id, name, leaderboards, created_at FROM users ORDER BY name COLLATE NOCASE")


def count_users() -> int:
    return _one("SELECT COUNT(*) FROM users")[0]


# ---------- sessions ----------


def create_session(token_hash: str, user_id: int, expires_at: str) -> None:
    _run("INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
         token_hash, user_id, now(), expires_at)


def get_session(token_hash: str):
    """The session joined with its user (user columns plus token_hash and expires_at), or None."""
    return _one(
        "SELECT s.token_hash, s.expires_at, u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
        token_hash,
    )


def extend_session(token_hash: str, expires_at: str) -> None:
    _run("UPDATE sessions SET expires_at = ? WHERE token_hash = ?", expires_at, token_hash)


def delete_session(token_hash: str) -> None:
    _run("DELETE FROM sessions WHERE token_hash = ?", token_hash)


def delete_other_sessions(user_id: int, keep_hash: str) -> None:
    _run("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?", user_id, keep_hash)


def delete_all_sessions(user_id: int) -> None:
    _run("DELETE FROM sessions WHERE user_id = ?", user_id)


def user_sessions(user_id: int) -> list[sqlite3.Row]:
    return _all("SELECT created_at, expires_at FROM sessions WHERE user_id = ? ORDER BY created_at", user_id)


def purge_sessions() -> None:
    _run("DELETE FROM sessions WHERE expires_at < ?", now())
