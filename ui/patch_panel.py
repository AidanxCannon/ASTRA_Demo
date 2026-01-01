from __future__ import annotations

import json
import difflib
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
)


class PatchPanel(QWidget):
    apply_requested = pyqtSignal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setSpacing(12)

        header = QLabel("Proposed Changes")
        header.setStyleSheet("font-size: 22px; font-weight: 600;")
        root.addWidget(header)

        self.json_input = QPlainTextEdit()
        self.json_input.setPlaceholderText("Paste FILE_PATCH array here…")
        root.addWidget(self.json_input, 1)

        controls = QHBoxLayout()
        self.load_button = QPushButton("Load Patches")
        self.load_button.clicked.connect(self._load_patches)
        self.apply_button = QPushButton("Apply All")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._emit_apply)
        controls.addWidget(self.load_button)
        controls.addWidget(self.apply_button)
        root.addLayout(controls)

        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._display_diff)
        root.addWidget(self.list_widget, 1)

        diff_layout = QHBoxLayout()
        self.before_view = QTextEdit()
        self.before_view.setReadOnly(True)
        self.after_view = QTextEdit()
        self.after_view.setReadOnly(True)
        diff_layout.addWidget(self.before_view, 1)
        diff_layout.addWidget(self.after_view, 1)
        root.addLayout(diff_layout)

        self._patches: list[dict] = []
        self._busy = False

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.load_button.setDisabled(busy)
        self.apply_button.setDisabled(busy or not self._patches)
        self.json_input.setDisabled(busy)

    def load_rebased(self, patches: list[dict]) -> None:
        self.json_input.setPlainText(json.dumps(patches, indent=2))
        self._patches = patches
        self.apply_button.setEnabled(bool(patches) and not self._busy)
        self._refresh_list()

    def _load_patches(self) -> None:
        try:
            payload = json.loads(self.json_input.toPlainText())
        except json.JSONDecodeError:
            self.before_view.setPlainText("Invalid JSON payload.")
            return
        if not isinstance(payload, list):
            self.before_view.setPlainText("Payload must be a list of patches.")
            return
        self._patches = payload
        self._refresh_list()
        self.apply_button.setEnabled(bool(payload) and not self._busy)

    def _display_diff(self, current: QListWidgetItem) -> None:
        if not current:
            self.before_view.clear()
            self.after_view.clear()
            return
        patch = current.data(Qt.ItemDataRole.UserRole) or {}
        path = patch.get("path")
        before_hash = patch.get("before_hash")
        after_text = patch.get("after_text", "")
        before_text = Path(path).read_text(encoding="utf-8") if Path(path).exists() else ""
        diff = "\n".join(difflib.unified_diff(before_text.splitlines(), after_text.splitlines(), lineterm=""))
        self.before_view.setPlainText(f"Before hash: {before_hash}\n\n{before_text}")
        self.after_view.setPlainText(diff or after_text)

    def _emit_apply(self) -> None:
        if self._patches:
            self.apply_requested.emit(self._patches)

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        for patch in self._patches:
            item = QListWidgetItem(f"{patch.get('path')} – {patch.get('rationale', '')}")
            item.setData(Qt.ItemDataRole.UserRole, patch)
            self.list_widget.addItem(item)
        if self._patches:
            self.list_widget.setCurrentRow(0)
