"""Sandbox monitor view for recent command executions."""

from __future__ import annotations

import json
import os
import platform
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
)

from core.sandbox import SANDBOX_BASE, LOG_PATH as SANDBOX_LOG


class SandboxMonitor(QDialog):
    """Displays recent sandbox executions, outputs, and folder shortcuts."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sandbox Monitor")
        self.resize(800, 600)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Time", "Command", "Return Code", "Stdout Preview"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.cellClicked.connect(self._show_details)
        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        self.path_label = QLabel(str(SANDBOX_BASE.resolve()))
        open_button = QPushButton("Open Sandbox Folder")
        open_button.clicked.connect(self._open_folder)

        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(QLabel("Current Workspace:"))
        header.addWidget(self.path_label)
        header.addStretch()
        header.addWidget(open_button)
        layout.addLayout(header)
        layout.addWidget(self.table)
        layout.addWidget(QLabel("Stdout/Stderr"))
        layout.addWidget(self.detail_view)
        self.refresh()

    def refresh(self) -> None:
        entries = self._load_entries()
        self.table.setRowCount(len(entries))
        for idx, entry in enumerate(entries):
            self.table.setItem(idx, 0, QTableWidgetItem(entry.get("timestamp", "")))
            self.table.setItem(idx, 1, QTableWidgetItem(entry.get("command", "")))
            self.table.setItem(idx, 2, QTableWidgetItem(str(entry.get("returncode", ""))))
            preview = (entry.get("stdout") or "")[:80]
            self.table.setItem(idx, 3, QTableWidgetItem(preview))
            self.table.item(idx, 0).setData(Qt.ItemDataRole.UserRole, entry)
        if entries:
            self._show_details(0, 0)

    def _load_entries(self) -> list[dict]:
        if not SANDBOX_LOG.exists():
            return []
        entries: list[dict] = []
        with SANDBOX_LOG.open("r", encoding="utf-8") as handle:
            for line in handle.readlines()[-200:]:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return list(reversed(entries))

    def _show_details(self, row: int, column: int) -> None:  # noqa: ARG002
        item = self.table.item(row, 0)
        if not item:
            return
        entry = item.data(Qt.ItemDataRole.UserRole) or {}
        details = (
            f"Command: {entry.get('command')}\n"
            f"Return Code: {entry.get('returncode')}\n\n"
            f"STDOUT:\n{entry.get('stdout','')}\n\nSTDERR:\n{entry.get('stderr','')}"
        )
        self.detail_view.setPlainText(details)

    def _open_folder(self) -> None:
        path = SANDBOX_BASE.resolve()
        if os.name == "nt":
            os.startfile(str(path))
        else:
            system = platform.system()
            if system == "Darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')


__all__ = ["SandboxMonitor"]
