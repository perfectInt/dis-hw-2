from __future__ import annotations

import os
import sqlite3
from typing import Optional, List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "todo.db")


def get_conn() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()


class ItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: bool = False


class ItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: Optional[bool] = None


class ItemOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    completed: bool


app = FastAPI(title="ToDo Service")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.post("/items", response_model=ItemOut)
def create_item(payload: ItemCreate) -> ItemOut:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (payload.title, payload.description, int(payload.completed)),
        )
        conn.commit()
        item_id = cur.lastrowid

        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return ItemOut(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            completed=bool(row["completed"]),
        )


@app.get("/items", response_model=List[ItemOut])
def list_items() -> List[ItemOut]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id ASC").fetchall()
        return [
            ItemOut(
                id=r["id"],
                title=r["title"],
                description=r["description"],
                completed=bool(r["completed"]),
            )
            for r in rows
        ]


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int) -> ItemOut:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        return ItemOut(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            completed=bool(row["completed"]),
        )


@app.put("/items/{item_id}", response_model=ItemOut)
def update_item(item_id: int, payload: ItemUpdate) -> ItemOut:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")

        new_title = payload.title if payload.title is not None else row["title"]
        new_description = (
            payload.description if payload.description is not None else row["description"]
        )
        new_completed = (
            int(payload.completed) if payload.completed is not None else row["completed"]
        )

        conn.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (new_title, new_description, new_completed, item_id),
        )
        conn.commit()

        updated = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return ItemOut(
            id=updated["id"],
            title=updated["title"],
            description=updated["description"],
            completed=bool(updated["completed"]),
        )


@app.delete("/items/{item_id}")
def delete_item(item_id: int) -> dict:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
    return {"status": "deleted", "id": item_id}
