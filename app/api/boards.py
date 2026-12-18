"""Leaderboards: a registry of boards, each a filter and an order over validated runs (or streaks).

A new board is one `Board` entry; the website renders every board from its metadata (`meta`).
Ties are always broken by the board's order, then the earlier finish, then the run id, so a
ranking never changes between two loads. Accounts appear only with `users.leaderboards = 1`;
guest boards list guest runs only.
"""

from dataclasses import dataclass, field

import daily
from db import _all

TOP = 50
# guest runs are deleted after this many days, so older guest boards would be empty
GUEST_DAYS = 7

# what a column shows, and the run column it comes from
COLUMNS = {
    "time": {"label": "Zeit", "kind": "time", "sql": "duration_ms"},
    "attempts": {"label": "Versuche", "kind": "count", "sql": "attempts"},
    "mistakes": {"label": "Fehler", "kind": "count", "sql": "mistakes"},
    "hints": {"label": "Hinweise", "kind": "count", "sql": "hints"},
    # Sudoku counts every press of its check button as a hint
    "checks": {"label": "Prüfen", "kind": "count", "sql": "hints"},
    "score": {"label": "Punkte", "kind": "count", "sql": "score"},
    "level": {"label": "Stufe", "kind": "level", "sql": "difficulty"},
    "date": {"label": "Tag", "kind": "date", "sql": "day"},
    "current": {"label": "Serie", "kind": "days", "sql": "current"},
    "best": {"label": "Beste", "kind": "days", "sql": "best"},
    "total": {"label": "Gelöst", "kind": "days", "sql": "total"},
    "longest": {"label": "Beste Serie", "kind": "days", "sql": "best"},
    # Pixelsweeper: every click that changed the board, mines flagged right (kept in `score`), games won
    "clicks": {"label": "Klicks", "kind": "count", "sql": "attempts"},
    "mines": {"label": "Minen", "kind": "count", "sql": "score"},
    "wins": {"label": "Siege", "kind": "count", "sql": "wins"},
}


@dataclass(frozen=True)
class Board:
    id: str
    game: str
    title: str
    subtitle: str
    # tab the board is shown under on the game page
    group: str
    columns: tuple[str, ...]
    # SQL over the runs table: which runs count and how they are ranked (best first)
    where: str = "status = 'won'"
    order: str = "duration_ms"
    # daily boards: one per day, runs of that day's puzzle only ({day} is filled in)
    daily_key: str | None = None
    mode: str | None = None
    difficulty: str | None = None
    audience: str = "accounts"  # accounts | guests
    # only the best run of every player (all-time boards)
    best_per_user: bool = False
    kind: str = "runs"  # runs | streak | solved (daily puzzles solved over all days) | mines (Pixelsweeper's flags)
    extra: dict = field(default_factory=dict)

    @property
    def daily(self) -> bool:
        return self.daily_key is not None or self.kind == "streak"


def _streak(game: str) -> Board:
    return Board(f"{game}-streak", game, "Serien", "Tage am Stück gelöst", "Serien", ("current", "best"), kind="streak")


def _alltime(game: str, columns: tuple[str, ...], order: str, where: str = "status = 'won'", title: str = "Bestzeiten") -> list[Board]:
    """The all-time boards of a daily game: every player's fastest solve, and who solved the most days.
    The fastest one is the game's record on the Bestenliste page."""
    return [
        Board(f"{game}-alltime", game, title, "Schnellste Lösung je Spieler, alle Tage", "Allzeit", (*columns, "date"),
              where=where, order=order, mode="daily", best_per_user=True),
        Board(f"{game}-solved", game, "Am häufigsten", "Gelöste Tage je Spieler", "Allzeit", ("total", "longest"), kind="solved"),
    ]


BOARDS: list[Board] = [
    # ----- Wordle -----
    # English (difficulty NULL) and German (difficulty "de") have a word of the day each, so
    # boards of their own; a Wordle in either language keeps the streak going
    Board("wordle-fastest", "wordle", "Am schnellsten", "Heute gelöst, nach Zeit", "Englisch", ("time", "attempts"),
          order="duration_ms, attempts", daily_key="wordle:{day}"),
    Board("wordle-fewest", "wordle", "Wenigste Versuche", "Heute gelöst, nach Versuchen", "Englisch", ("attempts", "time"),
          order="attempts, duration_ms", daily_key="wordle:{day}"),
    Board("wordle-de-fastest", "wordle", "Am schnellsten", "Heute gelöst, nach Zeit", "Deutsch", ("time", "attempts"),
          order="duration_ms, attempts", daily_key="wordle:de:{day}"),
    Board("wordle-de-fewest", "wordle", "Wenigste Versuche", "Heute gelöst, nach Versuchen", "Deutsch", ("attempts", "time"),
          order="attempts, duration_ms", daily_key="wordle:de:{day}"),
    *_alltime("wordle", ("time", "attempts"), "duration_ms, attempts", where="status = 'won' AND difficulty IS NULL",
              title="Bestzeiten · Englisch"),
    Board("wordle-de-alltime", "wordle", "Bestzeiten · Deutsch", "Schnellste Lösung je Spieler, alle Tage", "Allzeit",
          ("time", "attempts", "date"), order="duration_ms, attempts", mode="daily", difficulty="de", best_per_user=True),
    Board("wordle-guests", "wordle", "Gäste · Englisch", "Heute gelöst, ohne Konto", "Gäste", ("time", "attempts"),
          order="duration_ms, attempts", daily_key="wordle:{day}", audience="guests"),
    Board("wordle-de-guests", "wordle", "Gäste · Deutsch", "Heute gelöst, ohne Konto", "Gäste", ("time", "attempts"),
          order="duration_ms, attempts", daily_key="wordle:de:{day}", audience="guests"),
    _streak("wordle"),
    # ----- Sudoku -----
    Board("sudoku-daily", "sudoku", "Am schnellsten", "Heute gelöst, nach Zeit", "Heute", ("time", "mistakes", "checks"),
          order="duration_ms, mistakes", daily_key="sudoku:daily:{day}"),
    # mistakes only show when checking, so the fewest checks come first (as Zip's hints)
    Board("sudoku-clean", "sudoku", "Ohne Hilfe", "Heute gelöst, wenigste Prüfungen", "Heute", ("checks", "mistakes", "time"),
          order="hints, mistakes, duration_ms", daily_key="sudoku:daily:{day}"),
    # the daily level changes with the weekday, so the record shows on which one it was set
    *_alltime("sudoku", ("time", "level"), "duration_ms, mistakes"),
    Board("sudoku-daily-guests", "sudoku", "Gäste", "Tages-Sudoku ohne Konto", "Gäste", ("time", "mistakes", "checks"),
          order="duration_ms, mistakes", daily_key="sudoku:daily:{day}", audience="guests"),
    *[
        Board(f"sudoku-{level}", "sudoku", name, "Bestzeit je Spieler, freie Sudokus", "Freies Spiel", ("time", "mistakes", "checks"),
              order="duration_ms, mistakes", mode="free", difficulty=level, best_per_user=True)
        for level, name in (("easy", "Leicht"), ("medium", "Mittel"), ("hard", "Schwer"), ("expert", "Experte"), ("malte", "Malte"))
    ],
    _streak("sudoku"),
    # ----- Zip (game id "puzzles") -----
    Board("puzzles-fastest", "puzzles", "Am schnellsten", "Heute gelöst, nach Zeit", "Heute", ("time", "hints"),
          order="duration_ms, hints", daily_key="puzzles:{day}"),
    Board("puzzles-clean", "puzzles", "Ohne Hilfe", "Heute gelöst, wenigste Hinweise", "Heute", ("hints", "time"),
          order="hints, duration_ms", daily_key="puzzles:{day}"),
    *_alltime("puzzles", ("time", "hints"), "duration_ms, hints"),
    Board("puzzles-guests", "puzzles", "Gäste", "Heute gelöst, ohne Konto", "Gäste", ("time", "hints"),
          order="duration_ms, hints", daily_key="puzzles:{day}", audience="guests"),
    _streak("puzzles"),
    # ----- Pixelsweeper -----
    Board("pixelsweeper-fastest", "pixelsweeper", "Am schnellsten", "Heute gelöst, nach Zeit", "Heute", ("time", "clicks"),
          order="duration_ms, attempts", daily_key="pixelsweeper:{day}"),
    # the board is the same for everyone, so its clicks compare: the fewest is the cleanest game
    Board("pixelsweeper-clicks", "pixelsweeper", "Wenigste Klicks", "Heute gelöst, nach Klicks", "Heute", ("clicks", "time"),
          order="attempts, duration_ms", daily_key="pixelsweeper:{day}"),
    *_alltime("pixelsweeper", ("time", "level"), "duration_ms, attempts"),
    Board("pixelsweeper-mines", "pixelsweeper", "Minenjäger", "Richtig markierte Minen je Spieler, alle Spiele", "Allzeit",
          ("mines", "wins"), kind="mines"),
    Board("pixelsweeper-guests", "pixelsweeper", "Gäste", "Heute gelöst, ohne Konto", "Gäste", ("time", "clicks"),
          order="duration_ms, attempts", daily_key="pixelsweeper:{day}", audience="guests"),
    *[
        Board(f"pixelsweeper-{level}", "pixelsweeper", name, "Bestzeit je Spieler, freie Spiele", "Freies Spiel", ("time", "clicks"),
              order="duration_ms, attempts", mode="free", difficulty=level, best_per_user=True)
        for level, name in (("easy", "Leicht"), ("medium", "Mittel"), ("hard", "Schwer"))
    ],
    _streak("pixelsweeper"),
    # ----- Snake -----
    Board("snake-score", "snake", "Highscore", "Meiste Punkte je Spieler", "Allzeit", ("score", "time"),
          where="status = 'done'", order="score DESC, duration_ms", mode="endless", best_per_user=True),
    Board("snake-survival", "snake", "Am längsten", "Längste Runde je Spieler", "Allzeit", ("time", "score"),
          where="status = 'done'", order="duration_ms DESC, score DESC", mode="endless", best_per_user=True),
    # ----- Schach-Puzzle des Tages -----
    Board("chess-daily-fastest", "chess-daily", "Am schnellsten", "Heute gelöst, nach Zeit", "Heute", ("time", "mistakes", "hints"),
          order="duration_ms, mistakes, hints", daily_key="chess-daily:{day}"),
    Board("chess-daily-clean", "chess-daily", "Ohne Fehler", "Heute gelöst, wenigste Fehler", "Heute", ("mistakes", "hints", "time"),
          order="mistakes, hints, duration_ms", daily_key="chess-daily:{day}"),
    *_alltime("chess-daily", ("time", "mistakes"), "duration_ms, mistakes"),
    Board("chess-daily-guests", "chess-daily", "Gäste", "Heute gelöst, ohne Konto", "Gäste", ("time", "mistakes", "hints"),
          order="duration_ms, mistakes, hints", daily_key="chess-daily:{day}", audience="guests"),
    _streak("chess-daily"),
    # ----- Puzzle Rush (accounts only): the best run per player and mode -----
    *[
        Board(f"chess-rush-{mode}", "chess-rush", name, "Meiste gelöste Puzzles je Spieler", "Bestwerte", ("score", "mistakes", "date"),
              where="status = 'done'", order="score DESC, mistakes, duration_ms", mode="free", difficulty=mode, best_per_user=True)
        for mode, name in (("3", "3 Minuten"), ("5", "5 Minuten"), ("survival", "Survival"))
    ],
]

BY_ID = {b.id: b for b in BOARDS}


def for_game(game: str) -> list[Board]:
    return [b for b in BOARDS if b.game == game]


def meta(board: Board) -> dict:
    return {
        "id": board.id,
        "title": board.title,
        "subtitle": board.subtitle,
        "group": board.group,
        "daily": board.daily,
        "guests": board.audience == "guests",
        "difficulty": board.difficulty,
        "columns": [{"key": c, "label": COLUMNS[c]["label"], "kind": COLUMNS[c]["kind"]} for c in board.columns],
    }


def oldest_day(board: Board, today: str) -> str | None:
    return daily.shift(today, -GUEST_DAYS + 1) if board.audience == "guests" else None


def _row(board: Board, r, me_user: int | None, me_run: str | None) -> dict:
    row = {
        "rank": r["rank"],
        "name": r["name"],
        "guest": r["user_id"] is None,
        "me": (me_user is not None and r["user_id"] == me_user) or (me_run is not None and r["id"] == me_run),
    }
    if board.kind == "runs":
        row["solved"] = r["status"] in ("won", "done")
        row["day"] = r["day"]
    for c in board.columns:
        row[c] = r[COLUMNS[c]["sql"]]
    return row


def _runs_sql(board: Board) -> tuple[str, str]:
    """The ranked runs of a board (CTE) and the order of the outer query."""
    audience = "r.user_id IS NULL" if board.audience == "guests" else "r.user_id IS NOT NULL AND u.leaderboards = 1"
    filters = ["r.game = ?", audience, f"({board.where})"]
    if board.daily_key:
        filters.append("r.puzzle_key = ?")
    if board.mode:
        filters.append("r.mode = ?")
    if board.difficulty:
        filters.append("r.difficulty = ?")
    order = f"{board.order}, finished_ms, id"
    partition = "COALESCE(r.user_id, r.id)" if board.best_per_user else "r.id"
    sql = f"""
        WITH best AS (
            SELECT r.id, r.user_id, COALESCE(u.name, r.guest_name) AS name, r.status, r.score, r.duration_ms,
                   r.attempts, r.mistakes, r.hints, r.finished_ms, r.day, r.difficulty,
                   ROW_NUMBER() OVER (PARTITION BY {partition} ORDER BY {board.order}, r.finished_ms, r.id) AS nth
            FROM runs r LEFT JOIN users u ON u.id = r.user_id
            WHERE {' AND '.join(filters)}
        ),
        ranked AS (SELECT *, ROW_NUMBER() OVER (ORDER BY {order}) AS rank FROM best WHERE nth = 1)
    """
    return sql, order


def _runs_args(board: Board, day: str) -> list:
    args: list = [board.game]
    if board.daily_key:
        args.append(board.daily_key.format(day=day))
    if board.mode:
        args.append(board.mode)
    if board.difficulty:
        args.append(board.difficulty)
    return args


_STREAK_SQL = """
    WITH ranked AS (
        SELECT NULL AS id, s.user_id, u.name, s.current, s.best,
               ROW_NUMBER() OVER (ORDER BY s.current DESC, s.best DESC, s.user_id) AS rank
        FROM streaks s JOIN users u ON u.id = s.user_id
        WHERE s.game = ? AND s.last_day >= ? AND s.current > 0 AND u.leaderboards = 1
    )
"""

_SOLVED_SQL = """
    WITH ranked AS (
        SELECT NULL AS id, s.user_id, u.name, s.total, s.best,
               ROW_NUMBER() OVER (ORDER BY s.total DESC, s.best DESC, s.user_id) AS rank
        FROM streaks s JOIN users u ON u.id = s.user_id
        WHERE s.game = ? AND s.total > 0 AND u.leaderboards = 1
    )
"""


# a flag only counts on a mine (minesweeper.figures), in games played to their end
_MINES_SQL = """
    WITH ranked AS (
        SELECT NULL AS id, r.user_id, u.name, SUM(r.score) AS score, SUM(r.status = 'won') AS wins,
               ROW_NUMBER() OVER (ORDER BY SUM(r.score) DESC, SUM(r.status = 'won') DESC, r.user_id) AS rank
        FROM runs r JOIN users u ON u.id = r.user_id
        WHERE r.game = ? AND r.status IN ('won', 'lost') AND u.leaderboards = 1
        GROUP BY r.user_id HAVING SUM(r.score) > 0
    )
"""


def ranking(board: Board, day: str, me_user: int | None = None, me_run: str | None = None, limit: int = TOP) -> dict:
    """Top `limit` rows of a board for `day`, and the viewer's own row if it is further down."""
    if board.kind == "streak":
        # streaks still alive on `day`: solved that day or the day before
        sql, args = _STREAK_SQL, [board.game, daily.shift(day, -1)]
    elif board.kind == "solved":
        sql, args = _SOLVED_SQL, [board.game]
    elif board.kind == "mines":
        sql, args = _MINES_SQL, [board.game]
    else:
        sql, args = _runs_sql(board)[0], _runs_args(board, day)
    rows = _all(f"{sql} SELECT * FROM ranked ORDER BY rank LIMIT ?", *args, limit)
    top = [_row(board, r, me_user, me_run) for r in rows]
    me = None
    if not any(r["me"] for r in top) and (me_user is not None or me_run is not None):
        who, value = ("user_id = ?", me_user) if me_user is not None else ("id = ?", me_run)
        mine = _all(f"{sql} SELECT * FROM ranked WHERE {who} ORDER BY rank LIMIT 1", *args, value)
        me = _row(board, mine[0], me_user, me_run) if mine else None
    total = _all(f"{sql} SELECT COUNT(*) AS n FROM ranked", *args)[0]["n"]
    return {"board": meta(board), "day": day if board.daily else None, "rows": top, "me": me, "total": total}
