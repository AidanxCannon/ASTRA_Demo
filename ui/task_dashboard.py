from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QHBoxLayout,
    QPushButton,
    QProgressBar,
    QTextEdit,
    QFrame,
)


class TaskDashboard(QWidget):
    interrupt_requested = pyqtSignal(str)
    resume_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        # Left: task list
        left = QVBoxLayout()
        title = QLabel("Tasks")
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        left.addWidget(title)
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_selection)
        left.addWidget(self.list_widget, 1)

        button_row = QHBoxLayout()
        self.interrupt_button = QPushButton("Interrupt")
        self.interrupt_button.clicked.connect(self._emit_interrupt)
        self.interrupt_button.setEnabled(False)
        self.resume_button = QPushButton("Resume")
        self.resume_button.clicked.connect(self._emit_resume)
        self.resume_button.setEnabled(False)
        button_row.addWidget(self.interrupt_button)
        button_row.addWidget(self.resume_button)
        left.addLayout(button_row)

        root.addLayout(left, 1)

        # Right: details
        self.detail_frame = QFrame()
        detail_layout = QVBoxLayout(self.detail_frame)
        detail_layout.setSpacing(8)
        self.detail_title = QLabel("Select a task to view details")
        self.detail_title.setStyleSheet("font-size: 18px; font-weight: 500;")
        detail_layout.addWidget(self.detail_title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        detail_layout.addWidget(self.progress_bar)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("Logs will appear here…")
        detail_layout.addWidget(self.log_view, 1)

        self.artifact_view = QTextEdit()
        self.artifact_view.setReadOnly(True)
        self.artifact_view.setPlaceholderText("Artifacts…")
        detail_layout.addWidget(self.artifact_view)

        self.checkpoints_view = QTextEdit()
        self.checkpoints_view.setReadOnly(True)
        self.checkpoints_view.setPlaceholderText("Checkpoints…")
        detail_layout.addWidget(self.checkpoints_view)

        self.report_view = QTextEdit()
        self.report_view.setReadOnly(True)
        self.report_view.setPlaceholderText("What happened?")
        detail_layout.addWidget(self.report_view, 1)

        root.addWidget(self.detail_frame, 2)

        self._tasks: dict[str, dict] = {}
        self._selected_task: str | None = None

    # ------------------------------------------------------------------
    def register_task(self, task_id: str, metadata: dict) -> None:
        self._tasks[task_id] = {
            "metadata": metadata,
            "logs": [],
            "artifacts": [],
            "checkpoints": [],
            "report": "",
            "progress": 0,
        }
        item = QListWidgetItem(f"{metadata.get('kind')} – {metadata.get('description')}")
        item.setData(Qt.ItemDataRole.UserRole, task_id)
        self.list_widget.addItem(item)

    def update_progress(self, task_id: str, percent: int) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["progress"] = percent
        if self._selected_task == task_id:
            self.progress_bar.setValue(percent)

    def append_log(self, task_id: str, line: str) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["logs"].append(line)
        if self._selected_task == task_id:
            self.log_view.append(line)

    def set_artifacts(self, task_id: str, artifacts: list[str]) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["artifacts"] = artifacts
        if self._selected_task == task_id:
            self.artifact_view.setPlainText("\n".join(artifacts))

    def set_checkpoints(self, task_id: str, checkpoints: list[str]) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["checkpoints"] = checkpoints
        if self._selected_task == task_id:
            self.checkpoints_view.setPlainText("\n".join(checkpoints))

    def set_report(self, task_id: str, report: str) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["report"] = report
        if self._selected_task == task_id:
            self.report_view.setPlainText(report)

    def mark_status(self, task_id: str, status: str) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task["metadata"]["status"] = status
        if self._selected_task == task_id:
            self.detail_title.setText(f"{task['metadata'].get('kind')} – {status}")

    # ------------------------------------------------------------------
    def _on_selection(self, current: QListWidgetItem) -> None:
        if not current:
            self._selected_task = None
            self.interrupt_button.setEnabled(False)
            self.resume_button.setEnabled(False)
            self.detail_title.setText("Select a task to view details")
            self.log_view.clear()
            self.artifact_view.clear()
            self.checkpoints_view.clear()
            self.report_view.clear()
            self.progress_bar.setValue(0)
            return
        task_id = current.data(Qt.ItemDataRole.UserRole)
        self._selected_task = task_id
        task = self._tasks.get(task_id, {})
        meta = task.get("metadata", {})
        self.detail_title.setText(f"{meta.get('kind')} – {meta.get('status', 'running')}")
        self.progress_bar.setValue(task.get("progress", 0))
        self.log_view.setPlainText("\n".join(task.get("logs", [])))
        self.artifact_view.setPlainText("\n".join(task.get("artifacts", [])))
        self.checkpoints_view.setPlainText("\n".join(task.get("checkpoints", [])))
        self.report_view.setPlainText(task.get("report", ""))
        self.interrupt_button.setEnabled(meta.get("allow_interrupt", False))
        self.resume_button.setEnabled(meta.get("allow_resume", False))

    def _emit_interrupt(self) -> None:
        if self._selected_task:
            self.interrupt_requested.emit(self._selected_task)

    def _emit_resume(self) -> None:
        if self._selected_task:
            self.resume_requested.emit(self._selected_task)
