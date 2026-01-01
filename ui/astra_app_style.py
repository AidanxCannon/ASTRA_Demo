"""Modernized themes for the ASTRA desktop interface."""

from __future__ import annotations

from pathlib import Path

DARK_THEME_QSS = """
QMainWindow {
    background-color: #0E0E10;
    color: #E0E0E6;
    font-family: "Inter", "Segoe UI", sans-serif;
    font-size: 14px;
}

QWidget {
    background-color: transparent;
    color: #E0E0E6;
}

#Sidebar {
    background-color: #141417;
    border-right: 1px solid rgba(255, 255, 255, 0.04);
}

QFrame#SidebarCard {
    background-color: #1C1C1F;
    border-radius: 16px;
    border: 1px solid rgba(255, 255, 255, 0.05);
    padding: 12px;
}

#ConversationArea {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #0F0F12, stop:1 #121217);
    border: none;
}

QScrollArea {
    border: none;
}

QLineEdit, QTextEdit {
    background-color: #1C1C1F;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 8px 12px;
    color: #E0E0E6;
}

QFrame#InputBar {
    background-color: rgba(28, 28, 31, 0.95);
    border: 1px solid rgba(124, 58, 237, 0.4);
    border-radius: 18px;
    padding: 6px 12px;
}

QPushButton {
    background-color: #7C3AED;
    color: #F9F8FF;
    border-radius: 14px;
    padding: 10px 16px;
    border: none;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #9D5CFF;
}

QPushButton:disabled {
    background-color: rgba(124, 58, 237, 0.35);
    color: rgba(255, 255, 255, 0.4);
}

QListWidget {
    border: none;
    background-color: transparent;
}

QListWidget::item {
    color: #E0E0E6;
    padding: 6px 8px;
    border-radius: 8px;
}

QListWidget::item:selected {
    background-color: rgba(124, 58, 237, 0.25);
}

QFrame[role="astra"] {
    background-color: #1F1F23;
    border-radius: 18px;
    padding: 10px 14px;
}

QFrame[role="user"] {
    background-color: #7C3AED;
    border-radius: 18px;
    padding: 10px 14px;
    color: #FFFFFF;
}

QLabel#Timestamp {
    color: rgba(255, 255, 255, 0.45);
    font-size: 11px;
}

QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 8px;
    margin: 4px 4px 4px 0;
}

QScrollBar::handle:vertical {
    border-radius: 4px;
    background: rgba(124, 58, 237, 0.5);
}

QScrollBar::handle:vertical:hover {
    background: rgba(124, 58, 237, 0.9);
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

LIGHT_THEME_QSS = """
QMainWindow {
    background-color: #F3F4F6;
    color: #1E1E26;
    font-family: "Inter", "Segoe UI", sans-serif;
    font-size: 14px;
}

#Sidebar {
    background-color: #FFFFFF;
    border-right: 1px solid rgba(0, 0, 0, 0.05);
}

QFrame#SidebarCard {
    background-color: #FFFFFF;
    border-radius: 16px;
    border: 1px solid rgba(0, 0, 0, 0.05);
    padding: 12px;
}

#ConversationArea {
    background: #FFFFFF;
}

QLineEdit, QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.12);
    border-radius: 12px;
    color: #1E1E26;
}

QFrame#InputBar {
    background-color: #FFFFFF;
    border: 1px solid rgba(124, 58, 237, 0.3);
}

QPushButton {
    background-color: #7C3AED;
    color: #FFFFFF;
}

QFrame[role="astra"] {
    background-color: #F1F1F5;
    color: #1E1E26;
}

QFrame[role="user"] {
    background-color: #7C3AED;
    color: #FFFFFF;
}
"""

THEMES = {
    "dark": DARK_THEME_QSS,
    "light": LIGHT_THEME_QSS,
}

GLOBAL_QSS_PATH = Path(__file__).parent / "global.qss"
GLOBAL_QSS = GLOBAL_QSS_PATH.read_text(encoding="utf-8") if GLOBAL_QSS_PATH.exists() else ""

EXTERNAL_THEME_DIR = Path("data/themes")


def _load_external_theme(name: str) -> str | None:
    path = EXTERNAL_THEME_DIR / f"{name}.qss"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return None


def themed_stylesheet(mode: str = "dark") -> str:
    body = THEMES.get(mode)
    if not body:
        body = _load_external_theme(mode) or THEMES.get("dark", DARK_THEME_QSS)
    return GLOBAL_QSS + "\n" + body


def register_external_theme(name: str, qss: str) -> Path:
    EXTERNAL_THEME_DIR.mkdir(parents=True, exist_ok=True)
    path = EXTERNAL_THEME_DIR / f"{name}.qss"
    path.write_text(qss, encoding="utf-8")
    return path


__all__ = ["themed_stylesheet", "THEMES", "register_external_theme", "EXTERNAL_THEME_DIR"]
