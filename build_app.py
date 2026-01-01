"""PyInstaller build helper for the ASTRA desktop app."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ICON_PATH = ROOT_DIR / "ui" / "static" / "astra.ico"
ENTRY_POINT = ROOT_DIR / "ui" / "astra_launcher.py"


def _data_arg(source: Path, destination: str) -> str:
    separator = ";" if os.name == "nt" else ":"
    return f"{source}{separator}{destination}"


def build() -> None:
    """Invoke PyInstaller to create the ASTRA executable."""
    cmd = [
        "pyinstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        str(ENTRY_POINT),
        "--name",
        "ASTRA",
        "--icon",
        str(ICON_PATH),
        "--add-data",
        _data_arg(ROOT_DIR / "core", "core"),
        "--add-data",
        _data_arg(ROOT_DIR / "tools", "tools"),
        "--add-data",
        _data_arg(ROOT_DIR / "data", "data"),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def create_windows_batch(batch_name: str = "build_and_run.bat") -> Path:
    """Generate a helper batch file to build and run ASTRA on Windows."""
    batch_path = ROOT_DIR / batch_name
    lines = [
        "@echo off",
        "echo Building ASTRA desktop app...",
        f'pyinstaller --noconfirm --onefile --windowed "{ENTRY_POINT}" --name "ASTRA" --icon "{ICON_PATH}" '
        f'--add-data "{ROOT_DIR / "core"};core" --add-data "{ROOT_DIR / "tools"};tools" '
        f'--add-data "{ROOT_DIR / "data"};data"',
        "if %errorlevel% neq 0 (",
        '  echo Build failed.',
        "  exit /b %errorlevel%",
        ")",
        "echo Launching ASTRA.exe ...",
        "dist\\ASTRA.exe",
    ]
    batch_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Created {batch_path}")
    return batch_path


if __name__ == "__main__":
    if "--batch" in sys.argv:
        create_windows_batch()
    else:
        build()
