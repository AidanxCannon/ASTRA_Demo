"""State migration helpers for moving ASTRA across devices."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import List, Tuple

from data import setup as data_setup

from core import audit_logger

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
MIGRATION_LOG_PATH = DATA_DIR / "logs" / "admin" / "migration.log"

INCLUDE_PATHS: Tuple[Path, ...] = (
    DATA_DIR,
    ROOT_DIR / "astra_core",
    ROOT_DIR / "skills",
)

EXCLUDED_SUBPATHS: Tuple[str, ...] = (
    "data/screenshots",
    "data/memory/cache",
    "data/logs/tmp",
    "data/logs/state_bus",
)


def export_state(output_zip: str | Path) -> Path:
    """Bundle ASTRA's portable state into a zip archive."""
    output = Path(output_zip).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    files_written = 0
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for include in INCLUDE_PATHS:
            if not include.exists():
                continue
            for file_path in include.rglob("*"):
                if file_path.is_dir():
                    continue
                rel_path = file_path.relative_to(ROOT_DIR)
                if _should_exclude(rel_path):
                    continue
                archive.write(file_path, arcname=str(rel_path))
                files_written += 1
    _log(f"Exported {files_written} files to {output}")
    return output


def import_state(input_zip: str | Path) -> List[str]:
    """Restore ASTRA state from a previously exported archive."""
    archive_path = Path(input_zip).resolve()
    if not archive_path.exists():
        raise FileNotFoundError(f"No archive found at {archive_path}")
    warnings: List[str] = []
    with zipfile.ZipFile(archive_path, "r") as archive:
        for member in archive.infolist():
            rel_path = Path(member.filename)
            if member.is_dir() or _path_is_unsafe(rel_path):
                continue
            dest = ROOT_DIR / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                backup = dest.with_suffix(dest.suffix + ".bak")
                dest.rename(backup)
                warning = f"Conflict on {dest}; existing file moved to {backup}"
                warnings.append(warning)
                _log(warning)
            with archive.open(member, "r") as source, dest.open("wb") as target:
                shutil.copyfileobj(source, target)
    _log(f"Imported archive {archive_path}")
    if not audit_logger.verify_chain():
        warning = "Audit log integrity check failed after import."
        warnings.append(warning)
        _log(warning)
    return warnings


def _should_exclude(rel_path: Path) -> bool:
    posix = rel_path.as_posix()
    return any(posix.startswith(prefix) for prefix in EXCLUDED_SUBPATHS)


def _path_is_unsafe(rel_path: Path) -> bool:
    return rel_path.is_absolute() or ".." in rel_path.parts


def _log(message: str) -> None:
    MIGRATION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    MIGRATION_LOG_PATH.open("a", encoding="utf-8").write(f"{message}\n")


__all__ = ["export_state", "import_state"]
