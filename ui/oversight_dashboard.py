"""PyQt6 dashboard for supervising ASTRA in real time."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QGroupBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core import audit_logger, policy, runtime_control, state_bus
from ui.approval_queue import ApprovalQueue
from ui.astra_app_style import THEME_QSS


class OversightDashboard(QMainWindow):
    """Supervisor-facing dashboard with live trace, audit, and controls."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Oversight Dashboard")
        self.resize(1200, 800)
        self._build_ui()
        self.setStyleSheet(THEME_QSS)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self.refresh_views)
        self._timer.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        banner = QLabel(policy.greet_creator())
        banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        banner.setProperty("class", "banner")
        layout.addWidget(banner)

        task_row = QHBoxLayout()
        task_row.addWidget(QLabel("Task ID:"))
        self.task_input = QLineEdit("default")
        task_row.addWidget(self.task_input)
        layout.addLayout(task_row)

        grid = QGridLayout()
        layout.addLayout(grid)

        # Thought Stream panel
        thought_box = QGroupBox("Thought Stream")
        thought_layout = QVBoxLayout(thought_box)
        self.thought_view = QTextEdit()
        self.thought_view.setReadOnly(True)
        thought_layout.addWidget(self.thought_view)
        grid.addWidget(thought_box, 0, 0)

        # Actions & Results
        action_box = QGroupBox("Actions & Results")
        action_layout = QVBoxLayout(action_box)
        self.actions_list = QListWidget()
        action_layout.addWidget(self.actions_list)
        grid.addWidget(action_box, 0, 1)

        # Audit Log
        audit_box = QGroupBox("Audit Log")
        audit_layout = QVBoxLayout(audit_box)
        self.audit_view = QTextEdit()
        self.audit_view.setReadOnly(True)
        audit_layout.addWidget(self.audit_view)
        self.verify_button = QPushButton("Verify Chain")
        self.verify_button.clicked.connect(self.verify_audit_chain)
        audit_layout.addWidget(self.verify_button)
        grid.addWidget(audit_box, 1, 0)

        # Controls panel
        control_box = QGroupBox("Controls")
        control_layout = QVBoxLayout(control_box)
        button_row = QHBoxLayout()
        self.pause_button = QPushButton("Pause")
        self.pause_button.clicked.connect(self.handle_pause)
        self.resume_button = QPushButton("Resume")
        self.resume_button.clicked.connect(self.handle_resume)
        button_row.addWidget(self.pause_button)
        button_row.addWidget(self.resume_button)
        control_layout.addLayout(button_row)

        instruction_row = QHBoxLayout()
        self.instruction_input = QLineEdit()
        self.instruction_input.setPlaceholderText("Inject next instruction…")
        instruction_row.addWidget(self.instruction_input)
        self.inject_button = QPushButton("Inject")
        self.inject_button.clicked.connect(self.handle_inject_instruction)
        instruction_row.addWidget(self.inject_button)
        control_layout.addLayout(instruction_row)

        second_row = QHBoxLayout()
        self.rollback_button = QPushButton("Rollback 1 step")
        self.rollback_button.clicked.connect(self.handle_rollback)
        second_row.addWidget(self.rollback_button)
        control_layout.addLayout(second_row)

        grid.addWidget(control_box, 1, 1)

        queue_box = QGroupBox("Approval Queue")
        queue_layout = QVBoxLayout(queue_box)
        self.approval_queue = ApprovalQueue(self)
        queue_layout.addWidget(self.approval_queue)
        grid.addWidget(queue_box, 2, 0, 1, 2)

    # --- Helpers -----------------------------------------------------------------
    def current_task_id(self) -> str:
        task_id = self.task_input.text().strip()
        return task_id or "default"

    def refresh_views(self) -> None:
        task_id = self.current_task_id()
        self._refresh_thoughts(task_id)
        self._refresh_actions(task_id)
        self._refresh_audit()
        self.approval_queue.refresh()

    def _refresh_thoughts(self, task_id: str) -> None:
        entries = state_bus.get_buffer("trace")
        thought_lines = []
        for entry in entries:
            payload = entry["data"]
            if payload.get("task_id") != task_id:
                continue
            if payload.get("type") != "thought":
                continue
            thought_lines.append(f"[{payload['timestamp']}] {payload['text']}")
        self.thought_view.setPlainText("\n".join(thought_lines[-100:]))

    def _refresh_actions(self, task_id: str) -> None:
        trace_entries = state_bus.get_buffer("trace")
        status_entries = state_bus.get_buffer("status")
        self.actions_list.clear()
        for entry in trace_entries:
            payload = entry["data"]
            if payload.get("task_id") != task_id:
                continue
            if payload.get("type") in {"action", "observation", "decision"}:
                text = f"{payload['timestamp']} [{payload['type']}]: {payload['text']}"
                QListWidgetItem(text, self.actions_list)
        for entry in status_entries:
            payload = entry["data"]
            if payload.get("task_id") != task_id:
                continue
            summary = f"{payload.get('last_updated','')} [status] {payload.get('state','running')}"
            QListWidgetItem(summary, self.actions_list)
        self.actions_list.scrollToBottom()

    def _refresh_audit(self) -> None:
        audit_entries = state_bus.get_buffer("audit")
        lines = [
            f"{entry['data']['timestamp']} - {entry['data']['event_type']}: {entry['data']['payload']}"
            for entry in audit_entries
        ]
        self.audit_view.setPlainText("\n".join(lines[-300:]))

    # --- Actions -----------------------------------------------------------------
    def handle_pause(self) -> None:
        runtime_control.pause(self.current_task_id())

    def handle_resume(self) -> None:
        runtime_control.resume(self.current_task_id())

    def handle_inject_instruction(self) -> None:
        text = self.instruction_input.text().strip()
        if not text:
            QMessageBox.information(self, "Instruction", "Enter an instruction to inject.")
            return
        runtime_control.inject_instruction(self.current_task_id(), text)
        self.instruction_input.clear()

    def handle_rollback(self) -> None:
        result = runtime_control.rollback_step(self.current_task_id(), 1)
        status = result["result"]["status"]
        QMessageBox.information(self, "Rollback", f"Rollback result: {status}")

    def verify_audit_chain(self) -> None:
        ok = audit_logger.verify_chain()
        if ok:
            QMessageBox.information(self, "Audit Chain", "Audit log integrity verified.")
        else:
            QMessageBox.warning(self, "Audit Chain", "Audit log is corrupted or incomplete!")


def launch() -> None:
    app = QApplication(sys.argv)
    window = OversightDashboard()
    window.show()
    app.exec()


__all__ = ["OversightDashboard", "launch"]
