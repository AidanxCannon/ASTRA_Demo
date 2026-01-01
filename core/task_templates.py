"""Predefined real-world validation tasks."""

from __future__ import annotations

TASK_TEMPLATES = {
    "build_hello_world": "create hello.py that prints Hello World and run it",
    "run_local_tests": "execute pytest in sandbox workspace",
    "convert_docs": "transform README.md into HTML",
}


__all__ = ["TASK_TEMPLATES"]
