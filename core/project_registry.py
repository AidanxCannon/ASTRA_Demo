"""Registry managing ASTRA project metadata."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "data" / "projects.db"


class ProjectRegistry:
    def __init__(self) -> None:
        self._init_db()

    def register_project(self, name: str, path: str, status: str) -> None:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO projects (name, path, status) VALUES (?, ?, ?)",
                (name, path, status),
            )
            conn.commit()

    def update_status(self, name: str, new_status: str) -> None:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("UPDATE projects SET status=? WHERE name=?", (new_status, name))
            conn.commit()

    def list_projects(self) -> List[Dict[str, str]]:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute("SELECT name, path, status FROM projects")
            return [{"name": n, "path": p, "status": s} for n, p, s in cursor.fetchall()]

    def get_project(self, name: str) -> Optional[Dict[str, str]]:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute("SELECT name, path, status FROM projects WHERE name=?", (name,))
            row = cursor.fetchone()
        return {"name": row[0], "path": row[1], "status": row[2]} if row else None

    def _init_db(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    name TEXT PRIMARY KEY,
                    path TEXT NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
            conn.commit()


PROJECT_REGISTRY = ProjectRegistry()


__all__ = ["ProjectRegistry", "PROJECT_REGISTRY"]
