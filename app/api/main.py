"""Accounts API of mrxmrq.de: username + password, no e-mail; the browser games' routes come from games.py,
the Pixel-Quiz (lobbies, WebSocket) from quizroutes.py, chess (lobbies, ranked, tournaments) from chessroutes.py, the chess puzzles from chesspuzzles.py,
Pixel-Pasch (lobbies, tournaments) from paschroutes.py, Stadt, Land, Fluss from slfroutes.py, the short links of Pixel-Link (/s/<code>, /api/links/)
from linkroutes.py, the Pixel-Kino rooms (watching YouTube together) from kinoroutes.py, Pixel-Ships (naval
battle for two) from shipsroutes.py, the shared scenes of /aio1/ to /aio3/ from aioroutes.py.

Served by nginx under /api/, JSON only. A forgotten password is reset with the recovery code
shown once at sign-up. Endpoints are plain `def` functions, so FastAPI runs them in its thread
pool (password hashing never blocks other requests). See docs/accounts.md.

Environment:
    ACCOUNTS_PEPPER   secret mixed into every hash, at least 64 hex characters (required)
    ACCOUNTS_DB       path of the SQLite file (default /data/accounts.db)
    COOKIE_SECURE=0   plain `session` cookie without Secure, for local development over http
    GAMES_PREPARE=0   don't generate puzzles in the background (tests)
"""

import asyncio
import logging
import os
import re
import sqlite3
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictBool

import aioroutes
import chessdb
import chesspuzzles
import chessroutes
import db
import gamify
import games
import gcroutes
import kinoroutes
import linkdb
import linkroutes
import paschdb
import paschroutes
import quizboard
import quizroutes
import security
import shipsdb
import shipsroutes
import rouletteroutes
import slfroutes
from limits import Limiter, sweep_all
from web import COOKIE, ApiError, client_ip, current_session, end_session, require_session, start_session, too_many

# uvicorn's logger, so the messages show up in `docker compose logs api`
log = logging.getLogger("uvicorn.error")

# Like Minecraft names; compared without case
NAME = re.compile(r"[A-Za-z0-9_]{3,16}")
RESERVED = {
    "admin", "administrator", "root", "system", "support", "moderator", "mod", "owner", "mrxmrq",
    "konto", "account", "api", "null", "undefined", "anonymous", "anonym", "gast", "guest",
}

MINUTE = 60
limits = {
    "login_ip": Limiter(20, 15 * MINUTE),
    # per name and IP, so a stranger's wrong guesses don't lock the owner out; the higher limit
    # per name alone is for guessing from many addresses
    "login_name": Limiter(8, 15 * MINUTE),
    "login_name_all": Limiter(100, 15 * MINUTE),
    "register_ip": Limiter(5, 60 * MINUTE),
    "recover_ip": Limiter(10, 60 * MINUTE),
    "recover_name": Limiter(5, 60 * MINUTE),
    "recover_name_all": Limiter(30, 60 * MINUTE),
    # asking for the password while logged in: hashing is what costs, right or wrong
    "password_user": Limiter(10, 15 * MINUTE),
}


async def sweeper() -> None:
    """IP addresses leave the attempt limits as soon as their window has passed."""
    while True:
        await asyncio.sleep(MINUTE)
        sweep_all()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    games.housekeeping(force=True)
    if os.environ.get("GAMES_PREPARE", "1") != "0":
        games.start_preparing()
    # Pixel-Quiz lobbies live in memory: images of lobbies from before the restart go
    quizboard.purge()
    janitor = asyncio.create_task(quizroutes.janitor())
    # chess games go on after a restart; the ticker runs their clocks and the matchmaking
    chessroutes.restore()
    ticker = asyncio.create_task(chessroutes.ticker())
    # Pixel-Pasch games too; its ticker applies the turn and reconnect limits
    paschroutes.restore()
    dice = asyncio.create_task(paschroutes.ticker())
    # Pixel-Ships games too; its ticker applies the reconnect limit
    shipsroutes.restore()
    fleet = asyncio.create_task(shipsroutes.ticker())
    # Stadt, Land, Fluss: rooms in memory; the ticker runs the round, voting and result clocks
    words = asyncio.create_task(slfroutes.ticker())
    # Pixellette tables: in memory; the ticker runs the countdown and the next round
    wheel = asyncio.create_task(rouletteroutes.ticker())
    # Pixel-Kino rooms: the ticker hands the host's role on and closes empty rooms
    kino_ticker = asyncio.create_task(kinoroutes.ticker())
    # Pixel-Link counts clicks in memory and stores them every few seconds
    link_clicks = asyncio.create_task(linkroutes.flusher())
    limit_sweeper = asyncio.create_task(sweeper())
    log.info("accounts api ready, %d accounts", db.count_users())
    yield
    janitor.cancel()
    ticker.cancel()
    dice.cancel()
    fleet.cancel()
    words.cancel()
    wheel.cancel()
    kino_ticker.cancel()
    link_clicks.cancel()
    limit_sweeper.cancel()
    await asyncio.gather(link_clicks, return_exceptions=True)
    db.close()


# no interactive docs in production: nothing here is meant to be explored
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(games.router)
app.include_router(quizroutes.router)
app.include_router(chesspuzzles.router)
app.include_router(chessroutes.router)
app.include_router(paschroutes.router)
app.include_router(shipsroutes.router)
app.include_router(slfroutes.router)
app.include_router(rouletteroutes.router)
app.include_router(linkroutes.router)
app.include_router(kinoroutes.router)
app.include_router(aioroutes.router)
app.include_router(gcroutes.router)


# ---------- errors ----------


@app.exception_handler(ApiError)
async def api_error(_request: Request, err: ApiError):
    headers = {"Retry-After": str(err.extra["retryAfter"])} if "retryAfter" in err.extra else None
    return JSONResponse({"error": err.message, **err.extra}, status_code=err.status, headers=headers)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _err: RequestValidationError):
    return JSONResponse({"error": "Ungültige Anfrage."}, status_code=400)


@app.exception_handler(Exception)
async def unexpected(request: Request, err: Exception):
    # never log request data (names, passwords)
    log.error("%s %s failed: %s", request.method, request.url.path, type(err).__name__)
    return JSONResponse({"error": "Da ist etwas schiefgelaufen. Bitte versuch es später nochmal."}, status_code=500)


@app.middleware("http")
async def guard(request: Request, call_next):
    # cross-site requests must not change anything (SameSite cookie + Origin check)
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and urlsplit(origin).netloc != request.headers.get("host"):
        return JSONResponse({"error": "Nicht erlaubt."}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


# ---------- request bodies ----------


class Credentials(BaseModel):
    name: str = Field(max_length=64)
    password: str = Field(max_length=256)


class Registration(Credentials):
    adult: StrictBool = False


class Recovery(BaseModel):
    name: str = Field(max_length=64)
    code: str = Field(max_length=64)
    password: str = Field(max_length=256)


class PasswordChange(BaseModel):
    current: str = Field(max_length=256)
    password: str = Field(max_length=256)


class Confirmation(BaseModel):
    password: str = Field(max_length=256)


class Settings(BaseModel):
    # each one only when it changes
    leaderboards: StrictBool | None = None
    replays: StrictBool | None = None


# ---------- helpers ----------


def public_user(user: sqlite3.Row) -> dict:
    return {"name": user["name"], "createdAt": user["created_at"], "leaderboards": bool(user["leaderboards"]),
            "replays": bool(user["replays"])}


def check_name(name: str) -> None:
    if not NAME.fullmatch(name):
        raise ApiError(400, "Der Name braucht 3 bis 16 Zeichen: Buchstaben, Ziffern oder _.", field="name")
    if name.lower() in RESERVED:
        raise ApiError(400, "Dieser Name ist reserviert.", field="name")


def check_password(password: str, name: str) -> None:
    problem = security.password_problem(password, name)
    if problem:
        raise ApiError(400, problem, field="password")


def require_password(user: sqlite3.Row, password: str) -> None:
    key = str(user["id"])
    if wait := limits["password_user"].blocked(key):
        raise too_many(wait)
    limits["password_user"].hit(key)
    if not security.verify_password(password, user["password_hash"]):
        raise ApiError(403, "Das Passwort stimmt nicht.", field="current")


def new_recovery(user_id: int) -> str:
    code = security.new_recovery_code()
    db.set_recovery(user_id, security.hash_secret(security.normalise_recovery_code(code)))
    return code


# ---------- routes ----------


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/me")
def me(request: Request):
    session = current_session(request)
    return {"user": public_user(session) if session else None}


@app.post("/api/register", status_code=201)
def register(body: Registration, request: Request, response: Response):
    ip = client_ip(request)
    if wait := limits["register_ip"].blocked(ip):
        raise too_many(wait)
    check_name(body.name)
    if not body.adult:
        raise ApiError(400, "Ein Konto gibt es erst ab 18 Jahren.", field="adult")
    check_password(body.password, body.name)
    if db.user_by_name(body.name):
        raise ApiError(409, "Der Name ist schon vergeben.", field="name")

    limits["register_ip"].hit(ip)
    code = security.new_recovery_code()
    try:
        user_id = db.create_user(
            body.name,
            security.hash_password(body.password),
            security.hash_secret(security.normalise_recovery_code(code)),
        )
    except sqlite3.IntegrityError:  # two sign-ups with the same name at the same moment
        raise ApiError(409, "Der Name ist schon vergeben.", field="name") from None
    start_session(response, user_id)
    return {"user": public_user(db.user_by_id(user_id)), "recoveryCode": code}


@app.post("/api/login")
def login(body: Credentials, request: Request, response: Response):
    ip, name = client_ip(request), body.name.lower()
    key = f"{ip}|{name}"
    if wait := max(limits["login_ip"].blocked(ip), limits["login_name"].blocked(key), limits["login_name_all"].blocked(name)):
        raise too_many(wait)

    user = db.user_by_name(body.name)
    ok = security.verify_password(body.password, user["password_hash"]) if user else security.verify_dummy(body.password)
    if not ok:
        limits["login_ip"].hit(ip)
        limits["login_name"].hit(key)
        limits["login_name_all"].hit(name)
        raise ApiError(401, "Name oder Passwort stimmt nicht.")

    limits["login_name"].reset(key)
    limits["login_name_all"].reset(name)
    if security.needs_rehash(user["password_hash"]):
        db.set_password(user["id"], security.hash_password(body.password), changed=False)
    start_session(response, user["id"])
    return {"user": public_user(user)}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token:
        db.delete_session(security.hash_secret(token))
    end_session(response)
    return {"ok": True}


@app.post("/api/recover")
def recover(body: Recovery, request: Request, response: Response):
    ip, name = client_ip(request), body.name.lower()
    key = f"{ip}|{name}"
    if wait := max(limits["recover_ip"].blocked(ip), limits["recover_name"].blocked(key), limits["recover_name_all"].blocked(name)):
        raise too_many(wait)

    user = db.user_by_name(body.name)
    code_hash = security.hash_secret(security.normalise_recovery_code(body.code))
    if not user or not security.same_secret(code_hash, user["recovery_hash"]):
        limits["recover_ip"].hit(ip)
        limits["recover_name"].hit(key)
        limits["recover_name_all"].hit(name)
        raise ApiError(401, "Name oder Wiederherstellungscode stimmt nicht.")
    check_password(body.password, user["name"])

    # the old code is used up; every other device is logged out
    db.set_password(user["id"], security.hash_password(body.password))
    code = new_recovery(user["id"])
    db.delete_all_sessions(user["id"])
    limits["recover_name"].reset(key)
    limits["recover_name_all"].reset(name)
    start_session(response, user["id"])
    return {"user": public_user(db.user_by_id(user["id"])), "recoveryCode": code}


@app.post("/api/password")
def change_password(body: PasswordChange, request: Request):
    session = require_session(request)
    require_password(session, body.current)
    check_password(body.password, session["name"])
    db.set_password(session["id"], security.hash_password(body.password))
    # stay logged in here, log out everywhere else
    db.delete_other_sessions(session["id"], session["token_hash"])
    return {"ok": True}


@app.post("/api/recovery-code")
def recovery_code(body: Confirmation, request: Request):
    session = require_session(request)
    require_password(session, body.password)
    return {"recoveryCode": new_recovery(session["id"])}


@app.post("/api/settings")
def settings(body: Settings, request: Request):
    session = require_session(request)
    if body.leaderboards is not None:
        db.set_leaderboards(session["id"], body.leaderboards)
    if body.replays is not None:
        db.set_replays(session["id"], body.replays)
    return {"user": public_user(db.user_by_id(session["id"]))}


@app.get("/api/export")
def export(request: Request):
    """Art. 15 / 20 DSGVO: everything stored about the account, as a file."""
    session = require_session(request)
    user = db.user_by_id(session["id"])
    data = {
        "exportiertAm": db.now(),
        "konto": {
            "name": user["name"],
            "erstelltAm": user["created_at"],
            "passwortGeaendertAm": user["password_changed_at"],
            "aufBestenlisten": bool(user["leaderboards"]),
            "sudokuReplaysAufnehmen": bool(user["replays"]),
        },
        "sitzungen": [{"angemeldetAm": s["created_at"], "gueltigBis": s["expires_at"]} for s in db.user_sessions(user["id"])],
        "spiele": games.export(user["id"]),
        "schach": chessdb.export(user["id"]),
        "schachPuzzles": chesspuzzles.export(user["id"]),
        "pixelPasch": paschdb.export(user["id"]),
        "pixelShips": shipsdb.export(user["id"]),
        "kurzlinks": linkdb.export(user["id"]),
        "gamecenter": gamify.export(user["id"]),
        "hinweis": "Passwort und Wiederherstellungscode sind nur als nicht umkehrbarer Hash gespeichert.",
    }
    headers = {"Content-Disposition": f'attachment; filename="mrxmrq-konto-{user["name"]}.json"'}
    return JSONResponse(data, headers=headers)


@app.post("/api/delete")
def delete_account(body: Confirmation, request: Request, response: Response):
    """Art. 17 DSGVO: deleted at once, together with everything that belongs to the account."""
    session = require_session(request)
    require_password(session, body.password)
    db.delete_user(session["id"])
    end_session(response)
    return {"ok": True}
