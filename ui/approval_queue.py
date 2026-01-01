"""Approval queue UI for manual command gating."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core import state_bus


class ApprovalQueue(QWidget):
    """Displays pending approvals with controls."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Time", "Command", "Status", "Approve", "Reject"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        self.pending_rows: dict[str, int] = {}

    def refresh(self) -> None:
        entries = state_bus.get_buffer("approvals", tail=200)
        pending = {}
        for entry in entries:
            payload = entry["data"]
            event = payload.get("event")
            approval_id = payload.get("approval_id")
            if not approval_id:
                continue
            if event == "pending_approval":
                pending[approval_id] = payload
            elif event in {"approval_response", "command_complete"}:
                if approval_id in pending:
                    pending[approval_id]["status"] = payload.get("status", event)
        self._render_rows(list(pending.values()))

    def _render_rows(self, rows: list[dict]) -> None:
        visible = [record for record in rows if record.get("status", "pending") == "pending"]
        self.table.setRowCount(len(visible))
        for row_idx, record in enumerate(visible):
            timestamp = record.get("timestamp", "")
            command = record.get("command", "")
            status = record.get("status", "pending")
            approval_id = record.get("approval_id", "")

            self.table.setItem(row_idx, 0, QTableWidgetItem(timestamp))
            self.table.setItem(row_idx, 1, QTableWidgetItem(command))
            status_item = QTableWidgetItem(status)
            status_item.setData(Qt.ItemDataRole.UserRole, approval_id)
            self.table.setItem(row_idx, 2, status_item)

            approve_btn = QPushButton("Approve")
            approve_btn.clicked.connect(lambda _, aid=approval_id: self._emit_response(aid, True))
            self.table.setCellWidget(row_idx, 3, approve_btn)

            reject_btn = QPushButton("Reject")
            reject_btn.clicked.connect(lambda _, aid=approval_id: self._emit_response(aid, False))
            self.table.setCellWidget(row_idx, 4, reject_btn)

    def _emit_response(self, approval_id: str, approved: bool) -> None:
        if not approval_id:
            return
        state_bus.publish(
            "approvals",
            {
                "event": "ui_decision",
                "approval_id": approval_id,
                "approved": approved,
                "approver": "oversight",
            },
        )


__all__ = ["ApprovalQueue"]
