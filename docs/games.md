# Browser Games

Five games under `/games/`: **Wordle**, **Sudoku**, **Pixelsweeper**, **Snake** and the logic puzzle **Zip** (route `/games/puzzles/`, game id `puzzles`). The **Pixel-Quiz** (a quiz show with lobbies), **Schach** (online chess) **Pixel-Pasch** (dice with friends), **Pixel-Ships** (naval battle for two) and **Stadt, Land, Fluss** (words with friends) work differently and have their own sections ([Pixel-Quiz](#pixel-quiz), [Schach](#schach), [Pixel-Pasch](#pixel-pasch), [Pixel-Ships](#pixel-ships), [Stadt, Land, Fluss](#stadt-land-fluss)). Four of them have a daily puzzle that is the same for everyone; all of them have leaderboards. Guests can play without an account; accounts get streaks, statistics and the account leaderboards.

```
browser (static page) ──/api/games/…──▶ api (games.py) ──▶ SQLite: puzzles, runs, streaks
  moves only                              checks moves, keeps solutions, ends runs, ranks
```

Every game played to its end by an account brings coins and counts for quests and badges: see [gamecenter.md](gamecenter.md).

The rule of the whole design: **the server is the referee.** The browser sends moves (a guess, a grid, a path, Snake's steering), never a score, a time or a streak. Every game played is a *run* with the server's start and end time.

## Games

| Game | Modes | What the browser sends | What the server checks |
|---|---|---|---|
| Wordle | daily | one guess at a time | word in the list, feedback (also for repeated letters), at most six tries; the answer is sent only after the game |
| Sudoku | daily, free (easy, medium, hard, expert) | the grid on "check" and at the end; entries and notes as progress | givens unchanged, the full grid equals the solution; "check" returns wrong cells, each new one costs a heart and counts as a mistake, the last heart lost ends it as lost |
| Zip | daily | the path (progress, hint, end) | every cell once, neighbours only, no wall crossed, numbers in order, ends on the highest |
| Pixelsweeper | daily, free (easy, medium, hard) | clicks in small batches: open, flag, chord | the server keeps the mines, opens the cells and ends the run on the mine or the last safe cell; the mines leave it only after the end |
| Snake | endless | the steering log and the number of moves | replays the round with the run's seed: score and survival time come from the replay; a round may not be faster than the server's clock allows |

### Wordle

NYT rules: five letters, six tries, green/yellow/grey. There are two words of the day: the original in **English**, and one in **German** (since December 2026, asked for by a player). The switch above the board picks one (`?lang=de`, the last choice is kept in `localStorage` under `wordle:lang`); each language is a daily puzzle of its own with its own run, so a player can solve both. For the server a German run is a Wordle run with `difficulty = 'de'` and the key `wordle:de:<day>`; English runs keep `difficulty` NULL and the key `wordle:<day>`. Both pay the same coins, both count for the daily quest "Wort des Tages", and a Wordle solved in either language keeps the one Wordle streak going (a day counts once). The puzzle number is the same in both languages.

English: The word of the day is taken from `app/api/words/answers.txt` in a secret order (HMAC of the pepper), no word repeats before the list is used up. Guesses may be any word of `app/api/words/allowed.txt` or an answer: the server checks every guess (the browser has no word list), refuses anything else with 422 and doesn't count it as a try. So obscure but real words (ENABLE has e.g. *aalii*, *ouphe*) are accepted as guesses although they are never answers, as in the original.

A Wordle has no start button: the empty board is there to type on, and the first word starts the run and its clock in one request (`guess` on `/start`). Before that word nobody knows anything about the answer, so there is nothing to hide and nothing the time would measure. A refused word starts nothing and uses up no limit. A solution at the first try therefore takes no time at all.

Word lists:

- `answers.txt` (≈ 2000 words): the five-letter words of SCOWL/ESDB size 35 (common words) that are also in ENABLE, without simple plurals and past tenses and without a few unsuitable words. Generated with <https://app.aspell.net/create> (size 35, US, no variants); the ESDB copyright and permission notice is kept at the top of the file, as its licence requires.
- `allowed.txt` (≈ 8600 words): all five-letter words of ENABLE2K (public domain) plus the answers.

German: the letters are A–Z plus Ä, Ö and Ü as letters of their own (the keyboard is QWERTZ with the umlauts; words with ß are left out, as the keyboard has none). The browser sends NFC, the server normalises again. Both lists are built by `app/scripts/build-wordle-de.py` (usage in the file):

- `de-allowed.txt` (≈ 4450 words): every five-letter word of igerman98 by Björn Jacke (the German Hunspell dictionary, GPL-2+, taken from Debian's `wngerman`), lower case. The file keeps its licence notice; it is data the API reads, not part of the MIT-licensed code.
- `de-answers.txt` (≈ 1700 words): the 2000 most frequent of those in German subtitles ([FrequencyWords](https://github.com/hermitdave/FrequencyWords), OpenSubtitles 2018, MIT), without the words in the script's `EXCLUDE`: names, places, brands, English words, crude or hurtful words and odd inflected forms. Inflected forms that people use (`sagte`, `macht`, `bäume`) stay, unlike in English.

No external API is used: the NYT's daily word is not an official API, its terms forbid scraping, and the answer is public every morning (a speed leaderboard would be meaningless). The api container has no internet access anyway.

### Sudoku

`app/api/sudoku.py` fills a grid by randomised backtracking and removes cells in symmetric pairs as long as the puzzle keeps exactly one solution. A solver that only uses human techniques rates it:

| Difficulty | Givens | Needs |
|---|---|---|
| easy | 36–40 | singles |
| medium | 29–34 | singles |
| hard | 24–30 | pointing, box/line, naked pairs (or hidden pairs, naked triples, X-Wing) |
| expert | 20–27 | hidden pairs, triples, X-Wing or more |

The daily Sudoku's difficulty follows the weekday: Monday easy, Tuesday/Wednesday/Sunday medium, Thursday/Friday hard, Saturday expert. Free Sudokus are taken from a pool of five ready puzzles per difficulty.

### Malte mode (16 × 16)

A fifth level of the free Sudokus, `malte` (never a daily puzzle): 16 × 16 with boxes of 4 × 4 and the symbols 1–9 and A–G. Grids are strings of 256 symbols from `sudoku.SYMBOLS` ("0" empty, "A" = 10 … "G" = 16); everything that handles a grid (server and browser) tells the size by its length, so the 9 × 9 code paths stayed as they were and the daily puzzles come out exactly as before (checked against a snapshot when the mode was added).

- **Generating**: a full grid from a valid pattern, shuffled by rows in bands, bands, columns in stacks, stacks and symbols (backtracking takes too long at this size). Cells go in symmetric pairs only while the human solver still finishes the puzzle with techniques up to level 3 (`_dig_logical`): every step is forced, so the solution is unique, and the puzzle stays fair. That takes about 2 seconds and leaves about 100 givens (39 %), rated 2 or 3 like hard (`TARGETS["malte"]`: 90–110 givens, levels 2–3). Brute-force counting of solutions would take minutes per puzzle here.
- **Playing**: the same rules as 9 × 9, hearts included. Notes use bits 0–15. Keys 1–9 and A–G (case doesn't matter); the pad shows 16 buttons (4 × 4, on phones two rows of eight). The board keeps the 9 × 9's overall size (cells of 17–35px instead of 30–62px), digits in the smaller pixel size.
- **Replays**: digits 10–16 are logged as the base-36 digits a–g, so old 9 × 9 logs read as before.
- **Rewards**: free play × 4 (hard 2.2, expert 3), fast at 20 minutes, slow at 90. A leaderboard "Malte" under "Freies Spiel", the epic quest "Malte bezwungen", and a Malte Sudoku counts for "Harte Nuss".

Opening Sudoku shows a choice (`DailyHub.svelte`, shared with Pixelsweeper): today's puzzle, with its level and whether it is open, going or done, and a free game by level. The board has its own address, `/games/sudoku/?play=daily` or `?play=easy`, so a reload stays on it and the back button leads to the choice. Only a click starts a run. An address alone continues what is going and otherwise leads to the choice, so a shared or reloaded link never starts a clock. Today's puzzle, once started, opens directly when someone comes back; the way back from a board (`?play=choice`) still shows the choice, so a free game stays within reach.

### Sudoku hearts

Every Sudoku (daily and free, accounts and guests) starts with 3 hearts (`sudoku.HEARTS`). "Prüfen" costs one heart for every wrong cell it finds; a cell that still holds the same wrong digit it was caught with costs nothing a second time (it is already marked red). When the last heart goes, the Sudoku is lost on the spot: the solution is shown, a daily puzzle can't be tried again that day, the streak breaks as with giving up. Filling the grid wrongly (the 422 of `solve`) costs nothing, it says nothing about which cell is wrong.

The server counts them in the run's state (`heartsLost`, and `flagged`: per cell the wrong digit already paid for); `POST /state` from the browser can't change them (`sudoku.SERVER_KEYS`). `mistakes` is the number of hearts lost (before 13 Nov 2026 it counted every wrong cell of every check). The check request carries the replay log, so a game lost by its last heart keeps its replay; the replay player shows the hearts going for games played with hearts (`hearts` in the replay, from `heartsLost` in the state).

### Sudoku replays

A finished Sudoku of an account (daily or free, solved or given up) keeps how it was played, and the band "Replays" on the Sudoku page plays it back on the game's own board (`sudoku/Replays.svelte`, `ReplayPlayer.svelte`): play/pause, restart, one move back or ahead, 0.5× to 4×, a timeline to jump, and "Lange Pausen kürzen" (at most 5 s between two moves, on by default; the timeline keeps the real time).

- **Recording** (`sudoku/replay.ts`, `MoveLog`): every action as `<tenths of a second since the last one in base 36><op>`, comma-separated: `p<cell><digit>` a digit (0 clears), `n<cell><digit>` a note, `u`/`r` undo/redo, `c` the check button, `s` a reload (the undo history starts again). Cells are two base-36 characters, so an action is 2–6 characters. The log lives in local storage while the game is going (a reload continues it; logs untouched for 7 days are removed) and goes to the server once, with `solve` or `give-up` (nginx allows 64 KB for those two). No request per move.
- **A log has to add up**: on a reload the board the server saved must come out of the log; if the save is a little behind (a reload right after a move), the log is cut back to it. Another device or an older save: that run gets no replay. Recording never stops the game.
- **The server checks** (`sudoku.clean_moves`): well-formed, at most 6000 actions, no given touched, not longer than the run; a solved run's log must end on the solution, played with the same rules as the browser (a digit takes itself out of the notes of its peers, undo keeps 500 steps; `fixtures/sudoku-replay.json` is played by both test suites). A log that fails is left out, the result counts all the same. It is stored in the run's `state` (`moves`, `moveCount`: entries, notes, undo and redo), so no new table; guests keep none.
- **Recording can be switched off** in the account settings ("Meine Sudoku-Partien als Replay aufnehmen", `users.replays`, on by default): then the browser records nothing and the server keeps no log even if one is sent (an old tab); earlier replays are hidden from others until it is switched on again.
- **Who sees what** (`GET /api/games/sudoku/replays?mode=daily&day=…` or `?mode=free&level=…`, `GET /api/games/sudoku/replays/<run>`): accounts with "Mit meinem Namen auf Bestenlisten erscheinen" and replays on only; one's own replays are always listed and open for oneself. Today's daily replays show the solution, so they open only for someone who finished today's puzzle; older days are open to everyone. Free Sudokus are never handed out twice, so their replays are open; the list shows the latest 50. Abandoned games have no replay (their log never leaves the browser).

### Start of the daily puzzles

Before Sudoku, Zip and the daily Pixelsweeper are started, their pages show a pixelated picture of a board behind the start button (`StartGate.svelte`, `veil.ts`; Pixelsweeper's in the size of the day's level). The picture is **not** the puzzle: it is drawn in the browser from the date and looks like the game. The puzzle only leaves the server with the start, so nobody can read it from the network and solve it before the clock runs. From the start on the picture is gone for that day: the choice of Sudoku shows the real board, also once it is finished.

### Zip

`app/api/zipgame.py`: a random path through all cells (a serpentine shuffled with backbite moves) and numbers on some of its cells. A solver counts the paths that fit (it stops at two); while there is another one, a wall goes on one of its edges that the intended path does not use (up to a budget), then a number in the middle of where it leaves the intended path. Every puzzle therefore has exactly one solution. Size, numbers and walls change with the weekday (6 × 6 to 8 × 8). The puzzle data has a `format` field, so other daily puzzle types can be added later.

A hint draws the next piece of the path (up to the next number, at most four cells) and is counted. Since the rules can be checked completely in the browser, there are no failed attempts: the path is sent when it is complete.

### Pixelsweeper

Minesweeper under its own name (like Pixel-Pasch, Pixel-Ships), route `/games/pixelsweeper/`, game id `pixelsweeper`; the code keeps the genre's name (`app/api/minesweeper.py`, `src/lib/games/minesweeper/`). Open every cell without a mine; a number tells how many of its eight neighbours hide one. The three classic levels:

| Level | Board | Mines |
|---|---|---|
| easy | 9 × 9 | 10 |
| medium | 16 × 16 | 40 |
| hard | 22 × 22 | 99 (the classic expert count and density, on a square board like the others) |

- **No guessing**: every board, daily and free, is checked by a solver that reasons like a person (a number with all its mines found frees its other neighbours, one with as many hidden neighbours as missing mines makes them all mines, two overlapping numbers compare how many mines fit into their shared cells, at the end the count of mines left decides). Boards it can't finish are drawn again: a hard one takes a few to a few dozen tries, about 50 ms. If a free board isn't found within 300 tries a classic one is taken (never seen in tests). The solver checks every conclusion against the real mines and raises if one were wrong.
- **Daily**: drawn with `daily.rng`, the level follows the weekday (Monday easy, Tuesday to Thursday and Sunday medium, Friday and Saturday hard). It starts with an opening already uncovered, the biggest empty region of the board, the same for everyone, and is started with the start gate like Sudoku (the clock runs from the start).
- **Free**: the board is drawn on the first click with that cell and its eight neighbours free of mines, so the first click always opens a region; the run and its clock start with that click (`reveal` on `/start`, like Wordle's first word). Before it the page shows the covered board of the level. The board lives in the run's state (`board`), not in `puzzles`: nobody else plays it, and it goes with the run. Opening another game abandons the open one (`new`).
- **Moves**: `r<cell>` opens a covered cell (an empty one spreads to its neighbours), `f<cell>` puts a flag on or takes it off, `c<cell>` on a number whose flags are complete opens its other neighbours (a wrong flag makes it open a mine, and every mine it opens goes off). The browser sends what piled up while the last request was on its way (at most 300 moves), shows flags and pressed cells at once and replaces them with the server's answer. A move that changes nothing (a click on an open cell, a chord with too few flags) is no click.
- **What the browser sees**: one character per cell, `.` covered, `F` flag, `0`–`8` open; after the end also `*` a mine, `X` one that went off, `W` a flag on a safe cell, plus the 3BV (fewest clicks without flags), the mines flagged right and those that went off. The data export leaves the board out of a game still going.
- **Figures of a run**: `attempts` = clicks, `score` = mines flagged right at the end (a flag on a safe cell never counts), `mistakes` = mines that went off (one, or several from a chord). Give up ends a daily as lost.
- **Statistics** (`GET /pixelsweeper/stats`, `minesweeper`): games played (won, lost, abandoned), win rate, time played (finished games), average win, mines found and set off, and per level games, wins, best and average time over daily and free games; as for every daily game also the streak, daily best and average time and the last days. They come from one `GROUP BY` query (`gamedb.run_totals`), not from loading every run.

Browser: `src/lib/games/minesweeper/` (`logic.ts` with `logic.test.ts`: what a click means, the overlay of moves on their way, the queue, turning the board; `Board.svelte`; `Flag.svelte`). Click opens, right click or a long press (350 ms) flags, a click on a number chords; "Flagge" swaps both for touch; keyboard: arrows, Enter or Space, F. Cells are whole pixels from 22 to 44 px; a board that doesn't fit across at 22 px (hard on phones) scrolls sideways inside its frame, never the page. `layout` can turn a board that is wider than tall on its side; with three square levels that never happens now.

### Snake

20 × 15 cells, one move per tick, 140 ms per move at the start and 4 ms less per apple (at least 60 ms). Apples are placed by a xorshift32 generator seeded per run.

**Super apple:** three apples in quick succession (each at most 25 moves after the one before) bring a golden super apple on top of the normal one. It stays for 40 moves (it blinks during the last 10), is worth 5 points and makes the snake one cell longer, but not faster: the pace follows the normal apples. The next one needs a new combo of three, and there is never more than one. Everything counts in moves, not milliseconds, so the replay gets the same result. The header shows the combo (`0/3` … `Super!`; hidden speed figure on phones), the result card apples and super apples. The run's state keeps the number of super apples (`supers`).

The engine exists twice with the same rules: `app/api/snake.py` and `app/src/lib/games/snake/engine.ts`. `app/api/fixtures/snake-vectors.json` holds games that both test suites replay; **change both engines together** and regenerate the vectors with `cd app/api && .venv/bin/python fixtures/make_snake_vectors.py` (hand-written games keep their inputs, bots play again: four go for super apples, one ignores them so one also runs out).

The browser records the tick of every turn (`"<ticks since the last turn in base 36><u|d|l|r>"`, comma-separated). Guests play locally (best score in local storage), accounts start a server run and send the log at the end. nginx allows 64 KB for this one request (`/api/games/runs/<id>/end`), everything else under `/api/` stays at 8 KB.

## Daily Puzzles

- **The day** runs from midnight to midnight in Europe/Berlin (`app/api/daily.py`, `GAMES_TIMEZONE`). Everything daily uses this one boundary: puzzles, leaderboards, streaks.
- **Keys**: `wordle:2026-11-02` (German: `wordle:de:2026-11-02`), `sudoku:daily:2026-11-02`, `puzzles:2026-11-02`, `pixelsweeper:2026-11-02`. The server derives them; the browser never sends a day.
- **Same for everyone**: the daily puzzle is generated with `random.Random(HMAC(pepper, key))`, so nobody can compute tomorrow's, and stored in the `puzzles` table the first time it is needed. After that it is read from the database; later code changes never change a day that has already started.
- **Prepared in advance**: a background thread of the api generates today's and tomorrow's puzzles and refills the Sudoku pool every 10 minutes (`GAMES_PREPARE=0` switches it off, e.g. for tests).
- **One run per account and day**: a unique index on `(user_id, puzzle_key)`. Starting again (refresh, another device) returns the same run with its progress.
- **A run ends once**: the end is an `UPDATE … WHERE status = 'playing'` in the same transaction as the streak update. A repeated submission changes nothing.
- **Expiry**: a daily run can only be played on its day. Runs left unfinished count as `abandoned` (daily ones after their day, Snake after 2 hours, free Sudokus after 30 days).

## Streaks

`app/api/streaks.py`, per account and game, derived from solved daily puzzles only:

- solving today continues the streak if yesterday was solved too, otherwise it starts at 1
- a day without a solved puzzle breaks it; it shows as 0 from the day after the gap
- solving the same day again changes nothing; failed and abandoned games never count
- `best` and `total` are kept alongside; `derive()` computes the same from the history of solved days (the tests compare both)

## Guests

- No account, no cookie: a guest's run comes with a run token (32 random bytes). The browser keeps it in local storage (`games:runs`) and sends it as `X-Run-Token`; the database stores only its HMAC. With it a refresh continues the same run.
- A random display name per run, e.g. "Gast · 7QK2". No IP address or other data is stored.
- Guests appear only on the guest boards of the daily puzzles, never on account boards or streak boards, and have no statistics.
- Guest runs are deleted after 7 days (`boards.GUEST_DAYS`).
- Limits (memory only, at most an hour): 120 new runs per IP and hour, 4 guest runs per IP and daily puzzle and hour.

## Leaderboards

`app/api/boards.py` is a registry: every board is one `Board` entry with a filter and an order over the runs (or over the streaks). The website renders all boards from their metadata (`GET /api/games/<game>/boards`), grouped into tabs.

| Game | Board | Who | Ranked by |
|---|---|---|---|
| Wordle | Am schnellsten (tabs "Englisch" and "Deutsch") | accounts | time, tries (solved today) |
| Wordle | Wenigste Versuche (both languages) | accounts | tries, time |
| Wordle | Gäste · Englisch, Gäste · Deutsch | guests | time, tries |
| Wordle | Bestzeiten · Englisch, Bestzeiten · Deutsch (tab "Allzeit") | accounts | best time per player, tries |
| Sudoku | Am schnellsten | accounts | time, mistakes (today's puzzle) |
| Sudoku | Ohne Hilfe | accounts | checks, mistakes, time |
| Sudoku | Gäste | guests | time, mistakes |
| Sudoku | Leicht, Mittel, Schwer, Experte | accounts | best time per player in free Sudokus, mistakes |
| Zip | Am schnellsten | accounts | time, hints |
| Zip | Ohne Hilfe | accounts | hints, time |
| Zip | Gäste | guests | time, hints |
| Pixelsweeper | Am schnellsten | accounts | time, clicks (today's board) |
| Pixelsweeper | Wenigste Klicks | accounts | clicks, time (the board is the same for everyone, so clicks compare) |
| Pixelsweeper | Gäste | guests | time, clicks |
| Pixelsweeper | Leicht, Mittel, Schwer | accounts | best time per player in free games, clicks |
| Pixelsweeper | Minenjäger (Allzeit) | accounts | mines flagged right over all finished games, wins (`kind="mines"`) |
| Snake | Highscore | accounts | best score per player, time |
| Snake | Am längsten | accounts | longest round per player, score |
| each daily game | Bestzeiten (Allzeit) | accounts | every player's fastest solved daily puzzle of all days, with its day (Sudoku: and its level) |
| each daily game | Am häufigsten (Allzeit) | accounts | days solved (`streaks.total`), best streak |
| each daily game | Serien | accounts | current streak, best streak |

- Only validated runs count; times are server times (start to the move that solved it).
- Ties: the board's own order, then whoever finished first, then the run id. A ranking never changes between two loads.
- Daily boards are per day (`?day=`; guests at most 7 days back), so results of different days never mix.
- Every daily game has two boards for today and two for all time (tab "Allzeit"). Its fastest all-time board (`<game>-alltime`) is the game's record on the [Bestenliste page](#bestenliste-page).
- Accounts with "Mit meinem Namen auf Bestenlisten erscheinen" switched off are never shown (also not in the activity panel); their results still count for themselves.
- The response holds the top 50 and the viewer's own row if it is further down (accounts by session, guests by their run id).

**A new board**: add a `Board` to `BOARDS`. **A new metric**: add it to `COLUMNS` and, if needed, a column to `runs` (a new migration in `db.py`).

## Bestenliste Page

`/bestenliste/` (header tab "Bestenliste", `src/routes/bestenliste/+page.svelte`) gathers the all-time records, accounts only:

- **Rekordhalter**: a tile per game in its tone with the record (first row of `wordle-alltime`, `sudoku-alltime`, `puzzles-alltime`, `pixelsweeper-alltime`, `snake-score`; a last tile on its own takes the whole row), who holds it, on which day, what else counts (tries, level, hints, length of the round), the runners-up 2 and 3 and, further down, the viewer's own place. A tile leads to the game's band.
- **A band per game** with its "Allzeit" tab of the game page (`Leaderboard` with `only="Allzeit"`, no tab bar): fastest solve per player and most days solved, for Snake high score and longest round.

A new game with records: add it to `RECORDS` in the page and give it an "Allzeit" group in `boards.BOARDS`.

## Wordle Live Activity

"Spielen gerade" next to the Wordle board, like Discord's activity:

- the page asks `GET /api/games/wordle/activity?run=<id>&lang=de` (`lang` only for German) every 5 seconds while the tab is visible; asking with one's own run counts as a sign of life
- **active**: an unfinished run of today seen in the last 60 seconds; closed pages drop out after a minute
- **finished**: today's finished runs, with solved or not
- per player only the name, the status and the colour pattern of the rows already played (`"gybbb"`): never letters, nothing about future rows, never the answer
- only accounts with leaderboards on, never the viewer; guests only as a number
- the server caches the list for 2 seconds

Polling instead of WebSockets: the site has no real-time infrastructure, and a few small requests per player are cheap.

## API

All under `/api/games/`, JSON, errors as in [accounts.md](accounts.md#endpoints). Guest requests on a run need `X-Run-Token`.

| Method and path | Body | Result |
|---|---|---|
| `POST /{game}/start` | `mode`, `difficulty?`, `resume?: {id, token}`, `new?`, `peek?`, `guess?`, `reveal?` (a free Pixelsweeper's first click) | the run (new or the one going) with the puzzle, without the solution; a guest's new run includes its `token`. With `peek` nothing is created: the run going, or `{"run": null, …}` with today's date and, for the daily Sudoku, its level, for Wordle the empty board. It never contains the puzzle. Daily pages ask that first, so opening a page starts no clock: Sudoku and Zip show the start button (`StartGate.svelte`), Wordle starts with `guess`, its first word |
| `GET /runs/{id}` | | the run |
| `POST /runs/{id}/state` | `state` (Sudoku `entries` + `notes`, Zip `path`; at most 4 KB) | progress saved |
| `POST /runs/{id}/give-up` | `moves?` (Sudoku) | not solved, solution shown (Sudoku, Zip, Wordle) |
| `GET /sudoku/replays` | `?mode=daily&day=` or `?mode=free&level=` | finished Sudokus with a replay (see [Sudoku replays](#sudoku-replays)) |
| `GET /sudoku/replays/{run}` | | one replay: puzzle, solution, log |
| `POST /runs/{id}/guess` | `word` | Wordle |
| `POST /runs/{id}/check` | `entries`, `moves?` | Sudoku: `wrong` cells and `heartsTaken`; the last heart ends the run as lost (`moves` is the replay log then) |
| `POST /runs/{id}/solve` | `entries`, `moves?` | Sudoku: solved, or 422 (counted as an attempt); `moves` is the replay log |
| `POST /runs/{id}/path` | `path` | Zip: solved, or 422 with the reason |
| `POST /runs/{id}/hint` | `path` | Zip: `keep` (correct part) and `next` cells |
| `POST /runs/{id}/sweep` | `moves` (`["r12", "f40", "c33"]`, at most 300) | Pixelsweeper: the board after them, the end on a mine or the last safe cell |
| `POST /runs/{id}/end` | `inputs`, `ticks` | Snake: replayed `result` |
| `GET /wordle/activity` | `?run=`, `?lang=de` | see above |
| `GET /{game}/stats` | | own statistics (accounts only) |
| `GET /today` | | today's day; for accounts their status and streak per daily game |
| `GET /{game}/boards` | | board metadata |
| `GET /boards/{board}` | `?day=`, `?run=` | ranking |

## Data

Tables in the accounts database (migration 2 in `app/api/db.py`, queries in `app/api/gamedb.py`):

| Table | Content |
|---|---|
| `puzzles` | `key`, `game`, `difficulty`, `data` (JSON with the solution), `taken` (0 = free Sudoku still in the pool) |
| `runs` | one row per game played: `game`, `mode`, `puzzle_key`, `day`, `user_id` or `guest_name`, `token_hash`, `status` (`playing`, `won`, `lost`, `abandoned`, `done`), start/end/last-seen times in ms, `state` (JSON), `score`, `duration_ms`, `attempts`, `mistakes`, `hints` (Pixelsweeper: clicks in `attempts`, mines flagged right in `score`, mines that went off in `mistakes`; a free board in `state`) |
| `streaks` | per account and game: `current`, `best`, `total`, `last_day` |

Runs and streaks belong to the account (`ON DELETE CASCADE`), are part of the data export (`/api/export`, `spiele`) and are deleted with it. The Datenschutzerklärung describes them.

## Frontend

| File | Content |
|---|---|
| `src/lib/games.ts` | the list of games (menus, footer, hub); `planned: true` serves a "kommt bald" page from `routes/games/[game]` |
| `src/routes/games/<id>/+page.svelte` | one page per game: `GameShell` (the game) → band "Bestenlisten" → band "Deine Statistik" |
| `src/lib/games/run.svelte.ts` | `GameRun` (start/continue, moves, retries while offline, guest tokens), `Saver` (progress), `Ticker` (timer) |
| `src/lib/games/GameNav.svelte` | the row of the daily games (`DAILY_GAMES`: Wordle, Sudoku, Logikrätsel, Pixelsweeper) and "Alle Spiele →" (/games/), right below the site header; scrolls sideways with faded edges where the games don't fit; not sticky, keeps its place between games (`view-transition-name: game-nav`) |
| `src/lib/games/GameShell.svelte` | one-screen playing area below `GameNav`: compact header with figures, `side` and `aside` panels (below the game under 1100px); sets `--room`, the height left for the board. Behind it the day/night `Sky` of the page headers (sun and moon centred above the game), so the games follow the theme; the game parts use the theme colours (`--ink`, `--white`, `--paper`); the Snake field is light paper by day and the night screen in the dark theme (`--snake-field`, redrawn when the theme changes) |
| `src/lib/games/DailyHub.svelte` | the choice of Sudoku and Pixelsweeper: today's puzzle behind the start gate (the started board as a snippet) and free games per level |
| `src/lib/games/Leaderboard.svelte` | every board of a game from the API, tabs, day navigation |
| `src/lib/games/PlayerStats.svelte` | streak tiles, history of the last days, `extra` snippet per game |
| `src/lib/games/ResultCard.svelte`, `Stat.svelte`, `format.ts`, `types.ts` | end of a game, header figures, times and days, API types |
| `src/lib/games/{wordle,sudoku,zip,minesweeper,snake}/` | board components and the game's browser logic (`logic.ts` / `engine.ts` with `*.test.ts`) |

Leaderboards and statistics fade with the scroll like the rest of the site, without staggering, so the boxes of one row move together. A board shows the top 10 first; opened to all rows it stays still (`use:reveal={open}`), so a long list never fades while it is being read. Boards size themselves to the screen: on desktop the game fits one screen without scrolling (checked at 1440 × 900 and 1280 × 720), on phones the side panels move below the game. Marks never rely on colour alone (Wordle corner marks and labels, underlined Sudoku conflicts, ✓/✗ in lists), everything is playable with the keyboard, and `prefers-reduced-motion` switches animations off.

**A new game**: add it to `GAMES` with `planned: true` (the placeholder page appears), write `app/api/<game>.py` with `ID`, `MODES`, `daily_key`, `initial_state`, `view` (and `clean_state` for saved progress), register it in `games.GAMES` (and `DAILY_GAMES` for a daily puzzle), add its boards to `boards.BOARDS`, build `src/routes/games/<id>/+page.svelte` and set `planned: false`.

## Tests

```bash
cd app
npm run api:test     # Python: rules (test_rules.py), whole API (test_games.py), accounts (test_api.py)
npm run test:games   # browser logic with node --test: Wordle, Sudoku, Zip, Pixelsweeper, Snake engine (same vectors as Python)
npm run check        # types
```

The API tests move the clock (`daily.offset_ms`) to test day boundaries (including the change to winter time), streaks over several days and expiry.

## Pixel-Quiz

A quiz show for a group of friends at `/games/pixel-quiz/`, after the user's Jeopardy-X-Quizduell project. One person hosts and moderates, 2–6 others play; they talk in Discord, the site shows the board, the buzzer and (optionally) their camera pictures.

```
browser (host / players) ──HTTP /api/quiz/…──▶ api (quizroutes.py)  lobbies in memory, uploads in /data/quiz-media
          │              ──WS  /api/quiz/ws/…─▶   game state, buzzer, WebRTC handshake
          └──── WebRTC, video only, browser ↔ browser (STUN stun.cloudflare.com, no relay) ────┘
```

### Flow

- **Lobbies** (`/games/pixel-quiz/`): the open ones with host, board, players and a lock for passwords. Hosting needs an account (`/games/pixel-quiz/host/`); joining works as a guest with a name (2–16 characters). One lobby per account; at most 20 at a time. The host chooses the two countdown lengths with the lobby (presets only: answer time 5/10/20/30/60/120 s, default 30; time after a buzz 5/10/15/20/30 s, default 10). They stay for the whole lobby (also for another board and *Nochmal spielen*); other lengths need a new lobby. A request without them (an older page) gets the defaults.
- **Game** (`/games/pixel-quiz/play/?lobby=…`): the host starts. Players pick clockwise (joining order); the host clicks the question the current player names. It opens blurred for the players (its text isn't sent yet) and the host reveals it. `mix` questions show their hint pictures one by one on the host's click.
- **Answer mode** (the host chooses before the reveal; kept for the next questions, shown to everyone):
  - `picker` (default): on the reveal the player who picked answers first. Only the host can press *Buzzer für alle freigeben* (players can't, checked on the server); the picker may then buzz like everyone else. The buzzer also opens for all when they answer wrong or when their connection drops (no penalty). If the picker is offline at the reveal, the buzzer is free at once.
  - `open`: the buzzer is free for everyone right on the reveal, no extra click.
  - The first buzz that reaches the server answers (messages are handled one after the other, so two buzzes at once can't both count). The host judges: right +value, wrong −half the value, that player is locked out and the others may buzz. If everybody was wrong the question stays open (no more buzzing) until the host closes it (solution first, then for good); closing gives nobody points. A judge click names the player it means (`player`), so a late second click on *Falsch* can't judge whoever buzzed next.
- **Moderation** (host only, checked on the server): A revealed question is closed in two steps. *Frage schließen* (action `solve`, two clicks in the console) turns the buzzer off for everyone, ends an answer that is running (no points either way, its countdown goes) and shows the answer and all hints to everyone; a second click does nothing. *Endgültig schließen* (`close`) then ends the question. Before the reveal *Schließen, keine Punkte* ends it at once. The host's buttons sit in a console beside the question (below it under 1100 px): who answers, the buzzer, the countdown, the next step first and the rest below; closing a question and ending the game need a second click, and the buttons wait for the server's answer (at most 1.5 s). *Start-Jingle abspielen* is only a sound for everyone (nothing in the game changes). It lasts 2.1 s (`JINGLE_MS` in `src/lib/games/quiz/jingle.ts`); the server refuses a new one for 2 s (`JINGLE_GAP`), so it never plays over itself and a click right after the end always plays. The button shows *Jingle läuft* from the event until the last note's `ended` event (or after 2.1 s if the sound is off here, at the latest 3.1 s if the browser holds sound back); every playback has the server's id, so the late end of an older one can't end a newer one. The browser may hold sound back until the page was tapped once, the page then says so.
- **Countdown**: every right to answer brings its own, a purely visual one. The picker's (answer time) starts when the host reveals the question in `picker` mode; anyone else's (time after a buzz) starts with their buzz, so an open buzzer nobody presses has none. It belongs to the player answering: when their right ends (judged, passed on, dropped, left, the question closed, the game ended) it goes with it. Running out only shows *Zeit um* (00:00) and plays a sound: nobody loses the right to answer, the buzzer stays as it is, no points change; the host decides. The host can start or resume (a paused one goes on from where it stopped), pause, reset (the full time of its kind: it keeps running if it ran, stays paused if paused, is *Bereit* after running out or a cancel) and cancel it (it no longer counts; the question and the answer stay open). Every countdown has an id, and each click names it, so a click meant for an earlier one changes nothing. The server keeps its end time (or the time left while paused) and one timer task per lobby that only marks it run out; every state carries the status and the milliseconds left, so each screen counts down itself and a reload shows the same.
- **Rounds**: when a board is empty the host starts round 2 (values ×2) or the results; the round end shows an interim ranking.
- **Results**: when the game ends the server fixes the places once (`results` in the state): by points, equal points share a place (1, 1, 3: no place is made up), within a place by name, with the points per round. Who left the game isn't in it; who is only offline keeps their place. A reload within the 10 minutes after the end shows them again, and they stay on screen when the lobby closes. *Nochmal spielen* starts the same board with the same players at 0 (back in the lobby, others may join).
- **Lobby end**: 2 minutes after the host left, after 30 minutes without action, 10 minutes after the end, or on a restart of the api. Uploaded boards and images are deleted with the lobby.
- **Seats**: creating or joining returns a seat token (local storage `quiz:seats`), sent as the first WebSocket message; with it a refresh keeps the place. Only its HMAC is kept.

### Board format

The format of the original project, plus optional rounds; imported as `.json`, or as `.zip` with the images:

```json
{
  "board_name": "Mein Quiz",
  "rounds": [
    { "categories": [
      { "name": "Weltall", "questions": [
        { "type": "text",  "value": 100, "text": "Welcher Planet hat Ringe?", "answer": "Saturn" },
        { "type": "image", "value": 200, "text": "Welcher Planet ist das?", "image_main": "mars.png", "answer": "Mars" },
        { "type": "mix",   "value": 300, "text": "Welches Tier?", "image_main": "kombi.png", "hints": ["a.png", "b.png"], "answer": "Greif" }
      ] }
    ] },
    { "categories": [ "… round 2 …" ] }
  ]
}
```

- 1–2 rounds (without `rounds`, `categories` is round 1), 2–6 categories, 3–5 questions each; text up to 300 characters, answer 200, names 40.
- `value` is the round-1 value (100 · position if missing); round 2 doubles it.
- Images are matched by file name (paths are ignored); PNG, JPEG, WebP or GIF by their first bytes, at most 2 MB each, 15 MB per board, 20 MB per upload; ZIP sizes are checked before unpacking. They get random names and are only served while the lobby exists; players learn an image URL when its question is revealed.
- Presets: `app/api/quiz-presets/*.json` (2 rounds of 6 × 4, German); a new file there is a new preset.

### Protocol

WebSocket `/api/quiz/ws/<lobby>` (receive loop, limits and room codes from `app/api/rooms.py`, shared with chess); the first message is `{"token": "…"}`, then JSON messages:

| From | Message | Meaning |
|---|---|---|
| host | `{"type":"action","action":"start"\|"pick"\|"mode"\|"reveal"\|"hint"\|"release"\|"judge"\|"solve"\|"countdown"\|"close"\|"next-round"\|"end"\|"again"\|"jingle"\|"kick", …}` | `pick` with `cat`, `q`; `mode` with `mode` (`picker`/`open`); `judge` with `correct` and `player` (optional: who is meant); `countdown` with `op` (`start`/`pause`/`reset`/`cancel`) and `timer` (its id); `kick` with `player` |
| player | `{"type":"buzz"}`, `{"type":"leave"}` | every `action` is refused |
| everyone | `{"type":"camera","on":true}`, `{"type":"watch","on":true}`, `{"type":"signal","to":"<seat>","data":{…}}`, `{"type":"ping"}` | camera flag; agreeing to see the others' cameras; WebRTC handshake relayed to one seat, only if both agreed (camera on or `watch`) |
| server | `state` (each seat its own view: answers only for the host), `event` (for sounds: open, mode, reveal, release (`reason` gone when the picker dropped), buzz, judge, solve, countdown (with `op`), timeout (a countdown ran out), close, round, end, again, jingle (with a counting `id`), leave, gone; a click that changed nothing sends none), `signal`, `error`, `closed`, `kicked` | |

The WebSocket refuses other origins, ignores more than 30 messages per second and messages over 32 KB. nginx upgrades `/api/quiz/ws/`, `/api/chess/ws/` and `/api/pasch/ws/` (1 h timeouts) and allows 20 MB only for `/api/quiz/lobbies/<id>/board`; the camera is allowed site-wide (`Permissions-Policy: camera=(self)` in `nginx-headers.conf`): the header counts per document, pages change without a new one, so a limit to the quiz pages would lock out everyone arriving by a click. It only starts on a click and the browser still asks; the microphone stays off.

### Cameras

`src/lib/games/quiz/rtc.svelte.ts`: video only, 320 × 240 at 15 fps, every seat sends to every other (mesh, at most 7). Perfect negotiation per pair (the larger seat id is polite), so cameras can be switched on and off at any time. STUN from Cloudflare, no TURN: no ports on the router and the home IP stays hidden, but in rare networks (some mobile or company networks) a picture stays black; the game works anyway. A seat that drops gets a fresh connection when it is back.

A connection shows both IP addresses to each other and to the STUN service, so it needs consent on both sides: a seat takes part once its camera is on or it clicked "Kameras der anderen anzeigen" (`watching` in the state). Browsers ignore offers without it, and the server doesn't relay `signal` unless both seats agreed. Both flags are gone with the connection; the page sends them again after a reconnect.

### Files

| File | Content |
|---|---|
| `app/api/quizboard.py` | format, import (JSON/ZIP), images, presets |
| `app/api/quizgame.py` | game state and rules, views per seat |
| `app/api/quizroutes.py` | lobbies (HTTP), WebSocket, limits, janitor |
| `app/api/test_quiz.py` | import, rules, lobbies and a full game over WebSockets |
| `src/routes/games/pixel-quiz/` | lobby list, `host/`, `play/` |
| `src/lib/games/quiz/` | `connection.svelte.ts` (WebSocket, on `GameSocket`), `rtc.svelte.ts` (cameras), `sounds.ts` (Web Audio through `Beeper`, also the jingle), `seats.ts` (on `SeatStore`), `board.ts` (check and template), `flow.ts` (status texts, countdown buttons, podium; tested in `flow.test.ts`), `Board`, `QuestionView`, `ModeratorPanel` (the host's console), `ConfirmButton` (two clicks), `Countdown`, `Results` (on the shared `Podium`, which handles ties), `Contestants` |


## Schach

Online chess at `/games/chess/` in three modes: **ranked** (accounts, Elo), **private lobbies** with friends (guests welcome, never rated) and **tournaments** (accounts, 2–4 players, knockout). Next to them the **puzzles** at `/games/chess/puzzles/`: puzzle of the day, rated puzzles, Puzzle Rush and classics (see [Schach-Puzzles](#schach-puzzles)).

```
browser ──HTTP /api/chess/…──────────▶ api (chessroutes.py)  lobbies, queue in memory; games, ratings, tournaments in SQLite
   │     ──WS /api/chess/ws/game/<id>──▶   moves, clocks, draw offers, rematch    python-chess checks every move
   │     ──WS /api/chess/ws/queue──────▶   ranked matchmaking
   └──── ──WS /api/chess/ws/tournament/<id>▶ live bracket (actions over HTTP)
```

The server is the referee, as everywhere: the browser sends a move in UCI with the ply it was made on and never a position, a time or a result. The browser has no chess rules of its own: it gets the position (FEN), the moves (SAN and UCI) and the legal moves of the side to move, and only replays moves to browse a game (`board.ts`).

### Rules

[python-chess](https://python-chess.readthedocs.io) (GPL-3.0-or-later, runs only in the api container) checks moves and ends games: checkmate, stalemate, insufficient material, and threefold repetition and the fifty-move rule end the game at once (nobody has to claim them). On top of that, `chessgame.py`:

| Situation | Rule |
|---|---|
| Clocks | Fischer increment. They start once both sides have moved; then the clock of the side to move runs on the server. |
| First move | Each side has 60 s for its first move (tournaments: 120 s). Otherwise a casual or ranked game is **aborted** (no result, no rating change), a tournament game is **lost** ("Nicht angetreten"). Untimed casual games have no limit. |
| Abort | Casual and ranked games, until both have moved; tournament games never. |
| Time out | Loss, or a draw if the opponent can't mate with what is left (FIDE 6.9). |
| Disconnect | After both have moved: disconnected for more than **60 s** while the opponent is connected → loss ("Partie verlassen"). If both are gone the clock decides; an untimed casual game with both gone for 24 h is aborted. |
| Draw offer | Stands until answered or the opponent moves (which declines it). Turned down: a new offer only after one's own next move. Offers from both sides are an agreement. |
| Duplicate or stale moves | Every move names the ply it was made on; a repeated or outdated one is refused ("Die Stellung hat sich inzwischen geändert"), as is a move for the other side. |

All game state is touched only on the event loop (like the Pixel-Quiz), so two messages never change a game at the same time. A ticker (every 250 ms) applies the time rules and runs the matchmaking.

### Rating

Elo (`elo.py`), start 1200, never below 100. Each player's change uses their own K-factor (FIDE): 40 for the first 30 rated games, then 20, 10 from 2400. Changes are rounded half away from zero, so equal players move by the same amount.

- Only finished **ranked** games are rated, and tournament games of a tournament created as "zählt für die Elo-Wertung". Casual games never; aborted games have no result at all.
- `chessdb.finish()` ends a game with `UPDATE … WHERE status = 'active'` and applies both rating changes **in the same transaction**: a result is stored once, a second or simultaneous finish changes nothing (tested with eight threads).
- If an account was deleted during a rated game, the game is still stored but unrated.

### Matchmaking

`chessqueue.py`, one queue over `/ws/queue` (accounts only), time control 10+5 for everyone (a single pool, the site is small).

- Search range ±100 Elo, 50 wider every 10 s of waiting, at most ±1000. Two players are paired when their difference fits **both** ranges; the one who waited longest goes first and gets the closest rating.
- A pair has **15 s to accept**. Whoever declines or lets it run out leaves the queue; the other one goes back to waiting with their original place.
- One entry per account (a second window replaces the first). Closing the page leaves the queue at once; during an offer it counts as declining.
- No search while the account has a running ranked or tournament game, or is entered in an open tournament (checked again when the game is created). Joining a tournament takes the account out of the queue.

### Private lobbies

An account opens a lobby (one per account), chooses the time control (1+0 … 30+0 or no clock) and its colour (white, black, random), and shares the link `/games/chess/play/?game=<code>` or the six-character code. The friend joins with their account or as a guest with a name and says "Bereit"; changing the settings resets that. The host starts. Afterwards both can agree on a **rematch** with swapped colours. Lobbies close after 30 minutes without action or 2 minutes after the host left; a guest gone for 2 minutes frees the seat.

### Tournaments

`chesstournament.py` on the knockout bracket of `knockout.py` (shared with Pixel-Pasch), accounts only, one open tournament per account. The host chooses the name, the time control (3+2 to 15+10, always with clock), the seeding (by rating, ties by lot, or drawn) and whether it is rated.

| Entrants | Bracket |
|---|---|
| 4 | semifinals 1 v 4 and 2 v 3, then final and the match for 3rd place |
| 3 | seed 1 has a **bye** into the final (no game, no invented result), semifinal 2 v 3; its loser is 3rd |
| 2 | final |

- Colours of a match's first game are drawn. A **draw** is followed by one **Armageddon** game with swapped colours: White has the full time, Black 4/5 of it, and a draw sends Black through. So every match ends with a played, decisive result.
- The bracket is stored as JSON in `chess_tournaments.bracket` after every result; finished places go to `chess_entrants.place`. A game that ended right before a restart is recorded when the api starts.
- The tournament page shows the entrants (online when their page is open), the bracket with running games (entrants can watch them, read only) and the podium. A new game of one's own while the tournament page is open leads straight to the board.
- Tournament results don't change the Elo rating unless the tournament is rated; places and medals show on the profile.

### Restarts and persistence

Running games are stored with every move and restored when the api starts: clocks continue from the last move (the downtime is not charged), the first-move window starts again, and everybody counts as disconnected from that moment (the 60 s reconnect window starts anew). Lobbies and the queue are in memory only; a restart closes them.

### Protocol

`/api/chess/ws/game/<id>`: the first message is `{"token": "…"}` (seat token of a private game) or `{}` (accounts are recognised by their session). Tournament entrants that don't play in the game watch it.

| From | Message | Meaning |
|---|---|---|
| host (lobby) | `settings` (`time`, `color`), `start`, `kick`, `close` | |
| guest (lobby) | `ready` (`ready`), `leave` | |
| player | `move` (`uci`, `ply`), `resign`, `abort`, `draw-offer`, `draw-answer` (`accept`), `rematch` | |
| server | `lobby`, `state` (each seat its own view; legal moves only for the side to move), `rematch` (`game`), `error`, `closed` (`finished: true` when the game is over and no longer live), `kicked` | |

`/ws/queue` (session only): client `accept`, `decline`; server `queue` (rating, waited, range, players), `offer` (opponent, 15 s), `accepted`, `requeued` (reason), `matched` (game), `closed` (reason, `game` of a running one). `/ws/tournament/<id>`: server `tournament` (the whole view) on every change.

HTTP under `/api/chess/`: `GET me` (overview, own profile, running games), `GET players/{name}`, `GET leaderboard`, `POST lobbies`, `GET lobbies/{id}`, `POST lobbies/{id}/join`, `GET games/{id}` (a finished game for its players, header `X-Chess-Token` for guests), `POST tournaments`, `GET tournaments/{id}`, `POST tournaments/{id}/join|leave|kick|cancel|start`. Limits (memory only): 20 new lobbies/tournaments per IP and hour, 40 joins per 15 minutes; the WebSocket limits of `rooms.py` (30 messages per second, 32 KB).

### Profiles and leaderboard

The ranking lists accounts with at least one rated game that appear on leaderboards; ties: more games first. A profile shows rating, best rating, rated games, wins/draws/losses, win rate, tournament medals and the latest games with their rating changes (a small curve of the rating after each). Others only see public profiles, and there only ranked and tournament games; opponents who don't appear on leaderboards are shown without name. Own finished games can be replayed (`/games/chess/play/?game=…`, the board steps through the moves).

### Data

Migration 3 in `db.py`, queries in `chessdb.py`:

| Table | Content |
|---|---|
| `chess_games` | one row per started game: mode, rated, status (`active`, `finished`, `aborted`), white/black account or guest name, seat token hashes, starting times, increment, moves (UCI), clocks, result and reason, ratings before and changes, tournament and slot, Armageddon flag, times |
| `chess_ratings` | per account: rating, peak, games, wins, losses, draws |
| `chess_tournaments` | name, host, status (`lobby`, `running`, `finished`), time control, rated, seeding, bracket (JSON) |
| `chess_entrants` | tournament, account, rating when joining, seed, place |

Games and tournaments outlive a deleted account (`ON DELETE SET NULL`): the opponent keeps the game, the deleted side shows as "Gelöschtes Konto"; the rating is deleted with the account. Games with a guest are deleted 7 days after their end, aborted games after a day, tournaments that never started after a day. Everything is part of the data export (`schach`).

### Files

| File | Content |
|---|---|
| `app/api/rooms.py` | shared with the Pixel-Quiz and Pixel-Pasch: room codes, guest names, finding a seat, WebSocket origin check, receive loop with limits |
| `app/api/chessrules.py` | python-chess wrapper: moves, outcomes, time-out rule, views |
| `app/api/chessgame.py` | one game: seats, clocks, draw offers, aborts and forfeits |
| `app/api/chessqueue.py`, `chesstournament.py`, `elo.py` | matchmaking, colours and Armageddon of a tournament match (the bracket is `knockout.py`), rating |
| `app/api/chessdb.py`, `chessroutes.py` | storage; HTTP, WebSockets, ticker, restore |
| `app/api/test_chess.py` | rules, Elo, clocks, queue, brackets, storing once, and the API over WebSockets |
| `src/lib/games/chess/` | `board.ts` (FEN, replay, German notation, texts), `pieces.ts` + `Piece` (vector pieces in the soft, chunky Staunton shapes of modern chess sites: round parts with a thick outline, light from the left), `Board` (click, drag, keyboard, promotion; notes as on the big chess sites: right click marks a square, right drag draws an arrow, bent for a knight's jump, Shift/Ctrl/Alt for other colours, a left click wipes them; the arrow shape is `arrowShape` in `board.ts`), `PlayerBar`, `MoveList`, `ChessProfile`, `BracketView` (on the shared `Bracket`), `connection.svelte.ts`, `queue.svelte.ts`, `sounds.ts` |
| `src/lib/games/socket.svelte.ts`, `seats.ts`, `beep.ts`, `Bracket.svelte`, `Podium.svelte`, `MediaToggle.svelte` | shared with the Pixel-Quiz and Pixel-Pasch: reconnecting WebSocket, seat tokens, Web Audio, knockout bracket, podium, the sound and camera switches (pixel speaker and camera) |
| `src/routes/games/chess/` | hub (`+page`), `play/`, `tournament/`, `player/`, `puzzles/` |

The notation is German (K, D, T, L, S). Squares are whole pixels, so the lines between them stay sharp. Every page with a board (games, puzzles) has a **Vollbild** switch in its head (`GameShell` with `fullscreen`): the stage alone on the whole screen, the board as big as the height allows, clocks and figures still in view; Esc leaves it. Where the browser has no fullscreen for elements (iPhone), the stage covers the page instead.

### Limits

- No cheat detection: nothing compares moves with an engine. The safeguards are the server-side rules above (legal moves only, server clocks and results, one move per ply, no rating through the API).
- No lag compensation: the server's clock counts from its own receive time.
- One ranked time control (10+5) and one rating for all time controls.
- No spectators outside tournaments, no chat (voice happens in Discord, as for the quiz).


### Schach-Puzzles

Puzzles at `/games/chess/puzzles/`, a hub with four modes, modelled on the usual chess sites:

| Mode | Path | Who | What |
|---|---|---|---|
| Puzzle des Tages | `daily/` | everyone | one puzzle for all per day, easy on Mondays (rating 900–1200) up to Sundays (2100–2400); a wrong move is a mistake and can be tried again; hint, give up; streaks and boards like the other daily games |
| Gewertete Puzzles | `rated/` | accounts | one puzzle after another near the own **puzzle rating** (start 1000, Elo against the puzzle's rating, `elo.py`); the first wrong move fails it; the rating is a place on the **path** of six Minecraft tiers |
| Puzzle Rush | `rush/` | accounts | as many puzzles as possible, each a little harder (about 500 + 45 per puzzle); 3 minutes, 5 minutes or survival; three misses end the run |
| Klassiker | `classics/` | everyone | 19 classic mates and famous games, unrated, progress in the browser |

- **Pool**: `app/api/chess-puzzle-pool.tsv`, about 16,000 puzzles from the [Lichess puzzle database](https://database.lichess.org/#puzzles) (CC0), built by `app/scripts/build-chess-pool.py` from `lichess_db_puzzle.csv.zst` (not in the repo): only well-tested puzzles (rating deviation ≤ 80, popularity ≥ 90, ≥ 500 plays), 2–8 plies, at most 400 per 50 rating points, every line checked with python-chess. In the Lichess format the FEN is the position *before* the opponent's move: the first move of the line is played for the opponent (animated), then the solver answers.
- **Checking**: as in the games the browser has no chess rules. `chesspuzzles.judge` answers `right` (with the opponent's reply), `wrong` or `solved`; any mate counts as solved, also another than the stored one.
- **Path** (`src/lib/games/chess/path.ts`, only drawn from the rating): Holz (below 800), Stein (800), Eisen (1200), Gold (1600), Diamant (2000), Netherit (2400, no ceiling); four levels of 100 points each.
- **Daily and Rush** are games of the run framework (`chessdaily.py`, `chessrush.py`, ids `chess-daily` and `chess-rush`): `POST /api/games/runs/{id}/chess` (`{uci}` or `{hint: true}`) and `POST /api/games/runs/{id}/rush` (`{uci}` or `{end: true}`). Rush keeps its clock on the server: a move later than the limit plus 1.5 s ends the run with what was solved; runs left alone are settled by the housekeeping. Boards: `chess-daily-*` (fastest, without mistakes, all time, guests, streak) and `chess-rush-3`, `-5`, `-survival` (best run per player).
- **Rated**: `GET /api/chess/puzzles/rated` (profile, last 30 attempts), `POST …/rated/next` (the open attempt again, or a new one), `POST …/rated/move` (`{uci}`; on `wrong` or `solved` the attempt is settled and the answer has the rating change and the solution), `GET …/rated/leaderboard` (players with the leaderboard setting on and at least 10 attempts). Tables `chess_puzzle_ratings` and `chess_puzzle_attempts` (one open attempt per account); both are in the account export (`schachPuzzles`) and go with the account.
- **Replaying missed Rush puzzles**: after a run its end screen lists the missed puzzles; each can be played again, unrated, without a clock, as often as wanted, with "show solution". `GET /api/chess/puzzles/replay/{id}`, `POST …/replay/{id}/moves` (`{moves}`, like the classics) and `GET …/replay/{id}/solution` only answer for puzzles in the account's own finished Rush runs (the last 200): a pool puzzle by id for anyone would give away the solution of a running Rush, a rated attempt or the daily, whose ids are shown.
- **Classics**: `app/api/chess-puzzles.json`, built and checked by `app/scripts/build-chess-puzzles.py`; `GET /api/chess/puzzles`, `GET /api/chess/puzzles/{id}`, `POST /api/chess/puzzles/{id}/moves`, `GET /api/chess/puzzles/{id}/solution`. Nothing stored on the server; progress in `chess:puzzles` in local storage.
- **Limits**: 600 puzzle moves and 300 new rated puzzles per IP in 15 minutes.
- **Files**: `app/api/chesspuzzles.py`, `chessdaily.py`, `chessrush.py`, `test_chesspuzzles.py`; `src/lib/games/chess/puzzle.svelte.ts` (one puzzle on the board, shared by the modes), `PuzzleArena.svelte`, `PuzzlePath.svelte`, `path.ts`; `src/routes/games/chess/puzzles/`.

### Game review

`/games/chess/analysis/?game=<id>` reviews a finished online game with Stockfish, as the big chess sites do: an eval bar beside the board, the engine's best move as a green arrow, every move graded with a sign on its square (best ★, excellent !, good ✓, inaccuracy ?!, mistake ?, blunder ??) and a sentence ("Sf6 ist eine Ungenauigkeit. Besser war Df6."), an eval graph to click through, the accuracy of both players and the grades counted. Arrow keys, Home and End step through the game. Opened from the result box after a game ("Partie analysieren") and from "Letzte Partien" on the own profile.

- **Engine**: Stockfish runs on the server only (GPL-3.0-or-later, like python-chess; nothing of it reaches the browser): in the API image built from the official source in a stage of its own (`STOCKFISH_TAG`, default `sf_19`; `STOCKFISH_ARCH`, default `x86-64-sse41-popcnt`; Alpine 3.24 has no package), elsewhere `STOCKFISH_PATH` or `stockfish` on the PATH. Without it the API answers 503. Per position depth 16 or 0.3 s, whichever comes first, at most about 45 s per game (`CHESS_ANALYSIS_DEPTH`, `_SECONDS`, `_BUDGET`); one review at a time (`chessanalysis.lock`), the others wait.
- **Grading** (Lichess' formulas): centipawns become White's winning chance, `50 + 50 · (2 / (1 + e^(−0.00368208 · cp)) − 1)`; a move loses the drop in its player's chance. The engine's own move is *best*, else under 2 points *excellent*, under 5 *good*, under 10 *inaccuracy*, under 15 *mistake*, from 15 *blunder* (Lichess compares 0.1 / 0.2 / 0.3 on its −1 … +1 scale, `winningChances` in `Advice.scala`). A move's accuracy is `103.1668 · e^(−0.04354 · loss) − 3.1669` (0–100), a player's the mean over their moves.
- **API**: `GET /api/chess/games/{id}/analysis` → `{game, analysis}`, for whoever may see the game (`GET /api/chess/games/{id}`: the players by account or seat token, tournament entrants); only finished games (409). Made on the first call, then stored in `chess_analyses` (migration 16; one row per game, deleted with it) and read from there; `version` in the data lets a later change of the grading make new ones. 12 new reviews per IP an hour; stored ones don't count.
- **Files**: `app/api/chessanalysis.py` (engine, grades, accuracy), the route in `chessroutes.py`, tests in `test_chess.py` (`AnalysisTest`, `AnalysisApiTest`, with a scripted engine); `src/lib/games/chess/analysis.ts` (texts, signs, colours, eval text, bar and graph; `analysis.test.ts`), `src/routes/games/chess/analysis/`. `Board` takes `guides` (arrows from outside) and `badge` (a sign on a square).

## Pixel-Pasch

Pixel-Pasch, the dice game known as Yahtzee or Kniffel, at `/games/pixel-pasch/` for 1 to 4 players. Both of those names are trademarks (Hasbro, Schmidt Spiele), so the game has its own name, like the Pixel-Quiz, and five of a kind is the **Pixel-Pasch** (called Fünferpasch until 13 Nov 2026, after Dreier- and Viererpasch). It launched as "Kniffel" for a day: migration 5 renamed its tables, nginx redirects `/games/kniffel/…` to `/games/pixel-pasch/…`, and the browser moves `kniffel:*` storage keys to `pasch:*` once. Modes: **lobbies** with friends (guests welcome) and **tournaments** (accounts, 2–4 entrants, 1 v 1 knockout). The lobby works like the chess lobby (and the Pixel-Quiz before it): an account opens it, shares the code or link, the others join and say "Bereit", the host starts.

```
browser ──HTTP /api/pasch/…──────────────▶ api (paschroutes.py)  lobbies in memory; games, tournaments in SQLite
   │     ──WS /api/pasch/ws/game/<id>───────▶   rolls, holds, entries           the server rolls and scores
   └──── ──WS /api/pasch/ws/tournament/<id>─▶   live bracket and table (actions over HTTP)
```

The server is the referee: it rolls the dice (`random.SystemRandom`), knows which boxes the dice may go into and computes every point. The browser sends `roll` (with the held dice), `hold` and `score` (a box name), each with the `version` of the game it saw; it never sends a die, a point or a total.

### Rules

`paschrules.py`:

| Box | Points |
|---|---|
| Einser … Sechser | the dice of that number; **63 or more** in the upper section give **35** extra |
| Dreierpasch, Viererpasch | three / four of a kind: the sum of all dice |
| Full House | three and two of a kind: 25 |
| Kleine Straße, Große Straße | four / five in a row: 30 / 40 |
| Pixel-Pasch | five of a kind: 50 |
| Chance | the sum of all dice |

- Up to three rolls per turn; between them any dice can be held; the first roll throws all five. Then the dice go into one free box, with 0 points if nothing fits (striking a box needs a second click in the browser).
- **Pixel-Pasch bonus**: every further Pixel-Pasch after one scored with 50 gives 50 extra (none if its box was struck with 0).
- **Joker** (official forced-joker rule): a further Pixel-Pasch must go into its upper box if that is free; otherwise into any free lower box, where Full House and both straights count in full; if those are all used too, into a free upper box with 0.
- After 13 turns each the game ends. Equal totals share a place (1, 1, 3).

### Turns, leaving and time

`paschgame.py`, everything on the event loop like chess, so two messages never change a game at the same time.

| Situation | Rule |
|---|---|
| Turn order | Drawn by lot at the start (lobby: all seats; tournament: who starts). Players who are out are skipped. |
| Wrong seat, double click, outdated message | Only the seat to move may roll, hold or score. Rolls and entries name the game's `version`; a repeated or outdated one is refused ("Das Spiel hat sich inzwischen geändert") and changes nothing. Holds carry no version (they only show; the roll names its held dice again). |
| Rolling faster than the dice land | Within a turn the next roll counts only `ROLL_GAP_MS` (350 ms) after the last one, a little less than the browser's roll animation (420 ms); the browser locks its roll button from the click until the dice lie still, so a fair click is never refused. |
| Leaving | A player who leaves (or whom the host takes out) is **out**: the sheet stays as it is, the player ranks behind everyone who stayed. Only the host of a casual game can take players out, and only while still playing. |
| Disconnect | The player to move who is disconnected for more than **90 s** while another player is connected is out ("war zu lange nicht verbunden"). Disconnected players whose turn it isn't lose nothing. If everyone is gone, the game waits; after 24 h it is aborted (no result). |
| Turn time | A turn has **5 minutes** while another player is connected, also for someone who stays connected and does nothing ("hat die Zugzeit überschritten"); the time shows in the last minute. Tournament games have 2 minutes per turn. |
| Turn limit | Tournament games only: **2 minutes** per turn (shown as a countdown, a beep at 30 and 10 s), then the player is out and loses the game. Casual games have no turn limit. |
| One left | If only one player is left of several, the game ends at once and that player wins. A solo game that is left is aborted. |
| Places | Those who stayed by total (equal totals share), then those who are out, by total. |
| Next round | After a casual game the host opens a new lobby with everyone who stayed; their seat tokens keep working and the browsers follow. |

### Tournaments

`paschroutes.py` on the bracket of `knockout.py` (shared with chess): accounts only, one open tournament per account, 2 to 4 entrants. Pixel-Pasch has no rating, so the **whole seeding is drawn by lot** at the start; the bye goes to seed 1.

| Entrants | Bracket |
|---|---|
| 4 | semifinals 1 v 4 and 2 v 3, then final and the match for 3rd place |
| 3 | seed 1 has a **bye** into the final (no game, no points, no invented result), semifinal 2 v 3; its loser is 3rd |
| 2 | final |

- Every match is one whole game, 1 v 1. **Equal totals** start a **Stechen** inside that game: both throw all five dice once (in seat order), the higher sum wins, a tie starts another round. The points of the game stay as they were played. So every match ends with a played, server-validated winner.
- A player who is out (left, timeout, disconnect) loses the match.
- **Standings** (`standings()`): per entrant the matches played, won and lost, **tournament points** (1 per match won; a bye is no match and gives none) and, kept apart, **game points** (the sum of their sheets) and their best game. The **places come from the bracket**, not from points. Order of the table: decided place (or else the best place still possible: 1 while in the final or a semifinal, 3 in the match for 3rd place), then tournament points, then game points, then seed.
- The bracket is stored as JSON in `pasch_tournaments.bracket` after every result, finished places go to `pasch_entrants.place`, so a reload or a restart never loses a result. A finished tournament can't be started, joined or left again.
- Entrants may watch the other games of their tournament (read only); a new game of one's own while the tournament page is open leads straight to the table.

### Restarts and persistence

A running game is stored after every roll, entry and forfeit (`pasch_games.state`: dice, held, rolls, turn, version, sheets, Stechen; names and tokens are columns of `pasch_players`). After a restart the api loads the running games; everybody counts as disconnected from that moment and the running turn starts anew (the downtime isn't charged). A tournament game that ended right before a restart is recorded at the start. The end of a game is stored once: `paschdb.finish()` is an `UPDATE … WHERE status = 'active'` that writes the places in the same transaction; a later save of an old copy changes nothing. Lobbies are in memory only; a restart closes them.

### Protocol

`/api/pasch/ws/game/<id>`: the first message is `{"token": "…"}` (seat token) or `{}` (accounts are recognised by their session).

| From | Message | Meaning |
|---|---|---|
| host (lobby) | `start`, `kick` (`name`), `public` (`public`), `close` | |
| guest (lobby) | `ready` (`ready`), `leave` | |
| player | `roll` (`v`, `held`), `hold` (`held`), `score` (`v`, `box`), `tiebreak` (`v`), `leave` | |
| host (game) | `remove` (`seat`), `rematch` (after the end) | |
| server | `lobby`, `state` (the same view for every seat: dice, sheets with sums, the boxes the dice may go into with their points, countdowns), `rematch` (`game`), `error`, `closed`, `kicked` | |

HTTP under `/api/pasch/`: `GET me` (statistics, latest games, running games, own lobby and tournament), `GET leaderboard` (best complete game per account), `GET lobbies` (public lobbies: host and count only), `POST lobbies` (`public`), `GET lobbies/{id}` (what an invitation shows), `POST lobbies/{id}/join`, `GET games/{id}` (a finished game for its players, header `X-Pasch-Token` for guests), `POST tournaments`, `GET tournaments/{id}`, `POST tournaments/{id}/join|leave|kick|cancel|start`. Limits as for chess: 20 new lobbies/tournaments per IP and hour, 40 joins per 15 minutes, the WebSocket limits of `rooms.py`.

### Data

Migrations 4 and 5 in `db.py`, queries in `paschdb.py`:

| Table | Content |
|---|---|
| `pasch_games` | mode (`casual`, `tournament`), status (`active`, `finished`, `aborted`), how it ended, state (JSON), version, tournament and slot, times |
| `pasch_players` | per seat: account or guest name, seat token hash, total, place, why out, boxes filled, five of a kinds |
| `pasch_tournaments` | name, host, status (`lobby`, `running`, `finished`), bracket (JSON), times |
| `pasch_entrants` | tournament, account, seed, place |

Games and tournaments outlive a deleted account (`ON DELETE SET NULL`, shown as "Gelöschtes Konto"); statistics are computed from the games, so they go with the account. Games with a guest are deleted 7 days after their end, aborted games after a day, tournaments that never started after a day. Everything is part of the data export (`pixelPasch`). Best and average scores only count complete sheets.

### Files

| File | Content |
|---|---|
| `app/api/paschrules.py` | boxes, points, upper bonus, Pixel-Pasch bonus, joker rule |
| `app/api/paschgame.py` | one game: turn order, rolls, entries, forfeits, time rules, Stechen, places, views |
| `app/api/paschdb.py`, `paschroutes.py` | storage, statistics; lobbies, WebSocket, tournaments, standings, ticker, restore |
| `app/api/knockout.py` | the 2–4 player knockout bracket, shared with chess |
| `app/api/test_pasch.py` | rules, turns and refused actions, a whole game for three, forfeits and time rules, the Stechen, storing once, standings, and the API over WebSockets (lobbies, reconnects, restart, 3- and 4-player tournaments, ties) |
| `src/lib/games/pasch/` | `sheet.ts` (box names, pips, what changed between two states, with `sheet.test.ts`), `Die` (pixel die), `DiceTray` (the five dice, roll animation), `Celebration` (the Pixel-Pasch party), `ScoreSheet`, `Standings`, `connection.svelte.ts`, `sounds.ts`, `types.ts`, `legacy.ts` (old storage keys) |
| `src/lib/games/Bracket.svelte`, `Podium.svelte` | shared with chess: the knockout bracket and the podium (game parts come in as snippets) |
| `src/routes/games/pixel-pasch/` | hub (`+page`: lobbies, tournaments, best games, own statistics), `play/`, `tournament/` |

Dice are ivory with dark pips in both themes and sized in whole pixels (60 px, 48 px on phones); held dice lift and turn gold; a roll hops on whole pixels while the faces flicker (nothing rotates). Five of a kind is celebrated the moment it lies on the table (also in a Stechen), for everyone at the table: the dice jump gold one after the other, pixel confetti bursts out, the table flashes and a banner rises on its lower edge; reduced motion keeps only the banner. Below the table a switch ("Würfel nacheinander fallen lassen", `pasch:one-by-one` in local storage) lets the thrown dice stop one after the other from the left, like the slot machine's reels, each with a knock (`DiceTray` `oneByOne`, `rollDuration()`); the party and the next roll wait for the last one. Every Pixel-Pasch rolled by an account pays 1,500 coins at once (see docs/gamecenter.md). Keyboard: `1`–`5` hold, `R` rolls.

### Limits

- Lobbies are in memory: a restart of the api closes open lobbies (running games go on).
- Tournaments need accounts for every entrant; guests can only play in lobbies.
- No spectators outside tournaments, no chat (voice happens in Discord).
- The 2-minute turn limit applies to tournament games only; in a casual game a player who is connected but away blocks until the host takes them out.

## Pixel-Ships

Naval battle for two at `/games/pixel-ships/`, in two modes: **Klassisch** (shots only) and **Pixel-Ships** (internally `tactics`: each player commands one of three commanders with abilities paid by energy). The name avoids "Battleship" (a Hasbro trademark); the advanced mode is inspired by Hasbro's game on Steam, the rules and commanders are our own. The lobby works like Pixel-Pasch's: an account opens it, a friend joins with an account or as a guest, says "Bereit", the host starts. No tournaments.

```
browser ──HTTP /api/ships/…──────────▶ api (shipsroutes.py)  lobbies in memory; games in SQLite
   └──── ──WS /api/ships/ws/game/<id>─▶   shots, abilities          the server keeps both fleets and resolves everything
```

The server is the referee and the only one who knows both fleets. The browser sends its fleet once (with "Bereit" / "Start"), then `fire` (a cell) or `ability` (an id and a target), each with the game's `version`; it never sends a hit, a sinking or energy. Each seat's view contains its own fleet and, of the opponent's sea, only its own shots, the ships it sank and what its scans showed; the opponent's fleet is revealed when the game is over. The browser mirrors the geometry (`rules.ts`) only for placing and aiming previews.

### Rules

`shipsrules.py`, `shipsgame.py`:

| | |
|---|---|
| Sea | 10 × 10, columns A–J, rows 1–10; cells 0–99 row by row |
| Fleet | Träger 5, Schlachtschiff 4, Kreuzer 3, U-Boot 3, Zerstörer 2 (17 segments); ships may touch, never overlap or stick out |
| Turn | actions of one player: a shot at a cell not shot yet, or (Pixel-Ships) one ability instead. An action that hits keeps the turn (both modes, also when it sank a ship or was an ability), a miss or a scan hands it to the opponent; sinking the last ship ends the game at once. Who begins is drawn |
| Sinking | all cells of a ship hit; the attacker then sees the whole ship |
| End | whoever sinks the last ship wins at once, also in the middle of an ability |

### Energy (Pixel-Ships only)

A *turn* lasts from a player's first action to their miss (or scan); a *round* is not used anywhere. Energy is earned per action, with the action itself (changed 2026-10-28: before, a turn earned +1 and +2 once if it hit, paid when it ended).

| Event | Energy |
|---|---:|
| every action: a shot (hit or miss) or an ability in its place, however many cells it covers | +1, at once |
| the turn ends, a hit | nothing extra |
| maximum | 10 |
| start | 0 |

So two hits and a miss earn 3, a hit and a miss 2, a single miss 1. Every action names the game's `version`, so a repeated or outdated one is refused and never earns twice; every log event carries the energy it earned.

Abilities cost 2 (Leicht), 4 (Mittel) and 8 (Ultimativ). An ability's cost is paid before its +1. Only the server changes energy; it is public (both see it).

### Commanders

Chosen secretly in the lobby (the opponent only sees "Bereit"), revealed at the start.

| Commander | Leicht (2) | Mittel (4) | Ultimativ (8) |
|---|---|---|---|
| **Möwe**, Aufklärung: exact sightings | *Fernglas*: a cell and its four neighbours | *Sektorscan*: 3 × 3 | *Luftaufklärung*: 5 × 5 |
| **Donner**, Artillerie: more shots in one turn | *Doppelschuss*: two free cells of choice | *Salve*: a line of 4 to the right or downwards | *Sperrfeuer*: 3 × 3 |
| **Kompass**, Navigation: bearings and numbers | *Peilung*: a row or column from both edges: water up to the first segment, and that segment | *Kreuzpeilung*: row and column of a cell from all four edges | *Lagekarte*: segments per row and per column of the whole sea; empty lines become water; once per game |

- Areas are clipped at the edge of the sea. Scans (Möwe, Kompass) mark cells as *gesichtet* (a segment, not which ship) or *kein Schiff*; they never damage. Cells already shot keep their result. Sightings stay valid for the whole game (ships never move).
- Attacks (Donner) shoot every covered cell that wasn't shot yet with the normal rules (hits, sinking); the whole ability is one action (+1). Doppelschuss needs two different cells that weren't shot; areas need at least one new cell.
- Refused without paying: not enough energy, an ability of another commander, the Lagekarte twice, a scan over cells whose state is all known, an attack with nothing new to shoot, a bad target. Classic mode refuses every ability.
- The defender sees where the opponent's scans looked (a violet corner mark on the own sea) and whether the Lagekarte was used.

**Balance.** Checked with a simulation (a probability-density bot playing each commander with several spending policies, 200 random fleets each, energy and abilities through the real `Game`): Classic takes 44 own turns on average; with the best policy Möwe 25.2, Donner 25.2, Kompass 23.9; using only the light ability Möwe 30.5, Donner 25.8, Kompass 28.1. So every commander helps clearly, none dominates, and shots stay most of a game's actions. The bot reasons perfectly about the Lagekarte; humans will get less out of it. The script is not part of the repo; the numbers are the starting point for tuning. They were measured with the old energy rule (+1 per turn, +2 per turn that hit); the per-action rule wasn't simulated again.

### Turns, leaving and time

| Situation | Rule |
|---|---|
| Wrong seat, double click, retry | Only the seat to move may act. Every action names the game's `version`; a repeated or outdated one is refused ("Das Spiel hat sich inzwischen geändert") and changes nothing. The browser also locks its input from sending until the new state arrives |
| Leaving | "Aufgeben" ends the game, the opponent wins (`forfeit`) |
| Disconnect | The player to move who is disconnected for more than **90 s** while the opponent is connected loses ("war zu lange nicht verbunden"). If both are gone the game waits; after 24 h it is aborted (no result) |
| Turn time | Every action has **5 minutes** while the opponent is connected, also for someone who stays connected and does nothing ("hat die Zugzeit überschritten"): a lost game can't be held up by leaving the tab open. The time shows in the last minute. |
| Next round | The host opens a new lobby with the same mode and the opponent; fleets are placed anew ("Letzte Aufstellung" brings back the last one, kept in the browser) |

Everything runs on the event loop (like Pixel-Pasch), so two messages never change a game at the same time.

### Restarts and persistence

A running game is stored after every action (`ships_games.state`: fleets, shots, sightings, chart, energy, abilities used, the log); after a restart the api loads it, both count as disconnected from that moment and the running turn starts anew. The end is stored once: `shipsdb.finish()` is an `UPDATE … WHERE status = 'active'` that writes every seat's figures in the same transaction. Lobbies are in memory only.

### Protocol

`/api/ships/ws/game/<id>`: the first message is `{"token": "…"}` (seat token) or `{}` (accounts by their session).

| From | Message | Meaning |
|---|---|---|
| host (lobby) | `mode` (`classic`, `tactics`; the guest must confirm again), `public`, `kick`, `close`, `start` (`fleet`, `character`) | |
| guest (lobby) | `ready` (`ready`, with `fleet` and `character` when true), `leave` | |
| player | `fire` (`v`, `cell`), `ability` (`v`, `ability`, `target`: `{cell}`, `{cells: [a, b]}`, `{cell, dir: "h"\|"v"}` or `{}`), `leave` | |
| host (end) | `rematch` | |
| server | `lobby` (own setup only, the other seat's readiness), `state` (each seat its own view), `rematch` (`game`), `error`, `closed`, `kicked` | |

A fleet is five entries in the order above: `{"cell": first cell (top or left end), "dir": "h" | "v"}`.

HTTP under `/api/ships/`: `GET me` (statistics, latest games, running games, own lobby), `GET leaderboard`, `GET lobbies` (public: host and mode), `POST lobbies` (`mode`, `public`), `GET lobbies/{id}`, `POST lobbies/{id}/join`, `GET games/{id}` (a finished game for its players, header `X-Ships-Token` for guests). Limits as for Pixel-Pasch: 20 new lobbies per IP and hour, 40 joins per 15 minutes, the WebSocket limits of `rooms.py`.

### Statistics and leaderboard

Per account (finished games only): games, wins, losses, forfeits, shots, hits, misses, accuracy, ships sunk, abilities used, and games/wins per mode and per commander. The **leaderboard** ranks accounts that appear on leaderboards by **games won**; ties: the better win rate, then the better accuracy, then whoever won first. A simple, transparent metric with no rating to tune; it rewards playing and winning, and accuracy separates equal records.

### Data

Migration 7 in `db.py`, queries in `shipsdb.py`:

| Table | Content |
|---|---|
| `ships_games` | mode, status (`active`, `finished`, `aborted`), how it ended, state (JSON), version, turns, times |
| `ships_players` | per seat: account or guest name, seat token hash, commander, place, why out, shots, hits, ships sunk, abilities used |

Games outlive a deleted account (`ON DELETE SET NULL`, "Gelöschtes Konto"); statistics are computed from the games, so they go with the account. Games with a guest are deleted 7 days after their end, aborted games after a day. Part of the data export (`pixelShips`).

### Files

| File | Content |
|---|---|
| `app/api/shipsrules.py` | fleet, placement, abilities and what they cover, energy constants |
| `app/api/shipsgame.py` | one game: turns, shots, abilities, energy, sinking, forfeits, time rules, views, stored state |
| `app/api/shipsdb.py`, `shipsroutes.py` | storage, statistics, leaderboard; lobbies, WebSocket, ticker, restore |
| `app/api/test_ships.py` | placement, areas, every ability's cost and effect, refusals, scans vs attacks, energy, victory, privacy of the views, storing once, lobbies, reconnects, restart |
| `src/lib/games/ships/` | `rules.ts` (fleet, commanders with texts, areas for the previews), `events.ts` (log lines, what changed between two states; both tested in `rules.test.ts`), `Sea` (one sea: ships, shots, sightings, chart, previews, keyboard), `Placement`, `Commander`, `Energy`, `connection.svelte.ts`, `sounds.ts`, `types.ts` |
| `src/routes/games/pixel-ships/` | hub (`+page`) and `play/` (invitation, lobby, game, end) |

Pixel look: water in lapis with a checker shade, steel hulls with stepped bow and stern, hits as lava squares, sunk ships as dark wrecks with a red cross, sightings as gold diamonds. Fresh cells animate once in pixel steps (a hit bursts, a miss ripples, a sunk ship shakes, scans flash), energy gains rise as a chip; `prefers-reduced-motion` keeps it still. Keyboard: arrow keys and Enter on the sea, R turns ships and lines, 1–3 choose an ability, Escape cancels.

Lobby setup: in Pixel-Ships mode it runs in two steps (tabs "1 Kommandant" and "2 Flotte"): first a short explanation of commanders, energy and costs and the three commander cards, then "Weiter" leads to the fleet with the ready/start buttons; the first tab stays open to change the commander. Classic mode shows only the fleet; a setup the server already has (ready before a reload) opens on the fleet.

Placing: a ship from the dock is held by its bow, a placed one picked up where it was tapped; it turns in all four directions around that held part (a dark square on the sea): R or a right click clockwise, Shift+R back (the keys work anywhere on the page while a ship is in hand). The browser turns that into the server's form (first cell top or left plus `h`/`v`, `heldPlaced` in `rules.ts`), so the API is unchanged.

### Limits

- Two players per game, no spectators, no tournaments, no chat (voice happens in Discord).
- No turn time limit: a connected player who stops playing blocks until the opponent gives up (as in casual Pixel-Pasch).
- The balance comes from a bot simulation, not from real games yet.
- Lobbies are in memory: a restart of the api closes open lobbies (running games go on).

## Stadt, Land, Fluss

The classic word game at `/games/stadt-land-fluss/` for 2 to 8 players, with categories of your own. The name is the game's common name, no brand. An answer only counts if enough of the other players approve it; the host sets how many. The lobby works like Pixel-Pasch's, because the host plays too: an account opens it and chooses the rules, the others join by code or link (accounts, or guests with a name) and say "Bereit", the host starts. It needs two seats.

```
browser ──HTTP /api/slf/…─────▶ api (slfroutes.py)  rooms in memory, nothing in the database
   └──── ──WS /api/slf/ws/<id>─▶   fields, votes        the server draws, locks, counts
```

The server is the referee. The browser sends what stands in the fields and how its player votes, each naming the round; it never sends a letter, a threshold, a result or a point, and the seat comes from the socket, never from the message. Each seat gets its own view: nobody sees other players' fields before the lock, or anyone's votes before the voting ends.

Like the Pixel-Quiz a room lives only in memory: a party game, and answers are free text nobody needs to keep. So there is no statistic, no leaderboard and no database table, and a restart of the api ends running games.

### Lobby

| Setting | Choices | Default |
|---|---|---|
| Categories | a template (Klassisch, Essen & Trinken, Popkultur, Gaming, Lustig & kreativ, Gemischt) or "Eigene" (an empty list), then add, rename, sort, remove: 1 to 28 characters, no empty names, no two that compare the same. At most 12; the list may be short while the host works on it, the start needs 3 | Klassisch |
| Approval | 50, 66, 75, 100 %, shown with a fixed example (1 of 2, 2 of 3, 3 of 4, all) and a sentence with the real votes for the seats taken | 66 % |
| Rounds | 3, 5, 10, 15 | 5 |
| Time per round | 1:00 to 5:00 | 2:00 |
| Time to vote | 1:00 to 5:00 | 2:00 |
| Round ends | `stop` (a player calls stop), `all` (everyone hands in), `timer` (only the clock) | `stop` |
| Letters | any of A–Z, at least 3 | all 26 |
| Letters may repeat | yes or no | no |

Only the host changes settings (messages from others are refused); every change goes to everyone at once and takes back the guests' "Bereit", they agreed to the old rules. Once the match starts it has its own copy. **A new template is one more entry in `TEMPLATES` in `slfrules.py`** (German and English names); the lobby and the hub read them from `GET /api/slf/templates`. The server keeps names as the host chose them, but every browser shows names from a template in its own language (`categoryNames` in `rules.ts`, also after a switch in the lobby or a running game, also in a list changed by hand); own names stay as written.

### A round

1. **roll**: 4 seconds to get ready. The categories are visible and a letter spins in the tile, but that is only for show: the server has drawn the real letter already and sends it when the round starts (`Game.view` leaves it out, also from the list of played letters), so all browsers get it at once. The round's clock starts then.
2. **play**: the letter comes out of a pool, without repeats until all were played; then the pool starts anew, without the letter just played. Q, X and Y stay in but are a quarter as likely (they make most categories a matter of luck). The browser sends the fields 300 ms after every change and once more 1.2 s before the end, so what stands in a field when the round locks counts, without a click. By rule: `stop` needs every field filled with the right letter and gives the others 3 seconds (never more than the clock has left); `all` ends once everyone connected has handed in, and handing in can't be taken back; `timer` has no button.
3. **voting**: everything that isn't empty and starts with the letter goes to the vote. Answers are compared with `compare_key` (case, spaces, punctuation and accents don't count, ä = ae, ß = ss) and checked with `starts_with` (Ä counts as A). Votes can be changed until the voter says "Fertig", which needs a vote on every answer of the others; "Rest gültig" fills the open ones. Whoever has only their own answers in the vote is done at once. A round where nothing can count skips the vote.
4. **results**: every answer with its reason, votes for and against, the votes needed and the points. Everyone says "weiter", or it moves on after 2 minutes.

After the last round comes the end: the shared podium and table (`quiz/Results.svelte`) with the letters as columns; equal points share a place (1, 1, 3). "Nochmal spielen" returns to the same room: same code, rules and players.

### Votes and points

`required_votes = ceil(voters × percent / 100)`, in whole numbers, so 75 % of 4 is exactly 3. `voters` is how many may vote on one answer: the players of the round minus its owner, so the first column of this table is one less than the players at the table.

| Voters | 50 % | 66 % | 75 % | 100 % |
|---:|---:|---:|---:|---:|
| 2 | 1 | 2 | 2 | 2 |
| 3 | 2 | 2 | 3 | 3 |
| 4 | 2 | 3 | 3 | 4 |
| 5 | 3 | 4 | 4 | 5 |
| 6 | 3 | 4 | 5 | 6 |

- **The voters** are fixed when the round locks: everyone still in the match, connected or not. Nobody votes on their own answers (the server refuses it). So with two players the other one decides alone, at any percentage (the lobby says so); with four at 66 % an answer needs 2 of 3. The first-letter rule holds in any case.
- **Missing votes** are no approvals, and the threshold never drops because of them. Whoever leaves during the voting stays counted for that round.
- **The voting ends** when everyone in the match is done, or at its deadline. If only disconnected voters are missing it waits 15 seconds more (they get the full time back if they return), so a refresh loses nothing and a lost player holds nobody up.

| Outcome | Points |
|---|---:|
| empty, wrong first letter, or too few votes | 0 |
| approved, and another approved answer in the category is the same | 5 |
| approved and unique | 10 |

Only approved answers are compared with each other, so a rejected twin costs nobody points. `score_round` is a pure function; `Game._score` is the only place that calls it, on the single step from voting to results, and a score is always the sum of the rounds in `history`, so nothing can count twice.

### Leaving and reconnecting

A refresh or lost connection comes back to the same seat (session cookie, or the seat token in local storage) with its fields, votes and points. Disconnected for 2 minutes means out, back in on return; leaving, or being removed by the host, is final. Out players keep their points but get no place. The host's role passes on if they leave. Fewer than two left end the match at once; a round already in its voting still counts.

### Protocol

WebSocket `/api/slf/ws/<id>`; first message `{"token": …}` (accounts may leave it out). The server sends `lobby` before the start and `state` after it, each seat its own view (`slfgame.Game.view`), `closed` and `kicked`. Game messages carry `round`, so a late or repeated one changes nothing.

| Message | Who | Effect |
|---|---|---|
| `ready`, `public`, `settings`, `kick`, `close`, `start`, `leave` | lobby | as in Pixel-Pasch; `settings` takes any of the fields of `Settings.view` |
| `answers` | player | the fields as they stand; after the lock it is simply too late, no error |
| `submit`, `stop` | player | hands in (`all`) or ends the round (`stop`), with the fields |
| `vote`, `vote-rest`, `vote-done` | voter | one vote (`seat`, `cat`, `valid`, never on one's own), all open ones valid, done |
| `continue` | player | ready for what follows the results |
| `leave`, `remove`, `rematch` | player, host, host | out of the match; another player out; back to the lobby |

HTTP under `/api/slf/`: `templates`, `lobbies` (list and create), `lobbies/<id>`, `lobbies/<id>/join`, `me`.

### Files

| File | Content |
|---|---|
| `app/api/slfrules.py` | settings, templates, category and letter checks, drawing letters, comparing answers, threshold, scoring |
| `app/api/slfgame.py` | one match: phases, deadlines, votes, leaving, ranking, views |
| `app/api/slfroutes.py` | rooms, WebSocket, ticker, housekeeping |
| `app/api/test_slf.py` | threshold, comparing, scoring, settings, letters, rounds, voting, whole matches, leavers, lobbies, reconnects and rematch over WebSockets |
| `src/lib/games/slf/` | `rules.ts` (the same choices and checks for the screens, tested in `rules.test.ts`), `CategoryEditor`, `RulesEditor`, `LetterEditor`, `RulesSummary`, `Segmented`, `PlayerStrip`, `RoundPlay`, `Voting`, `RoundResults`, `connection.svelte.ts`, `sounds.ts`, `types.ts` |
| `src/routes/games/stadt-land-fluss/` | hub (`+page`) and `play/` (invitation, lobby, game, end) |

### Limits

- 2 to 8 players, no joining after the start, no spectators, no chat (voice happens in Discord).
- Rooms are in memory: a restart of the api ends lobbies and running games.
- The server checks only the first letter; whether an answer fits the category is up to the players. With two players the percentage has no effect.
- Players can't suggest categories: the host decides alone.
