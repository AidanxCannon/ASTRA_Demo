from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QComboBox,
    QSlider,
    QHBoxLayout,
    QPushButton,
    QFrame,
)


class SettingsPanel(QWidget):
    theme_changed = pyqtSignal(str)
    font_size_changed = pyqtSignal(int)
    clear_memory_requested = pyqtSignal()
    export_chats_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.setSpacing(24)

        title = QLabel("Settings")
        title.setStyleSheet("font-size: 26px; font-weight: 600;")
        layout.addWidget(title)

        theme_card = self._card("Appearance")
        theme_layout = theme_card.layout()
        theme_layout.addWidget(QLabel("Theme"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        self.theme_combo.currentTextChanged.connect(self.theme_changed.emit)
        theme_layout.addWidget(self.theme_combo)

        font_row = QHBoxLayout()
        font_row.addWidget(QLabel("Font Size"))
        self.font_slider = QSlider(Qt.Orientation.Horizontal)
        self.font_slider.setRange(12, 20)
        self.font_slider.setValue(14)
        self.font_slider.valueChanged.connect(self.font_size_changed.emit)
        font_row.addWidget(self.font_slider)
        theme_layout.addLayout(font_row)
        layout.addWidget(theme_card)

        memory_card = self._card("Memory & Data")
        memory_layout = memory_card.layout()
        clear_button = QPushButton("Clear Memory")
        clear_button.clicked.connect(self.clear_memory_requested.emit)
        export_button = QPushButton("Export Chats")
        export_button.clicked.connect(self.export_chats_requested.emit)
        memory_layout.addWidget(clear_button)
        memory_layout.addWidget(export_button)
        layout.addWidget(memory_card)

        layout.addStretch(1)

    def _card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("SidebarCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(16, 16, 16, 16)
        box.setSpacing(12)
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 18px; font-weight: 600;")
        box.addWidget(heading)
        return card

    def set_theme_value(self, theme: str) -> None:
        index = self.theme_combo.findText(theme)
        if index >= 0:
            self.theme_combo.setCurrentIndex(index)

    def set_font_value(self, size: int) -> None:
        self.font_slider.setValue(size)
