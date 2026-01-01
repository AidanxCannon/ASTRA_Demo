"""Flask application exposing ASTRA's chat interface."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from flask import Flask, jsonify, request, send_from_directory

from core import brain
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "data" / "chats.db"
STATIC_DIR = Path(__file__).parent / "static"

app = Flask(__name__)


def _init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                text TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """
        )
        conn.commit()


def _save_message(role: str, text: str) -> None:
    timestamp = datetime.utcnow().isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO chats (role, text, timestamp) VALUES (?, ?, ?)",
            (role, text, timestamp),
        )
        conn.commit()


def _fetch_history(limit: int = 50) -> list[Dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT role, text, timestamp FROM chats ORDER BY id DESC LIMIT ?", (limit,)
        )
        rows = cursor.fetchall()
    return [{"role": role, "text": text, "timestamp": ts} for role, text, ts in reversed(rows)]


@app.route("/", methods=["GET"])
def index():
    """Serve the chat interface."""
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    """Handle chat messages via JSON."""
    payload = request.get_json(force=True)
    message = (payload or {}).get("message", "").strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    _save_message("user", message)
    response_text = brain.think(message, model="phi3:3.8b")
    _save_message("assistant", response_text)

    return jsonify({"reply": response_text, "history": _fetch_history()})


def create_app() -> Flask:
    """Factory for WSGI servers."""
    _init_db()
    return app


_init_db()

if __name__ == "__main__":
    _init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
