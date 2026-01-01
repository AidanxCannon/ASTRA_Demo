"""Launcher script for the ASTRA desktop GUI."""

from __future__ import annotations

import sys

import requests
from PyQt6.QtWidgets import QApplication, QMessageBox

from ui.astra_app import ASTRAConsole

OLLAMA_STATUS_URL = "http://localhost:11434/api/tags"


def _ollama_running() -> bool:
    try:
        response = requests.get(OLLAMA_STATUS_URL, timeout=2)
        response.raise_for_status()
        return True
    except requests.RequestException:
        return False


def main() -> None:
    """Entry point for launching ASTRA Console."""
    print("Launching ASTRA Console...")
    app = QApplication(sys.argv)

    if not _ollama_running():
        QMessageBox.warning(
            None,
            "ASTRA Console",
            "Start Ollama to use ASTRA.",
        )
        sys.exit(1)

    window = ASTRAConsole()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
