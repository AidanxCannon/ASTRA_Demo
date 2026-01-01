"""PyQt dialog displaying stored task reflections."""

from __future__ import annotations

import threading
from typing import Dict, List

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QLabel,
)

from core.controller import handle_goal as controller_handle_goal
from core.reflection_engine import ReflectionEngine


class ReflectionsDialog(QDialog):
    """Interactive view into /data/reflections/ entries."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Reflections")
        self.resize(720, 520)
        self.engine = ReflectionEngine()
        self.reflections = self.engine.list_reflections(limit=200)
        self.selected: Dict | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Recent Tasks"))

        container = QHBoxLayout()
        self.list_widget = QListWidget()
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        container.addWidget(self.list_widget, 1)

        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        container.addWidget(self.detail_view, 2)
        layout.addLayout(container)

        button_row = QHBoxLayout()
        button_row.addStretch()
        self.run_button = QPushButton("Run Improvement")
        self.run_button.clicked.connect(self._run_improvement)
        button_row.addWidget(self.run_button)
        layout.addLayout(button_row)

        self._populate()

    def _populate(self) -> None:
        self.list_widget.clear()
        for reflection in self.reflections:
            label = f"{reflection.get('goal') or reflection.get('task_id')} • {reflection.get('success_score')}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, reflection)
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

    def _on_selection_changed(self) -> None:
        items = self.list_widget.selectedItems()
        if not items:
            self.detail_view.clear()
            self.selected = None
            return
        item = items[0]
        reflection = item.data(Qt.ItemDataRole.UserRole) or {}
        self.selected = reflection
        ideas = "\n - ".join(reflection.get("improvement_ideas", [])) or "None documented."
        summary = reflection.get("summary", "No summary.")
        score = reflection.get("success_score")
        text = (
            f"Task ID: {reflection.get('task_id')}\n"
            f"Goal: {reflection.get('goal')}\n"
            f"Success Score: {score}\n"
            f"Summary: {summary}\n\n"
            f"Improvement Ideas:\n - {ideas}"
        )
        self.detail_view.setPlainText(text)

    def _run_improvement(self) -> None:
        if not self.selected:
            QMessageBox.information(self, "ASTRA", "Select a reflection first.")
            return
        goal = self.selected.get("goal") or "Follow-up improvement"
        ideas = "; ".join(self.selected.get("improvement_ideas", []))
        adjusted_goal = f"{goal} (improvement run: {ideas or 'apply learnings'})"

        def worker() -> None:
            controller_handle_goal(adjusted_goal)

        threading.Thread(target=worker, daemon=True).start()
        QMessageBox.information(self, "ASTRA", "Improvement run queued in the background.")


__all__ = ["ReflectionsDialog"]
