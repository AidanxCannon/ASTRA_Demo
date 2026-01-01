"""Reusable widget for creator-level settings toggles."""

from __future__ import annotations

from PyQt6.QtWidgets import QCheckBox, QVBoxLayout, QWidget


class SettingsTab(QWidget):
    """Simple container for feature toggles (e.g., self-optimization)."""

    def __init__(self, policy_data: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.policy_data = policy_data
        self.self_opt_box = QCheckBox("Enable Self-Optimization")
        self.self_opt_box.setChecked(policy_data.get("enable_self_optimization", False))
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(self.self_opt_box)
        layout.addStretch()

    def apply(self) -> bool:
        return self.self_opt_box.isChecked()


__all__ = ["SettingsTab"]
