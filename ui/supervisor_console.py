"""Supervisor console for approving or rejecting ASTRA actions."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QFormLayout,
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

from core import audit_logger, clarifier, policy, runtime_control, state_bus
from ui.astra_app_style import THEME_QSS

ROOT_DIR = Path(__file__).resolve().parents[1]
PLAN_DIR = ROOT_DIR / "data" / "plans"


class SupervisorConsole(QMainWindow):
    """Interactive console that surfaces goals, actions, diffs, and approvals."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ASTRA Supervisor Console")
        self.resize(1150, 750)
        self._build_ui()
        self.setStyleSheet(THEME_QSS)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self.refresh_state)
        self._timer.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        header = QLabel(policy.greet_creator())
        header.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(header)

        task_row = QHBoxLayout()
        task_row.addWidget(QLabel("Task ID:"))
        self.task_input = QLineEdit("default")
        task_row.addWidget(self.task_input)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_state)
        task_row.addWidget(self.refresh_button)
        layout.addLayout(task_row)

        form = QFormLayout()
        self.goal_value = QLabel("—")
        self.step_value = QLabel("—")
        self.state_value = QLabel("running")
        form.addRow("Goal:", self.goal_value)
        form.addRow("Current step:", self.step_value)
        form.addRow("State:", self.state_value)
        layout.addLayout(form)

        layout.addWidget(QLabel("Proposed Actions Awaiting Approval"))
        self.actions_list = QListWidget()
        layout.addWidget(self.actions_list)

        layout.addWidget(QLabel("Diff Preview (astra_lab)"))
        self.diff_view = QTextEdit()
        self.diff_view.setReadOnly(True)
        layout.addWidget(self.diff_view)

        button_row = QHBoxLayout()
        self.approve_button = QPushButton("Approve")
        self.approve_button.clicked.connect(self.handle_approve)
        self.reject_button = QPushButton("Reject")
        self.reject_button.clicked.connect(self.handle_reject)
        self.clarify_button = QPushButton("Ask Clarifying Questions")
        self.clarify_button.clicked.connect(self.handle_clarify)
        self.new_plan_button = QPushButton("Request New Plan")
        self.new_plan_button.clicked.connect(self.handle_new_plan)
        button_row.addWidget(self.approve_button)
        button_row.addWidget(self.reject_button)
        button_row.addWidget(self.clarify_button)
        button_row.addWidget(self.new_plan_button)
        layout.addLayout(button_row)

    # ----------------------------------------------------------------- Refresh --
    def refresh_state(self) -> None:
        task_id = self.current_task_id()
        status = runtime_control.get_status(task_id)
        self.goal_value.setText(status.get("goal") or "—")
        self.step_value.setText(status.get("current_step") or "—")
        self.state_value.setText(status.get("state", "running"))
        self._load_actions(task_id)
        self._load_diff()

    def _load_actions(self, task_id: str) -> None:
        self.actions_list.clear()
        plan_path = PLAN_DIR / f"{task_id}.json"
        actions: list[str] = []
        if plan_path.exists():
            try:
                payload = json.loads(plan_path.read_text(encoding="utf-8"))
                if isinstance(payload, dict):
                    actions = [str(item) for item in payload.get("proposed_actions", [])]
            except json.JSONDecodeError:
                actions = []
        else:
            legacy_path = PLAN_DIR / f"{task_id}.txt"
            if legacy_path.exists():
                actions = [line.strip() for line in legacy_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not actions:
            instructions = runtime_control.get_status(task_id).get("instructions", [])
            actions = [instr["text"] for instr in instructions] if instructions else []
        if not actions:
            QListWidgetItem("No pending actions.", self.actions_list)
            return
        for action in actions:
            QListWidgetItem(action, self.actions_list)

    def _load_diff(self) -> None:
        git = shutil.which("git")
        if not git:
            self.diff_view.setPlainText("Git not available for diff previews.")
            return
        try:
            diff = subprocess.run(
                [git, "-C", str(ROOT_DIR), "diff", "--", "astra_lab"],
                check=False,
                capture_output=True,
                text=True,
            )
        except OSError as exc:
            self.diff_view.setPlainText(f"Unable to run git diff: {exc}")
            return
        self.diff_view.setPlainText(diff.stdout or "No pending diffs under astra_lab.")

    # ------------------------------------------------------------------ Helpers --
    def current_task_id(self) -> str:
        return self.task_input.text().strip() or "default"

    def _selected_action(self) -> str | None:
        item = self.actions_list.currentItem()
        return item.text() if item else None

    def _emit_status_event(self, task_id: str, event: str, details: str | None = None) -> None:
        payload = {"task_id": task_id, "event": event}
        if details:
            payload["details"] = details
        state_bus.publish("status", payload)

    # ------------------------------------------------------------------- Actions --
    def handle_approve(self) -> None:
        task_id = self.current_task_id()
        action = self._selected_action()
        payload = {"task_id": task_id, "action": action}
        audit_logger.log_approval_granted(payload)
        self._emit_status_event(task_id, "approved", action)
        QMessageBox.information(self, "Approval", "Action approved.")

    def handle_reject(self) -> None:
        task_id = self.current_task_id()
        action = self._selected_action()
        payload = {"task_id": task_id, "action": action}
        audit_logger.log_approval_denied(payload)
        self._emit_status_event(task_id, "rejected", action)
        QMessageBox.warning(self, "Rejection", "Action rejected.")

    def handle_clarify(self) -> None:
        task_id = self.current_task_id()
        goal = self.goal_value.text()
        questions = clarifier.build_clarifying_questions(goal)
        QMessageBox.information(
            self,
            "Clarifying Questions",
            "\n".join(f"- {q}" for q in questions),
        )
        audit_logger.append("clarification_requested", {"task_id": task_id, "questions": questions})
        self._emit_status_event(task_id, "clarification_requested")

    def handle_new_plan(self) -> None:
        task_id = self.current_task_id()
        payload = {"task_id": task_id, "reason": "Supervisor requested new plan"}
        audit_logger.log_plan_created(payload)
        self._emit_status_event(task_id, "plan_refresh_requested")
        QMessageBox.information(self, "Plan Request", "Requested a new plan from planning team.")


def launch() -> None:
    app = QApplication(sys.argv)
    window = SupervisorConsole()
    window.show()
    app.exec()


__all__ = ["SupervisorConsole", "launch"]
