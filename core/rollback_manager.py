"""Rollback utilities for sandbox workspace."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from core import audit_logger
from core.sandbox import SANDBOX_BASE

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKUP_DIR = ROOT_DIR / "data" / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def snapshot_before(task_id: str) -> Path:
    archive_path = BACKUP_DIR / f"{task_id}_pre.zip"
    if archive_path.exists():
        archive_path.unlink()
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in SANDBOX_BASE.rglob("*"):
            archive.write(file, file.relative_to(SANDBOX_BASE))
    audit_logger.append("sandbox_snapshot", {"task_id": task_id, "path": str(archive_path)})
    return archive_path


def rollback_to(task_id: str) -> Path:
    archive_path = BACKUP_DIR / f"{task_id}_pre.zip"
    if not archive_path.exists():
        raise FileNotFoundError(f"No backup found for {task_id}")
    _clear_workspace()
    with zipfile.ZipFile(archive_path, "r") as archive:
        archive.extractall(SANDBOX_BASE)
    audit_logger.append("sandbox_rollback", {"task_id": task_id, "path": str(archive_path)})
    return archive_path


def verify_integrity() -> bool:
    ok = True
    for archive_path in BACKUP_DIR.glob("*.zip"):
        try:
            with zipfile.ZipFile(archive_path, "r") as archive:
                if archive.testzip():
                    ok = False
        except zipfile.BadZipFile:
            ok = False
    return ok


def _clear_workspace() -> None:
    for item in SANDBOX_BASE.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


__all__ = ["snapshot_before", "rollback_to", "verify_integrity"]
