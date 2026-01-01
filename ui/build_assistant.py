"""Build Assistant UI and scaffold for ASTRA desktop."""

from __future__ import annotations

import os
import shutil
import tempfile
import uuid

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class PromptEditor(QTextEdit):
    image_pasted = pyqtSignal(str)

    def __init__(self, storage_dir: str, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._storage_dir = storage_dir

    def insertFromMimeData(self, source) -> None:  # type: ignore[override]
        if source.hasImage():
            image = source.imageData()
            if isinstance(image, QImage) and not image.isNull():
                filename = f"attachment-{uuid.uuid4().hex}.png"
                path = os.path.join(self._storage_dir, filename)
                if image.save(path, "PNG"):
                    self.image_pasted.emit(path)
                    return
        super().insertFromMimeData(source)


class BuildAssistantView(QWidget):
    run_requested = pyqtSignal(str, object)
    cancel_requested = pyqtSignal()
    approve_requested = pyqtSignal()
    reject_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._temp_dir = tempfile.mkdtemp(prefix="astra-build-")
        self._attachments: list[str] = []
        self.setObjectName("BuildAssistantView")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        header = QLabel("Build Assistant")
        header.setStyleSheet("font-size: 22px; font-weight: 600;")
        root.addWidget(header)

        self.prompt_editor = PromptEditor(self._temp_dir)
        self.prompt_editor.setPlaceholderText(
            "Describe what you want ASTRA to build or modify. Use Ctrl+V to paste screenshots."
        )
        self.prompt_editor.setAcceptRichText(False)
        self.prompt_editor.setFixedHeight(150)
        self.prompt_editor.image_pasted.connect(self.add_attachment)
        self.prompt_editor.setStyleSheet(
            """
            QTextEdit {
                background: #121212;
                border: 1px solid #2a2a31;
                border-radius: 12px;
                color: white;
                padding: 12px;
            }
            QTextEdit:focus {
                border-color: #7C3AED;
            }
            """
        )
        root.addWidget(self.prompt_editor)

        attachments_label = QLabel("Attachments (Ctrl+V to paste images)")
        root.addWidget(attachments_label)

        self.attachment_list = QListWidget()
        self.attachment_list.setFixedHeight(120)
        self.attachment_list.setStyleSheet(
            """
            QListWidget {
                background: #1f1f1f;
                border: 1px solid #2a2a31;
                border-radius: 10px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 6px 8px;
                border-radius: 8px;
                background: #111;
                color: #f5f5f5;
            }
            """
        )
        root.addWidget(self.attachment_list)

        button_row = QHBoxLayout()
        self.run_button = QPushButton("Run")
        self.run_button.setProperty("class", "primary")
        self.run_button.setMinimumHeight(40)
        self.run_button.clicked.connect(self._on_run)
        button_row.addWidget(self.run_button)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setProperty("class", "ghost")
        self.cancel_button.setMinimumHeight(40)
        self.cancel_button.clicked.connect(self.cancel_requested.emit)
        button_row.addWidget(self.cancel_button)

        self.approve_button = QPushButton("Approve & Apply")
        self.approve_button.setProperty("class", "primary")
        self.approve_button.setMinimumHeight(40)
        self.approve_button.setEnabled(False)
        self.approve_button.clicked.connect(self.approve_requested.emit)
        button_row.addWidget(self.approve_button)

        self.reject_button = QPushButton("Reject")
        self.reject_button.setProperty("class", "ghost")
        self.reject_button.setMinimumHeight(40)
        self.reject_button.setEnabled(False)
        self.reject_button.clicked.connect(self.reject_requested.emit)
        button_row.addWidget(self.reject_button)

        button_row.addStretch(1)
        root.addLayout(button_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        plan_panel = QWidget()
        plan_layout = QVBoxLayout(plan_panel)
        plan_layout.setContentsMargins(0, 0, 0, 0)
        plan_layout.setSpacing(8)
        plan_label = QLabel("Proposed Plan")
        plan_label.setStyleSheet("font-weight: 600;")
        plan_layout.addWidget(plan_label)

        self.plan_browser = QTextBrowser()
        self.plan_browser.setReadOnly(True)
        self.plan_browser.setOpenExternalLinks(True)
        self.plan_browser.setStyleSheet(
            """
            QTextBrowser {
                background: #131314;
                border: 1px solid #2d2d34;
                border-radius: 12px;
                padding: 10px;
            }
            """
        )
        plan_layout.addWidget(self.plan_browser, 1)

        diff_label = QLabel("Proposed Diff")
        diff_label.setStyleSheet("font-weight: 600;")
        plan_layout.addWidget(diff_label)

        self.diff_view = QPlainTextEdit()
        self.diff_view.setReadOnly(True)
        self.diff_view.setStyleSheet(
            """
            QPlainTextEdit {
                background: #111118;
                border: 1px solid #2b2b34;
                border-radius: 12px;
                padding: 8px;
                font-family: Consolas, 'Courier New', monospace;
            }
            """
        )
        plan_layout.addWidget(self.diff_view, 1)

        review_label = QLabel("Self-Review Summary")
        review_label.setStyleSheet("font-weight: 600;")
        plan_layout.addWidget(review_label)

        self.review_browser = QTextBrowser()
        self.review_browser.setReadOnly(True)
        self.review_browser.setStyleSheet(
            """
            QTextBrowser {
                background: #0d0d12;
                border: 1px solid #1f1f25;
                border-radius: 12px;
                padding: 10px;
            }
            """
        )
        self.review_browser.setFixedHeight(120)
        plan_layout.addWidget(self.review_browser)

        log_panel = QWidget()
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(8)
        log_label = QLabel("Live Logs")
        log_label.setStyleSheet("font-weight: 600;")
        log_layout.addWidget(log_label)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setStyleSheet(
            """
            QPlainTextEdit {
                background: #0f0f14;
                border: 1px solid #23232c;
                border-radius: 12px;
                padding: 10px;
                font-family: Consolas, 'Courier New', monospace;
            }
            """
        )
        log_layout.addWidget(self.log_view, 1)

        splitter.addWidget(plan_panel)
        splitter.addWidget(log_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

    def add_attachment(self, path: str) -> None:
        if path in self._attachments:
            return
        self._attachments.append(path)
        name = os.path.basename(path)
        item = QListWidgetItem(name)
        item.setToolTip(path)
        self.attachment_list.addItem(item)

    def current_attachments(self) -> list[str]:
        return list(self._attachments)

    def append_log(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    def set_plan_text(self, text: str) -> None:
        self.plan_browser.setPlainText(text)

    def set_diff_text(self, text: str) -> None:
        self.diff_view.setPlainText(text)

    def reset_diff_and_plan(self) -> None:
        self.plan_browser.clear()
        self.diff_view.clear()

    def set_review_text(self, text: str) -> None:
        self.review_browser.setPlainText(text)

    def _on_run(self) -> None:
        prompt = self.prompt_editor.toPlainText().strip()
        if not prompt:
            return
        self.run_requested.emit(prompt, self.current_attachments())

    def cleanup(self) -> None:
        self._attachments.clear()
        self.attachment_list.clear()
        if self._temp_dir and os.path.isdir(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)


class BuildAssistantWindow(QMainWindow):
    closed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA — Build Assistant")
        self.resize(1100, 720)
        self.central = BuildAssistantView()
        self.setCentralWidget(self.central)

    def closeEvent(self, event) -> None:
        self.central.cleanup()
        self.closed.emit()
        super().closeEvent(event)
