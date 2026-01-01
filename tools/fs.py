"""Filesystem helper utilities for ASTRA."""

from __future__ import annotations

from pathlib import Path
from typing import Union

from data import setup as data_setup

data_setup.ensure_directories()


def read_file(path: Union[str, Path]) -> str:
    """Read and return the contents of a file (creates parents if missing)."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.exists():
        return ""
    return file_path.read_text(encoding="utf-8")


def write_file(path: Union[str, Path], content: str) -> None:
    """Write text to a file, creating directories as needed."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")


def append_file(path: Union[str, Path], content: str) -> None:
    """Append text to a file, creating directories as needed."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("a", encoding="utf-8") as handle:
        handle.write(content)


def list_tree(base_path: Union[str, Path]) -> str:
    """Return and print a folder tree for quick inspection."""
    base = Path(base_path)
    if not base.exists():
        return ""

    lines = [base.name]
    for item in sorted(base.rglob("*")):
        relative = item.relative_to(base)
        depth = max(len(relative.parts) - 1, 0)
        indent = "  " * depth
        lines.append(f"{indent}{relative.name}")
    tree_output = "\n".join(lines)
    print(tree_output)  # noqa: T201 - intentional for context
    return tree_output


__all__ = ["read_file", "write_file", "append_file", "list_tree"]
