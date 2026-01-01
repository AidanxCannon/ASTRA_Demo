"""PyQt6 panel for adjusting ASTRA's personality traits."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QTextEdit,
    QVBoxLayout,
)

from core.personality import load_profile, save_profile
from core import vision


class PreferencesPanel(QDialog):
    """Interactive controls for ASTRA's personality."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Preferences")
        self.profile = load_profile()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.creativity_slider = self._slider(self.profile.creativity)
        self.humor_slider = self._slider(self.profile.humor)
        self.empathy_slider = self._slider(self.profile.empathy)
        self.formality_slider = self._slider(self.profile.formality)

        form.addRow("Creativity", self.creativity_slider)
        form.addRow("Humor", self.humor_slider)
        form.addRow("Empathy", self.empathy_slider)
        form.addRow("Formality", self.formality_slider)
        layout.addLayout(form)

        self.vision_field = QTextEdit()
        self.vision_field.setPlaceholderText("Describe ASTRA's long-term vision...")
        self.vision_field.setPlainText(self.profile.vision_statement)
        layout.addWidget(QLabel("Vision Statement"))
        layout.addWidget(self.vision_field)

        buttons = QHBoxLayout()
        save_button = QPushButton("Save Preferences")
        save_button.clicked.connect(self.save_preferences)
        buttons.addStretch()
        buttons.addWidget(save_button)
        layout.addLayout(buttons)

    def _slider(self, value: float) -> QSlider:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(0)
        slider.setMaximum(100)
        slider.setValue(int(value * 100))
        return slider

    def save_preferences(self) -> None:
        self.profile.update_trait("creativity", self.creativity_slider.value() / 100)
        self.profile.update_trait("humor", self.humor_slider.value() / 100)
        self.profile.update_trait("empathy", self.empathy_slider.value() / 100)
        self.profile.update_trait("formality", self.formality_slider.value() / 100)
        vision_text = self.vision_field.toPlainText().strip()
        self.profile.update_trait("vision_statement", vision_text)
        vision.set_vision(vision_text)
        save_profile(self.profile)
        self.accept()


__all__ = ["PreferencesPanel"]
