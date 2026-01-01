from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
)


class UIChangePanel(QWidget):
    plan_requested = pyqtSignal(str)
    apply_requested = pyqtSignal(object, str)
    preview_requested = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setSpacing(16)

        title = QLabel("Visual Restyle Lab")
        title.setStyleSheet("font-size: 24px; font-weight: 600;")
        root.addWidget(title)

        input_row = QHBoxLayout()
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("e.g., `Restyle UI to pastel glassmorphism`")
        self.plan_button = QPushButton("Draft Restyle Plan")
        self.plan_button.clicked.connect(self._emit_plan)
        input_row.addWidget(self.prompt_input, 1)
        input_row.addWidget(self.plan_button)
        root.addLayout(input_row)

        self.plan_view = QTextEdit()
        self.plan_view.setReadOnly(True)
        self.plan_view.setPlaceholderText("Plan JSON will appear here.")
        root.addWidget(self.plan_view, 2)

        self.notes_list = QListWidget()
        root.addWidget(self.notes_list, 1)

        button_row = QHBoxLayout()
        self.preview_button = QPushButton("Open Preview")
        self.preview_button.setEnabled(False)
        self.preview_button.clicked.connect(self._emit_preview)
        self.apply_button = QPushButton("Apply Changes")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._emit_apply)

        button_row.addWidget(self.preview_button)
        button_row.addWidget(self.apply_button)
        root.addLayout(button_row)

        self.critique_box = QTextEdit()
        self.critique_box.setPlaceholderText("Leave critique / adjustments before applying.")
        root.addWidget(self.critique_box, 1)

        self._current_plan: dict | None = None

    def set_busy(self, busy: bool) -> None:
        self.plan_button.setDisabled(busy)
        self.prompt_input.setDisabled(busy)
        self.apply_button.setDisabled(busy or self._current_plan is None)
        self.preview_button.setDisabled(busy or self._current_plan is None)
        if busy:
            self.plan_button.setText("Drafting…")
        else:
            self.plan_button.setText("Draft Restyle Plan")

    def show_plan(self, plan: dict) -> None:
        self._current_plan = plan
        self.plan_view.setPlainText(plan.get("json", ""))
        self.notes_list.clear()
        for key, value in plan.get("palette", {}).items():
            item = QListWidgetItem(f"{key}: {value}")
            item.setData(Qt.ItemDataRole.UserRole, value)
            self.notes_list.addItem(item)
        self.preview_button.setEnabled(True)
        self.apply_button.setEnabled(True)

    def _emit_plan(self) -> None:
        prompt = self.prompt_input.text().strip()
        if prompt:
            self.plan_requested.emit(prompt)

    def _emit_preview(self) -> None:
        if self._current_plan:
            self.preview_requested.emit(self._current_plan)

    def _emit_apply(self) -> None:
        if self._current_plan:
            critique = self.critique_box.toPlainText().strip()
            self.apply_requested.emit(self._current_plan, critique)
