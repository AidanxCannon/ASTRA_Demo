"""Higher-level filesystem operations for ASTRA."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import List

from data import setup as data_setup

data_setup.ensure_directories()


def search_for(keyword: str, path: str | Path) -> List[str]:
    base = Path(path)
    matches = [str(p) for p in base.rglob("*") if keyword.lower() in p.name.lower()]
    return matches


def copy_file(src: str | Path, dest: str | Path) -> None:
    shutil.copy2(src, dest)


def delete_file(path: str | Path) -> None:
    Path(path).unlink(missing_ok=True)


def zip_project(path: str | Path, output: str | Path) -> str:
    archive_path = shutil.make_archive(str(output), "zip", root_dir=str(path))
    return archive_path


def read_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, data: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2), encoding="utf-8")


__all__ = [
    "search_for",
    "copy_file",
    "delete_file",
    "zip_project",
    "read_json",
    "write_json",
]

