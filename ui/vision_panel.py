"""Vision analysis panel for UI/console capture."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)

from core import worker_pool
from core.vision_pipeline import analyze_ui_and_console, capture_screen


class VisionPanel(QDialog):
    """Capture screenshots, OCR them, and forward suggestions back to ASTRA."""

    suggestions_ready = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Vision Analysis")
        self.resize(640, 520)
        self.image_path: str | None = None
        self.ocr_view = QTextEdit()
        self.ocr_view.setReadOnly(True)
        self.suggestions_view = QTextEdit()
        self.suggestions_view.setReadOnly(True)

        capture_btn = QPushButton("Capture Screen")
        capture_btn.clicked.connect(self._capture)
        send_btn = QPushButton("Send to ASTRA")
        send_btn.clicked.connect(self._send_suggestions)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("OCR Preview"))
        layout.addWidget(self.ocr_view)
        layout.addWidget(QLabel("Suggestions"))
        layout.addWidget(self.suggestions_view)

        btn_row = QHBoxLayout()
        btn_row.addWidget(capture_btn)
        btn_row.addWidget(send_btn)
        layout.addLayout(btn_row)

    def _capture(self) -> None:
        future = worker_pool.run_io(self._capture_and_analyze)
        future.add_done_callback(lambda fut: self._apply_analysis(fut.result()))

    def _capture_and_analyze(self) -> dict:
        path = capture_screen("vision")
        analysis = analyze_ui_and_console(path)
        return analysis

    def _apply_analysis(self, data: dict) -> None:
        self.image_path = data.get("image_path")
        self.ocr_view.setPlainText(data.get("ocr_preview", ""))
        self.suggestions_view.setPlainText("\n\n".join(data.get("suggestions", [])) or "No suggestions.")

    def _send_suggestions(self) -> None:
        content = self.suggestions_view.toPlainText().strip()
        if not content:
            QMessageBox.information(self, "Vision", "No suggestions to send.")
            return
        self.suggestions_ready.emit(content)
        QMessageBox.information(self, "Vision", "Suggestions queued in chat.")
