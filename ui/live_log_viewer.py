"""PyQt6 utility for tailing ASTRA logs with search and export."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.trace import get_live_stream
from ui.astra_app_style import THEME_QSS

ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT_DIR / "data" / "logs"
AUDIT_LOG = LOG_DIR / "audit" / "audit.log"
SYSTEM_LOG = LOG_DIR / "system.log"
AGENT_LOG = LOG_DIR / "agents.log"
DEPLOYMENT_LOG = LOG_DIR / "deployments.log"


class LiveLogViewer(QMainWindow):
    """Multi-tab log viewer with search, export, and auto-scroll."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Live Log Viewer")
        self.resize(1100, 720)
        self._text_edits: dict[str, QTextEdit] = {}
        self._build_ui()
        self.setStyleSheet(THEME_QSS)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self.refresh_logs)
        self._timer.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Task ID:"))
        self.task_input = QLineEdit("default")
        controls.addWidget(self.task_input)
        self.auto_scroll_box = QCheckBox("Auto-scroll (tail -f)")
        self.auto_scroll_box.setChecked(True)
        controls.addWidget(self.auto_scroll_box)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search…")
        controls.addWidget(self.search_input)
        self.search_button = QPushButton("Highlight")
        self.search_button.clicked.connect(self.highlight_search)
        controls.addWidget(self.search_button)
        self.export_button = QPushButton("Export View")
        self.export_button.clicked.connect(self.export_current_view)
        controls.addWidget(self.export_button)
        layout.addLayout(controls)

        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        self._add_tab("Trace")
        self._add_tab("Audit")
        self._add_tab("System")
        self._add_tab("Agents")
        self._add_tab("Deployments")

    def _add_tab(self, name: str) -> None:
        widget = QWidget()
        tab_layout = QVBoxLayout(widget)
        view = QTextEdit()
        view.setReadOnly(True)
        tab_layout.addWidget(view)
        self.tab_widget.addTab(widget, name)
        self._text_edits[name] = view

    # ------------------------------------------------------------------ Refresh --
    def refresh_logs(self) -> None:
        self._update_trace()
        self._update_file_tab("Audit", AUDIT_LOG)
        self._update_file_tab("System", SYSTEM_LOG)
        self._update_file_tab("Agents", AGENT_LOG)
        self._update_file_tab("Deployments", DEPLOYMENT_LOG)

    def _update_trace(self) -> None:
        task_id = self.task_input.text().strip() or "default"
        stream = get_live_stream(task_id, tail=500)
        lines = [
            f"{entry['timestamp']} [{entry['type']} #{entry.get('step_id','-')}]: {entry['text']}"
            for entry in stream
        ]
        self._set_text("Trace", "\n".join(lines))

    def _update_file_tab(self, tab: str, path: Path) -> None:
        if not path.exists():
            content = f"No {tab.lower()} log entries yet."
        else:
            try:
                content = path.read_text(encoding="utf-8")
            except OSError as exc:
                content = f"Unable to read log: {exc}"
        self._set_text(tab, content)

    def _set_text(self, tab: str, text: str) -> None:
        view = self._text_edits.get(tab)
        if not view:
            return
        view.setPlainText(text)
        if self.auto_scroll_box.isChecked():
            scrollbar = view.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())

    # ----------------------------------------------------------------- Actions --
    def highlight_search(self) -> None:
        query = self.search_input.text().strip()
        tab_name = self.tab_widget.tabText(self.tab_widget.currentIndex())
        view = self._text_edits.get(tab_name)
        if not view:
            return
        document = view.document()
        cursor = QTextCursor(document)
        default_format = QTextCharFormat()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.setCharFormat(default_format)
        if not query:
            return
        highlight_format = QTextCharFormat()
        highlight_format.setBackground(QColor("#44475a"))
        position = 0
        while True:
            cursor = document.find(query, position)
            if cursor.isNull():
                break
            cursor.mergeCharFormat(highlight_format)
            position = cursor.position()

    def export_current_view(self) -> None:
        tab_name = self.tab_widget.tabText(self.tab_widget.currentIndex())
        view = self._text_edits.get(tab_name)
        if not view:
            return
        content = view.toPlainText()
        suggested = f"{tab_name.lower()}_log.txt"
        file_path, _ = QFileDialog.getSaveFileName(self, "Export Log", suggested, "Text (*.txt);;JSONL (*.jsonl)")
        if not file_path:
            return
        try:
            Path(file_path).write_text(content, encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "Export Failed", f"Could not export log: {exc}")


def launch() -> None:
    app = QApplication(sys.argv)
    viewer = LiveLogViewer()
    viewer.show()
    app.exec()


__all__ = ["LiveLogViewer", "launch"]
