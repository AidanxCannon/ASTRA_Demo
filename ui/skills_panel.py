"""PyQt6 panel for viewing and managing ASTRA skills."""

from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from core import skill_executor, skill_trainer
from core.skills import get_library, Skill
from ui import astra_db


class SkillsPanel(QDialog):
    """Dark-themed skill management panel."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Skills")
        self.resize(700, 500)
        self.library = get_library()
        self._build_ui()
        self.refresh_list()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search skills...")
        self.search_bar.textChanged.connect(self.refresh_list)
        layout.addWidget(self.search_bar)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        buttons = QHBoxLayout()
        run_button = QPushButton("Run")
        run_button.clicked.connect(self.run_selected_skill)
        edit_button = QPushButton("Edit")
        edit_button.clicked.connect(self.edit_selected_skill)
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(self.delete_selected_skill)
        export_button = QPushButton("Export")
        export_button.clicked.connect(self.export_selected_skill)
        learn_button = QPushButton("Learn from Last Session")
        learn_button.clicked.connect(self.learn_from_session)
        buttons.addWidget(run_button)
        buttons.addWidget(edit_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(export_button)
        buttons.addWidget(learn_button)
        layout.addLayout(buttons)

    def refresh_list(self) -> None:
        filter_text = self.search_bar.text().lower()
        self.list_widget.clear()
        for skill in self.library.list_skills():
            if filter_text and filter_text not in skill.name.lower() and filter_text not in " ".join(skill.trigger_phrases).lower():
                continue
            item = QListWidgetItem(f"{skill.name} — {skill.description}")
            item.setData(Qt.ItemDataRole.UserRole, skill.name)
            self.list_widget.addItem(item)

    def _selected_skill(self) -> Skill | None:
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.information(self, "Skills", "Select a skill first.")
            return None
        name = item.data(Qt.ItemDataRole.UserRole)
        return self.library.get_skill(name)

    def run_selected_skill(self) -> None:
        skill = self._selected_skill()
        if not skill:
            return
        result = skill_executor.run_skill(skill.name)
        QMessageBox.information(self, "Skill Run", result["summary"])

    def edit_selected_skill(self) -> None:
        skill = self._selected_skill()
        if not skill:
            return
        dialog = QTextEdit()
        dialog.setPlainText("\n".join(skill.steps))
        dialog.setWindowTitle(f"Edit {skill.name}")
        dialog.resize(400, 300)
        temp = QDialog(self)
        temp.setWindowTitle(f"Edit {skill.name}")
        layout = QVBoxLayout(temp)
        layout.addWidget(QLabel("One instruction per line:"))
        layout.addWidget(dialog)
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(temp.accept)
        layout.addWidget(save_btn)
        if temp.exec():
            skill.steps = [line.strip() for line in dialog.toPlainText().splitlines() if line.strip()]
            self.library.add_skill(skill)
            QMessageBox.information(self, "Skills", "Skill updated.")

    def delete_selected_skill(self) -> None:
        skill = self._selected_skill()
        if not skill:
            return
        confirm = QMessageBox.question(
            self,
            "Delete Skill",
            f"Delete skill '{skill.name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.library.delete_skill(skill.name)
            self.refresh_list()

    def export_selected_skill(self) -> None:
        skill = self._selected_skill()
        if not skill:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Skill", f"{skill.name}.json", "JSON Files (*.json)")
        if path:
            Path(path).write_text(json.dumps(skill.to_dict(), indent=2), encoding="utf-8")
            QMessageBox.information(self, "Skills", f"Skill exported to {path}.")

    def learn_from_session(self) -> None:
        history = astra_db.get_chat_history(limit=20)
        log = [{"role": entry["role"], "message": entry["text"] if "text" in entry else entry["message"]} for entry in history]
        skill = skill_trainer.record_new_skill(log)
        if skill:
            QMessageBox.information(self, "Skills", f"Captured new skill: {skill.name}")
            self.refresh_list()
        else:
            QMessageBox.information(self, "Skills", "No reusable workflow detected.")


__all__ = ["SkillsPanel"]
