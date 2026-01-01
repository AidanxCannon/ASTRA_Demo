"""PyQt6 dashboard for monitoring innovation projects."""

from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
)

from core.innovation_supervisor import InnovationSupervisor
from data import setup as data_setup

data_setup.ensure_directories()

ROOT_DIR = Path(__file__).resolve().parents[1]
LAB_DIR = ROOT_DIR / "astra_lab"
LOG_PATH = ROOT_DIR / "data" / "logs" / "innovation_engine.log"


class InnovationDashboard(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Innovation Dashboard")
        self.resize(900, 600)
        self.supervisor = InnovationSupervisor()
        self._build_ui()
        self.load_projects()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.projects_list = QListWidget()
        project_tab = QVBoxLayout()
        project_tab.addWidget(self.projects_list)
        self.projects_list.currentItemChanged.connect(lambda *_: self.display_report())
        buttons = QHBoxLayout()
        self.approve_button = QPushButton("Approve")
        self.approve_button.clicked.connect(self.approve_selection)
        self.reject_button = QPushButton("Reject")
        self.reject_button.clicked.connect(self.reject_selection)
        buttons.addWidget(self.approve_button)
        buttons.addWidget(self.reject_button)
        project_tab.addLayout(buttons)
        project_widget = QDialog()
        project_widget.setLayout(project_tab)
        self.tabs.addTab(project_widget, "Active Proposals")

        self.review_view = QTextEdit()
        self.review_view.setReadOnly(True)
        review_widget = QDialog()
        review_layout = QVBoxLayout(review_widget)
        review_layout.addWidget(self.review_view)
        self.tabs.addTab(review_widget, "Review Summary")

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        log_widget = QDialog()
        log_layout = QVBoxLayout(log_widget)
        log_layout.addWidget(self.log_view)
        self.tabs.addTab(log_widget, "Innovation Log")

        self.refresh_logs()

    def load_projects(self) -> None:
        self.projects_list.clear()
        projects_dir = LAB_DIR / "projects"
        for project in sorted(projects_dir.iterdir()):
            if project.is_dir():
                item = QListWidgetItem(project.name)
                item.setData(0x0100, str(project))
                self.projects_list.addItem(item)
        self.display_report()

    def selected_project(self) -> Path | None:
        item = self.projects_list.currentItem()
        if not item:
            return None
        return Path(item.data(0x0100))

    def approve_selection(self) -> None:
        project = self.selected_project()
        if not project:
            return
        self.supervisor.approve_project(project)
        self.refresh_logs()
        self.load_projects()

    def reject_selection(self) -> None:
        project = self.selected_project()
        if not project:
            return
        self.supervisor.reject_project(project)
        self.refresh_logs()
        self.load_projects()

    def refresh_logs(self) -> None:
        if LOG_PATH.exists():
            self.log_view.setPlainText(LOG_PATH.read_text(encoding="utf-8"))
        else:
            self.log_view.setPlainText("No innovation activity yet.")

    def display_report(self) -> None:
        project = self.selected_project()
        if not project:
            self.review_view.setPlainText("Select a project to see its report.")
            return
        report = ROOT_DIR / "astra_lab" / "reports" / f"{project.name}_review.json"
        if report.exists():
            self.review_view.setPlainText(report.read_text(encoding="utf-8"))
        else:
            self.review_view.setPlainText("No review report generated yet.")


__all__ = ["InnovationDashboard"]
