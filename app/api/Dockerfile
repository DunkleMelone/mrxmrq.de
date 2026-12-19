FROM python:3.12-alpine3.24

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ACCOUNTS_DB=/data/accounts.db

WORKDIR /app

COPY api/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
# Stockfish (GPL-3.0-or-later) for the chess game review: a separate program, spoken to over UCI
RUN apk add --no-cache stockfish

COPY api/main.py api/web.py api/errors.py api/db.py api/gamedb.py api/security.py api/limits.py api/admin.py \
     api/daily.py api/streaks.py api/boards.py api/games.py \
     api/wordle.py api/sudoku.py api/zipgame.py api/minesweeper.py api/snake.py \
     api/rooms.py api/quizboard.py api/quizgame.py api/quizroutes.py \
     api/knockout.py api/chessrules.py api/chessgame.py api/chessqueue.py api/chesstournament.py api/elo.py api/chessdb.py api/chessroutes.py api/chessanalysis.py api/chesspuzzles.py api/chess-puzzles.json api/chess-puzzle-pool.tsv api/chessdaily.py api/chessrush.py \
     api/paschrules.py api/paschgame.py api/paschdb.py api/paschroutes.py \
     api/shipsrules.py api/shipsgame.py api/shipsdb.py api/shipsroutes.py \
     api/slfrules.py api/slfgame.py api/slfroutes.py \
     api/linkrules.py api/linkdb.py api/linkroutes.py \
     api/kino.py api/kinoroutes.py \
     api/aioroutes.py \
     api/rewards.py api/wallet.py api/quests.py api/gamify.py api/slots.py api/giga.py api/blackjack.py api/roulette.py api/rouletteroutes.py api/gcroutes.py ./
COPY api/words ./words
COPY api/quiz-presets ./quiz-presets

# /data holds the SQLite file; a new volume takes over this owner
RUN addgroup -S app && adduser -S -H -G app app && mkdir -p /data && chown app:app /data

USER app

EXPOSE 3000

# one process: the attempt limits live in memory; no access log (no IP addresses on disk);
# WebSocket messages up to 64 KiB (rooms.py takes 32 KiB, uvicorn would read 16 MiB first)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "3000", "--workers", "1", "--no-server-header", "--no-access-log", "--ws-max-size", "65536"]
