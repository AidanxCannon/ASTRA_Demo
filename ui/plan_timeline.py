from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)


class PlanTimeline(QFrame):
    retry_requested = pyqtSignal(str)
    apply_requested = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("PlanTimeline")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel("Autonomy Timeline")
        header.setStyleSheet("font-weight: 600; font-size: 14px;")
        layout.addWidget(header)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.retry_button = QPushButton("Retry Step")
        self.retry_button.setEnabled(False)
        self.retry_button.clicked.connect(self._retry_clicked)
        self.apply_button = QPushButton("Apply Patch")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._apply_clicked)
        buttons.addWidget(self.retry_button)
        buttons.addWidget(self.apply_button)
        layout.addLayout(buttons)

        self._steps = {}
        self._selected_step: str | None = None
        self._patches = {}
        self.list_widget.currentItemChanged.connect(self._on_item_selected)

    # ------------------------------------------------------------------
    def load_plan(self, plan: dict) -> None:
        self.list_widget.clear()
        self._steps = {}
        self._patches = plan.get("patches", {})
        for step in sorted(plan.get("steps", []), key=lambda x: x.get("order", 0)):
            self._add_step(step)

    def update_step(self, payload: dict) -> None:
        step_id = payload.get("step_id")
        status = payload.get("status")
        if not step_id or step_id not in self._steps:
            return
        self._steps[step_id]["status"] = status
        item: QListWidgetItem = self._steps[step_id]["item"]
        item.setText(self._format_text(self._steps[step_id]["data"]))

    def register_patch(self, step_id: str, patch: dict) -> None:
        bucket = self._patches.setdefault(step_id, [])
        bucket.append(patch)
        if self._selected_step == step_id:
            self.apply_button.setEnabled(True)

    # ------------------------------------------------------------------
    def _add_step(self, step: dict) -> None:
        item = QListWidgetItem(self._format_text(step))
        item.setData(Qt.ItemDataRole.UserRole, step.get("id"))
        self.list_widget.addItem(item)
        self._steps[step.get("id")] = {"data": step, "item": item, "status": step.get("status")}

    def _format_text(self, step: dict) -> str:
        status = step.get("status", "pending")
        emoji = {"pending": "⏳", "running": "⚙️", "done": "✅", "failed": "❌", "error": "⚠️"}.get(status, "•")
        return f"{emoji} [{step.get('tool')}] {step.get('goal')}"

    def _on_item_selected(self, current: QListWidgetItem, _previous: QListWidgetItem) -> None:
        if not current:
            self._selected_step = None
            self.retry_button.setEnabled(False)
            self.apply_button.setEnabled(False)
            return
        step_id = current.data(Qt.ItemDataRole.UserRole)
        self._selected_step = step_id
        self.retry_button.setEnabled(True)
        self.apply_button.setEnabled(bool(self._patches.get(step_id)))

    def _retry_clicked(self) -> None:
        if self._selected_step:
            self.retry_requested.emit(self._selected_step)

    def _apply_clicked(self) -> None:
        if not self._selected_step:
            return
        patches = self._patches.get(self._selected_step, [])
        if not patches:
            return
        self.apply_requested.emit(patches[-1]["id"])


__all__ = ["PlanTimeline"]
