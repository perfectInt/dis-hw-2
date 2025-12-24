from __future__ import annotations

import os
import sqlite3
import secrets
import time
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl, Field


DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "shorturl.db")


def get_conn() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                clicks INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()


def generate_short_id(length: int = 7) -> str:
    # token_urlsafe дает строку из [A-Za-z0-9_-], обрежем до length
    return secrets.token_urlsafe(8)[:length]


class ShortenIn(BaseModel):
    url: HttpUrl


class ShortenOut(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class StatsOut(BaseModel):
    short_id: str
    full_url: str
    created_at: int
    clicks: int


app = FastAPI(title="Short URL Service")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.post("/shorten", response_model=ShortenOut)
def shorten(payload: ShortenIn, request: Request) -> ShortenOut:
    full_url = str(payload.url)

    with get_conn() as conn:
        # Если такой URL уже есть — можно вернуть существующий short_id (опционально).
        existing = conn.execute(
            "SELECT short_id FROM links WHERE full_url = ? LIMIT 1", (full_url,)
        ).fetchone()
        if existing:
            short_id = existing["short_id"]
        else:
            # Генерируем уникальный short_id
            short_id = generate_short_id()
            for _ in range(10):
                clash = conn.execute(
                    "SELECT 1 FROM links WHERE short_id = ? LIMIT 1", (short_id,)
                ).fetchone()
                if not clash:
                    break
                short_id = generate_short_id()
            else:
                raise HTTPException(status_code=500, detail="Failed to generate unique short_id")

            conn.execute(
                "INSERT INTO links (short_id, full_url, created_at, clicks) VALUES (?, ?, ?, 0)",
                (short_id, full_url, int(time.time())),
            )
            conn.commit()

    base = str(request.base_url).rstrip("/")
    short_url = f"{base}/{short_id}"
    return ShortenOut(short_id=short_id, short_url=short_url, full_url=full_url)


@app.get("/{short_id}")
def redirect(short_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT short_id, full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Short URL not found")

        conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE short_id = ?", (short_id,)
        )
        conn.commit()

        return RedirectResponse(url=row["full_url"], status_code=307)


@app.get("/stats/{short_id}", response_model=StatsOut)
def stats(short_id: str) -> StatsOut:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT short_id, full_url, created_at, clicks FROM links WHERE short_id = ?",
            (short_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Short URL not found")
        return StatsOut(
            short_id=row["short_id"],
            full_url=row["full_url"],
            created_at=row["created_at"],
            clicks=row["clicks"],
        )
