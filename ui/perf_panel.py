"""Performance dashboard for monitoring and tuning ASTRA."""

from __future__ import annotations

import psutil
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from core import state_bus
from core.brain import trim_chat_history


class PerformancePanel(QDialog):
    """Shows CPU/RAM usage and exposes throttling controls."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Performance Monitor")
        self.resize(360, 220)
        self.cpu_label = QLabel()
        self.mem_label = QLabel()
        self.ollama_label = QLabel("Ollama CPU: n/a")
        self.throttle_box = QCheckBox("Reduce UI updates")
        self.throttle_box.stateChanged.connect(self._toggle_throttle)
        trim_button = QPushButton("Trim Memory Now")
        trim_button.clicked.connect(self._trim_memory)

        layout = QVBoxLayout(self)
        layout.addWidget(self.cpu_label)
        layout.addWidget(self.mem_label)
        layout.addWidget(self.ollama_label)
        layout.addWidget(self.throttle_box)
        layout.addWidget(trim_button)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._refresh_stats)
        self.timer.start()
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        self.cpu_label.setText(f"CPU Usage: {psutil.cpu_percent():.1f}%")
        mem = psutil.virtual_memory()
        self.mem_label.setText(f"RAM Usage: {mem.percent:.1f}% ({mem.used // (1024**2)} MB)")
        self.ollama_label.setText(f"Ollama CPU: {self._ollama_cpu()}%")

    def _ollama_cpu(self) -> str:
        for proc in psutil.process_iter(["name", "cpu_percent"]):
            try:
                if "ollama" in (proc.info["name"] or "").lower():
                    return f"{proc.cpu_percent():.1f}"
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return "n/a"

    def _toggle_throttle(self) -> None:
        state_bus.set_reduced_updates(self.throttle_box.isChecked())

    def _trim_memory(self) -> None:
        trim_chat_history()
