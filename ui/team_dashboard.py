"""Team Dashboard showing agent collaboration status."""

from __future__ import annotations

import json
from pathlib import Path

import psutil  # type: ignore
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from core.agent_manager import AGENT_MANAGER
from core.network_bus import get_channel_history
from core.deployment_engine import DEPLOYMENT_ENGINE
from core.deployment_supervisor import DEPLOYMENT_SUPERVISOR


class TeamDashboard(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Team Dashboard")
        self.resize(1000, 600)
        self._build_ui()
        self._start_timers()

    def _build_ui(self) -> None:
        layout = QGridLayout(self)

        self.agent_table = QTableWidget(0, 3)
        self.agent_table.setHorizontalHeaderLabels(["Agent ID", "Role", "Status"])
        layout.addWidget(QLabel("Active Agents"), 0, 0)
        layout.addWidget(self.agent_table, 1, 0)

        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)
        layout.addWidget(QLabel("Inter-Agent Chat"), 0, 1)
        layout.addWidget(self.chat_log, 1, 1)

        self.resource_label = QLabel()
        self.resource_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(QLabel("Resource Usage"), 2, 0)
        layout.addWidget(self.resource_label, 3, 0)

        control_layout = QVBoxLayout()
        self.build_button = QPushButton("Build")
        self.build_button.clicked.connect(self.build_artifact)
        self.deploy_button = QPushButton("Deploy")
        self.deploy_button.clicked.connect(lambda: self.deploy_target("local"))
        self.rollback_button = QPushButton("Rollback")
        self.rollback_button.clicked.connect(lambda: DEPLOYMENT_ENGINE.rollback())
        control_layout.addWidget(self.build_button)
        control_layout.addWidget(self.deploy_button)
        control_layout.addWidget(self.rollback_button)
        layout.addLayout(control_layout, 2, 1)

    def _start_timers(self) -> None:
        timer = QTimer(self)
        timer.timeout.connect(self.refresh)
        timer.start(2000)
        self._timer = timer

    def refresh(self) -> None:
        self._refresh_agents()
        self._refresh_chat()
        self._refresh_resources()

    def _refresh_agents(self) -> None:
        reports = AGENT_MANAGER.collect_reports()
        self.agent_table.setRowCount(len(reports))
        for row, (agent_id, status) in enumerate(reports.items()):
            role = agent_id.split("-")[0]
            self.agent_table.setItem(row, 0, QTableWidgetItem(agent_id))
            self.agent_table.setItem(row, 1, QTableWidgetItem(role))
            self.agent_table.setItem(row, 2, QTableWidgetItem(status))

    def _refresh_chat(self) -> None:
        logs = get_channel_history("status", limit=20)
        lines = [json.dumps(entry, ensure_ascii=False) for entry in logs]
        self.chat_log.setPlainText("\n".join(lines))

    def _refresh_resources(self) -> None:
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        self.resource_label.setText(f"CPU: {cpu:.1f}%\nRAM: {ram:.1f}%")

    def build_artifact(self) -> None:
        project = Path("astra_lab/dashboard_demo")
        project.mkdir(parents=True, exist_ok=True)
        DEPLOYMENT_ENGINE.prepare_environment(project)
        result = DEPLOYMENT_ENGINE.build_artifacts("zip")
        self.chat_log.append(f"Built artifact: {result}")

    def deploy_target(self, target: str) -> None:
        DEPLOYMENT_SUPERVISOR.process_plan(target)


__all__ = ["TeamDashboard"]
