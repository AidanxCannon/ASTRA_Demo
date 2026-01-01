"""Inline clarification dialog for ASTRA's live oversight UI."""

from __future__ import annotations

from typing import Iterable, List, Tuple

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from core import adaptive_memory


class InlineClarificationDialog(QDialog):
    def __init__(self, summary: str, questions: Iterable[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Clarifications Needed")
        self.summary = summary
        self.questions = list(questions)
        self._inputs: List[QLineEdit] = []
        self.remember_box = QCheckBox("Remember preference for future tasks")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(self.summary or "ASTRA needs additional guidance."))
        form = QFormLayout()
        for idx, question in enumerate(self.questions, start=1):
            input_field = QLineEdit()
            input_field.setPlaceholderText("Your answer...")
            form.addRow(QLabel(f"{idx}. {question}"), input_field)
            self._inputs.append(input_field)
        layout.addLayout(form)
        layout.addWidget(self.remember_box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def answers(self) -> List[str]:
        return [field.text().strip() for field in self._inputs if field.text().strip()]


def collect_answers(summary: str, questions: Iterable[str], parent=None) -> Tuple[List[str], bool]:
    dialog = InlineClarificationDialog(summary, questions, parent=parent)
    accepted = dialog.exec()
    answers = dialog.answers() if accepted else []
    remember = bool(accepted and dialog.remember_box.isChecked())
    if remember and answers:
        try:
            adaptive_memory.store_interaction(
                "Clarification preference",
                " | ".join(f"{q}: {a}" for q, a in zip(dialog.questions, answers)),
                ["clarification", "preference"],
            )
        except Exception:
            pass
    return answers, remember


__all__ = ["InlineClarificationDialog", "collect_answers"]
