# mrxmrq.de

![Svelte](https://img.shields.io/badge/SvelteKit-FF3E00?style=flat-square&logo=svelte&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

My personal website with browser games, Minecraft stats and small tools.

> [!NOTE]
> Vibe coded side project, started in 2026 and in active development. Live at [mrxmrq.de](https://mrxmrq.de).

---

## About

This is my personal website, served from my home server through a Cloudflare tunnel. It started as a stats page for our Minecraft servers and grew into a small platform with browser games, accounts, a watch together cinema and a URL shortener. The home page is my portfolio.

Unlike my other projects, this one is vibe coded, see [How this was built](#how-this-was-built).

---

## Features

| Section | Route | Status |
|---|---|---|
| Portfolio | `/` | live: a scroll walk through my main projects, from Galaxy Wars to Remote Control; every picture puts itself together while scrolling |
| Games | `/games/` | live: Wordle, Sudoku, the logic puzzle Zip, Pixelsweeper and Snake (`/games/<id>/`) with daily puzzles, streaks and leaderboards; the Pixel-Quiz (`/games/pixel-quiz/`), a quiz show with lobbies, buzzer and optional cameras; Schach (`/games/chess/`) with ranked games, private lobbies, tournaments and puzzles (`/games/chess/puzzles/`: puzzle of the day, rated puzzles on a path, Puzzle Rush, classics); Pixel-Pasch (`/games/pixel-pasch/`), dice for up to four, with lobbies and knockout tournaments; Stadt, Land, Fluss (`/games/stadt-land-fluss/`) with custom categories and a vote on every answer |
| Konto | `/account/` | live: sign-up and login with username + password (no e-mail), settings, data export, deletion |
| Impressum, Datenschutz | `/impressum/`, `/datenschutz/` | texts written; operator details only in `app/.env` (the production build stops until they are filled in) |
| Minecraft | `/minecraft/` | live: project list, leaderboards, fun facts, events, per-player stats, world downloads |
| Pixel-Kino | `/pixel-kino/` | Watch Together: rooms where everyone watches the same YouTube video in sync, host controls, chat, guests welcome; YouTube only after consent |
| Pixel-Link | `/pixel-link/`, `/s/<code>` | live: URL shortener for accounts: short links with alias, QR code, expiry, switching off, click statistics without tracking; anyone can check and report a short link |

The Minecraft section shows every Minecraft server registered in [`app/projects.json`](app/projects.json), grouped into categories (Craft Attack, Modded, Grinding). Each project page is built like a server page on craftattack.one: key figures, "Wusstest du?" fun facts, the players currently online, the latest events (deaths, advancements, first joins) and nine top-10 leaderboards. Each player has a page with their stats and ranks, many more numbers, when they play, their favourites (most mined, placed, killed, …), their latest events and all raw stats. Finished projects can be archived: their stats are frozen and stay online after the server and its world are deleted. Worlds can be downloaded as zip.

The site has a light and a dark theme (follows the system, switchable in the header, where the sun sets and the moon rises in the page header). Accounts for the browser games are just a username and a password (no e-mail); the only cookie is the login session, the theme choice is kept in the browser's local storage. No tracking, no ads, no access logs.

---

## Tech

SvelteKit (Svelte 5, TypeScript, static adapter) · nginx · Node (stats exporter) · Python · FastAPI · SQLite · Docker Compose · Cloudflare Tunnel

---

## Architecture

```
app/projects.json ──build──▶ SvelteKit (static) ──▶ nginx container (web)
        │                                               ▲ serves /data/ read-only
        └──runtime──▶ stats-exporter container ──JSON/PNG/ZIP──▶ volume stats-data
                        reads /home/server/worlds (read-only: stats, advancements, logs)
                        pings the Minecraft servers
```

- **web**: SvelteKit with `adapter-static`; every page is prerendered and served by a hardened nginx container.
- **stats-exporter**: a small Node script without dependencies. Every few minutes it reads the stat and advancement files of each world and the deaths/joins in its server logs (never chat or IPs), pings the servers and writes JSON (plus player heads and world zips) into a shared volume.
- The browser loads that JSON from `/data/…` and refreshes it every minute.
- **api**: a small Python service (FastAPI, SQLite) for the accounts and the browser games (daily puzzles, results checked on the server, streaks, leaderboards) the Pixel-Kino rooms and the short links of Pixel-Link, only reachable through nginx under `/api/` and `/s/`, see [docs/accounts.md](docs/accounts.md), [docs/games.md](docs/games.md) and [docs/links.md](docs/links.md).

Details: [docs/architecture.md](docs/architecture.md).

---

## Getting Started

```bash
cd app
npm install
npm run stats:dev        # export real stats into static/data (git-ignored)
npm run dev -- --host    # http://<SERVER-IP>:5173
```

Deploy:

```bash
cd app
npm run build            # optional: check that the build succeeds
docker compose up -d --build
```

Everything about the development workflow is in [DEV.md](DEV.md).

---

## Documentation

| Document | Content |
|---|---|
| [DEV.md](DEV.md) | development, build, deploy, logs |
| [docs/minecraft.md](docs/minecraft.md) | registering Minecraft projects, groups, stat paths and leaderboards, archiving, world downloads, settings, troubleshooting |
| [docs/architecture.md](docs/architecture.md) | containers, data flow, exporter run cycle, data format, security |
| [docs/accounts.md](docs/accounts.md) | accounts: data, security, API endpoints, moderation, legal notes |
| [docs/games.md](docs/games.md) | browser games: rules, daily puzzles, server checks, streaks, guests, leaderboards, live activity, API, tests |
| [docs/gamecenter.md](docs/gamecenter.md) | Gamecenter: coins per game, quests and badges, slot machine, notifications, player profiles |
| [docs/kino.md](docs/kino.md) | Pixel-Kino (Watch Together): provider and consent, sync model, rooms and host, chat, protocol, limits |
| [docs/links.md](docs/links.md) | Pixel-Link (URL shortener): redirect, data, statistics, security, limits, moderation, configuration, deployment |
| [docs/aio.md](docs/aio.md) | the secret scenes for the cooler's LCD: three worlds, shared state, iframe |
| [docs/frontend.md](docs/frontend.md) | routes, design system, components, Minecraft GUI styles |

---

## Project Structure

```
.
├── README.md                 this file
├── DEV.md                    development workflow
├── docs/                     detailed documentation
└── app/
    ├── projects.json         Minecraft project registry (groups + projects)
    ├── docker-compose.yml    web + stats-exporter + api
    ├── Dockerfile            web image (SvelteKit build → nginx)
    ├── nginx.conf
    ├── .env.example          settings (copy to .env)
    ├── stats-exporter/       exporter script, German Minecraft names + its Dockerfile
    ├── api/                  accounts API (Python, FastAPI, SQLite) + its Dockerfile and tests
    ├── scripts/              build-mc-lang.mjs (regenerates the German names)
    ├── src/
    │   ├── routes/           pages, layout, global CSS
    │   └── lib/
    │       ├── components/   generic components
    │       └── minecraft/    Minecraft data layer and components
    └── static/               fonts, fallback head (the logo/favicon is src/lib/assets/logo.svg)
```

---

## Status

| Area | State | Note |
|---|---|---|
| Minecraft stats | ✓ Done | Live |
| Browser games and accounts | ✓ Done | Live, new games keep coming |
| Pixel-Kino, Pixel-Link | ✓ Done | Live |
| Portfolio | ✗ Not done | Planned |
| Development | Active | |

---

## How this was built

Large parts of this project were written with AI assistance (Claude). I came up with the ideas, designed the features, reviewed the result and run it on my own server. I mark it as vibe coded to be honest about that.

---

## Credits

- [Monocraft](https://github.com/IdreesInc/Monocraft) font (SIL Open Font License, see `app/static/fonts/Monocraft-LICENSE.txt`)
- [Bricolage Grotesque](https://fontsource.org/fonts/bricolage-grotesque) via Fontsource
- Player heads from [mc-heads.net](https://mc-heads.net), cached by the exporter
- German block, item, mob, advancement and death message names from Mojang's language files (`app/stats-exporter/minecraft-de.json`)
- Design inspired by [craftattack.one](https://craftattack.one/stats/)
- Chess puzzles of the day, rated puzzles and Puzzle Rush from the [Lichess puzzle database](https://database.lichess.org/#puzzles) (CC0), a selection in `app/api/chess-puzzle-pool.tsv`
- Chess game review by [Stockfish](https://stockfishchess.org) (GPL-3.0-or-later, [source](https://github.com/official-stockfish/Stockfish)), built from source (tag `sf_19`) in a stage of the API image, run on the server only; grading after the formulas Lichess publishes

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.

---

## License

[MIT](LICENSE) © 2026 MrXMrQ

Fonts, Minecraft names and other third party content listed under Credits keep their own licenses.
