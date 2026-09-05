"""API do Instagram Follower Tracker.

Endpoints:
  GET /api/health
  GET /api/profile/{username}
  GET /api/{username}/followers/recent?limit=50&refresh=false
  GET /api/{username}/following/recent?limit=50&refresh=false
  GET /api/{username}/changes?kind=followers|following
  GET /api/{username}/history
  GET /api/tracked
"""
from __future__ import annotations

import logging
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import config
from database import Database
from tracker import Tracker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("api")

if config.DEMO_MODE:
    from demo_scraper import DemoScraper as _Scraper

    log.warning("DEMO_MODE ativo — dados fictícios, nada é buscado no Instagram")
elif config.SCRAPER_PROVIDER == "apify":
    from apify_scraper import ApifyScraper as _Scraper

    log.info("Provider: Apify (%s) — sem login na sua conta", config.APIFY_ACTOR)
elif config.SCRAPER_PROVIDER == "instaloader":
    from scraper import InstagramScraper as _Scraper

    log.info("Provider: instaloader (sessão de @%s)", config.IG_USERNAME or "?")
else:
    raise SystemExit(
        f"SCRAPER_PROVIDER inválido: {config.SCRAPER_PROVIDER!r} (use instaloader ou apify)"
    )

from scraper import ScraperError  # noqa: E402

db = Database(config.DB_PATH)
tracker = Tracker(_Scraper(), db)

app = FastAPI(title="Instagram Follower Tracker", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _clean(username: str) -> str:
    username = username.strip().lstrip("@").lower()
    if not username or len(username) > 30:
        raise HTTPException(400, "Username inválido")
    return username


@app.get("/api/health")
def health() -> dict:
    provider = "demo" if config.DEMO_MODE else config.SCRAPER_PROVIDER
    return {
        "ok": True,
        "demo_mode": config.DEMO_MODE,
        "provider": provider,
        "account": config.IG_USERNAME or None if provider == "instaloader" else None,
    }


@app.get("/api/profile/{username}")
def profile(username: str) -> dict:
    try:
        return tracker.scraper.get_profile(_clean(username)).to_dict()
    except ScraperError as exc:
        raise HTTPException(502, str(exc)) from exc


@app.get("/api/{username}/followers/recent")
def recent_followers(
    username: str,
    limit: int = Query(50, ge=1, le=500),
    refresh: bool = False,
) -> dict:
    try:
        return tracker.recent(_clean(username), "followers", limit, refresh)
    except ScraperError as exc:
        raise HTTPException(502, str(exc)) from exc


@app.get("/api/{username}/following/recent")
def recent_following(
    username: str,
    limit: int = Query(50, ge=1, le=500),
    refresh: bool = False,
) -> dict:
    try:
        return tracker.recent(_clean(username), "following", limit, refresh)
    except ScraperError as exc:
        raise HTTPException(502, str(exc)) from exc


@app.get("/api/{username}/changes")
def changes(username: str, kind: Literal["followers", "following"] = "followers") -> dict:
    return tracker.changes(_clean(username), kind)


@app.get("/api/{username}/history")
def history(username: str, limit: int = Query(50, ge=1, le=500)) -> list[dict]:
    return db.history(_clean(username), limit)


@app.get("/api/tracked")
def tracked() -> list[dict]:
    return db.tracked_targets()
