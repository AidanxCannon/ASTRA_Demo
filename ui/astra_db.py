"""SQLite persistence layer for ASTRA's desktop app."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "data" / "astra.db"


def _get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS thoughts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reasoning TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )
        conn.commit()


def add_chat(role: str, message: str) -> None:
    """Insert a chat message."""
    timestamp = datetime.utcnow().isoformat()
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO chats (role, message, timestamp) VALUES (?, ?, ?)",
            (role, message, timestamp),
        )
        conn.commit()


def get_chat_history(limit: int = 50) -> List[Dict[str, str]]:
    """Return chat history ordered from oldest to newest."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT role, message, timestamp FROM chats ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    history = [{"role": row["role"], "message": row["message"], "timestamp": row["timestamp"]} for row in rows]
    return list(reversed(history))


def add_thought(reasoning: str) -> None:
    """Store a reasoning trace."""
    timestamp = datetime.utcnow().isoformat()
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO thoughts (reasoning, timestamp) VALUES (?, ?)",
            (reasoning, timestamp),
        )
        conn.commit()


def get_thoughts(limit: int = 50) -> List[Dict[str, str]]:
    """Return the latest reasoning traces."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT reasoning, timestamp FROM thoughts ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"reasoning": row["reasoning"], "timestamp": row["timestamp"]} for row in rows]


def add_task(goal: str, status: str = "pending") -> int:
    """Insert a task/goal and return its ID."""
    timestamp = datetime.utcnow().isoformat()
    with _get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (goal, status, timestamp) VALUES (?, ?, ?)",
            (goal, status, timestamp),
        )
        conn.commit()
        return cursor.lastrowid


def update_task(task_id: int, status: str) -> None:
    """Update the status of a saved task."""
    with _get_connection() as conn:
        conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        conn.commit()


def get_tasks() -> List[Dict[str, str]]:
    """Fetch all tasks."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id, goal, status, timestamp FROM tasks ORDER BY id DESC"
        ).fetchall()
    return [
        {"id": row["id"], "goal": row["goal"], "status": row["status"], "timestamp": row["timestamp"]}
        for row in rows
    ]


_init_db()

__all__ = [
    "add_chat",
    "get_chat_history",
    "add_thought",
    "get_thoughts",
    "add_task",
    "update_task",
    "get_tasks",
]

