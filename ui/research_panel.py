"""Modern Research Assistant view with responsive cards and safe streaming."""

from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QTextCursor, QTextOption
from PyQt6.QtWidgets import (
    QFileDialog,
    QBoxLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ui.theme import THEME

logger = logging.getLogger(__name__)

LIST_ITEM_STYLE = """
QListWidget::item {
    background: #1E1E24;
    border-radius: 8px;
    padding: 10px;
    margin: 4px 0;
    color: #ECECF1;
}
QListWidget::item:selected {
    background: rgba(124, 58, 237, 0.35);
}
"""


class ResearchQueryInput(QLineEdit):
    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                event.ignore()
                return
        super().keyPressEvent(event)


class ResearchPanel(QWidget):
    run_requested = pyqtSignal(str)
    plan_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ResearchPanel")
        self._busy = False
        self._error_state = False
        self._sources_cache: list[str] = []
        self._quotes_cache: list[str] = []
        self._notes_cache: list[str] = []
        self._latest_payload: dict | None = None

        self.setStyleSheet("")  # rely on global qss

        root = QVBoxLayout(self)
        root.setContentsMargins(THEME.spacing * 2, THEME.spacing * 2, THEME.spacing * 2, THEME.spacing * 2)
        root.setSpacing(int(THEME.spacing * 1.5))

        header = QLabel("Research Assistant")
        header.setProperty("class", "h1")
        root.addWidget(header)

        search_row = QHBoxLayout()
        search_row.setSpacing(THEME.spacing)
        self.query_input = ResearchQueryInput()
        self.query_input.setPlaceholderText("Ask a research question (e.g., 'How to build a Jarvis assistant')")
        self.query_input.returnPressed.connect(self._on_run_clicked)
        search_row.addWidget(self.query_input, 5)

        self.status_badge = QLabel("Idle")
        self.status_badge.setProperty("class", "statusBadge")
        self.status_badge.setProperty("state", "info")
        self.status_badge.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        search_row.addWidget(self.status_badge)

        self.run_button = QPushButton("Run Research")
        self.run_button.setProperty("class", "primary")
        self.run_button.setMinimumHeight(40)
        self.run_button.clicked.connect(self._on_run_clicked)
        search_row.addWidget(self.run_button)
        root.addLayout(search_row)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(THEME.spacing)
        grid.setVerticalSpacing(THEME.spacing)
        self.sources_card, self.sources_list = self._make_panel("Sources")
        self.quotes_card, self.quotes_list = self._make_panel("Quotes <25 words")
        self.notes_card, self.notes_list = self._make_panel("Key Notes")
        grid.addWidget(self.sources_card, 0, 0)
        grid.addWidget(self.quotes_card, 0, 1)
        grid.addWidget(self.notes_card, 0, 2)

        self.summary_card, self.summary_browser, self.recommendations_browser = self._create_summary_section()
        self.summary_card.hide()

        self.content_container = QWidget()
        content_layout = QVBoxLayout(self.content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(THEME.spacing)
        content_layout.addLayout(grid)
        content_layout.addWidget(self.summary_card)

        content_scroll = QScrollArea()
        content_scroll.setWidgetResizable(True)
        content_scroll.setFrameShape(QFrame.Shape.NoFrame)
        content_scroll.setWidget(self.content_container)
        root.addWidget(content_scroll, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.export_button = QPushButton("Export Markdown")
        self.export_button.setProperty("class", "ghost")
        self.export_button.setMinimumHeight(36)
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self._export_markdown)
        footer.addWidget(self.export_button)
        root.addLayout(footer)

        self._update_summary_body_direction()

    def _make_panel(self, title: str) -> tuple[QFrame, QListWidget]:
        card = QFrame()
        card.setProperty("class", "Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(THEME.spacing, THEME.spacing, THEME.spacing, THEME.spacing)
        layout.setSpacing(THEME.spacing)
        label = QLabel(title)
        label.setProperty("class", "h2")
        layout.addWidget(label)

        list_widget = QListWidget()
        list_widget.setWordWrap(True)
        list_widget.setStyleSheet(LIST_ITEM_STYLE)
        list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        list_widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        list_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(list_widget)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return card, list_widget

    def _create_summary_section(self) -> tuple[QFrame, QTextBrowser, QTextBrowser]:
        frame = QFrame()
        frame.setProperty("class", "Card")
        frame.setObjectName("SummaryCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(THEME.spacing, THEME.spacing, THEME.spacing, THEME.spacing)
        layout.setSpacing(THEME.spacing)

        header = QLabel("🧠 AI Summary & Recommendations")
        header.setProperty("class", "h2")
        layout.addWidget(header)

        self.summary_status_label = QLabel("")
        self.summary_status_label.setProperty("class", "summaryStatus")
        self.summary_status_label.hide()
        layout.addWidget(self.summary_status_label)

        self.summary_body_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.summary_body_layout.setSpacing(THEME.spacing)
        summary_card, summary_browser = self._make_summary_subcard("AI Summary")
        rec_card, recommendations_browser = self._make_summary_subcard("Recommendations")
        self.summary_body_layout.addWidget(summary_card, 1)
        self.summary_body_layout.addWidget(rec_card, 1)
        layout.addLayout(self.summary_body_layout)

        plan_row = QHBoxLayout()
        plan_row.addStretch(1)
        self.plan_button = QPushButton("Generate Project Plan")
        self.plan_button.setProperty("class", "primary")
        self.plan_button.setMinimumHeight(36)
        self.plan_button.setEnabled(False)
        self.plan_button.clicked.connect(self._emit_plan_request)
        plan_row.addWidget(self.plan_button)
        layout.addLayout(plan_row)

        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        return frame, summary_browser, recommendations_browser

    def _make_summary_subcard(self, title: str) -> tuple[QFrame, QTextBrowser]:
        card = QFrame()
        card.setProperty("class", "Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(THEME.spacing, THEME.spacing, THEME.spacing, THEME.spacing)
        layout.setSpacing(8)
        label = QLabel(title)
        label.setProperty("class", "h2")
        layout.addWidget(label)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setFrameShape(QFrame.Shape.NoFrame)
        browser.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        browser.setProperty("class", "summaryContent")
        layout.addWidget(browser)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return card, browser

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_summary_body_direction()

    def _update_summary_body_direction(self) -> None:
        if not hasattr(self, "summary_body_layout"):
            return
        direction = QBoxLayout.Direction.LeftToRight if self.width() >= 1200 else QBoxLayout.Direction.TopToBottom
        self.summary_body_layout.setDirection(direction)

    def _on_run_clicked(self) -> None:
        query = self.query_input.text().strip()
        if not query or self._busy:
            return
        self._error_state = False
        self.set_busy(True)
        self._clear_lists()
        self.summary_browser.clear()
        self.recommendations_browser.clear()
        self.summary_status_label.hide()
        self.summary_card.hide()
        self.plan_button.setEnabled(False)
        self._latest_payload = None
        self._update_status_badge("Running…", "running")
        self.run_requested.emit(query)

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.run_button.setEnabled(not busy)
        self.run_button.setText("Running…" if busy else "Run Research")
        self.query_input.setEnabled(not busy)
        if not busy:
            self.query_input.setFocus()

    def handle_progress(self, stage: str, payload) -> None:
        if stage == "status":
            text = str(payload or "Idle")
            state = self._status_state_for_text(text)
            self._update_status_badge(text, state)
        elif stage == "sources":
            self._add_sources(payload)
        elif stage == "quotes":
            self._add_quotes(payload)
        elif stage == "notes":
            self._add_notes(payload)
        elif stage == "summary_status":
            self.set_summary_status(str(payload))
        elif stage == "summary_stream":
            self._append_streamed_summary(str(payload))
        elif stage == "summary":
            self._finalize_summary(payload)
        elif stage == "error":
            self._error_state = True
            self._update_status_badge(f"⚠️ {payload}", "danger")
            self.set_busy(False)
        elif stage == "done":
            if isinstance(payload, dict):
                self._latest_payload = payload
            if not self._error_state and (self._sources_cache or self._quotes_cache or self._notes_cache):
                self._update_status_badge("Completed ✓", "success")
                self.export_button.setEnabled(True)
                self.plan_button.setEnabled(True)
            elif self._error_state:
                self._update_status_badge("⚠️ Research halted.", "danger")
            else:
                self._update_status_badge("No results found. Try another query.", "warn")
            self.set_busy(False)

    @pyqtSlot(str)
    def _append_streamed_summary(self, chunk: str) -> None:
        text = chunk.strip()
        if not text:
            return
        self._ensure_summary_visible()
        self.set_summary_status("Generating AI summary…")
        cursor = self.summary_browser.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(text)
        self.summary_browser.setTextCursor(cursor)
        self.summary_browser.ensureCursorVisible()
        logger.debug("Summary chunk (%d chars)", len(text))

    def _finalize_summary(self, payload: dict) -> None:
        summary = str(payload.get("summary") or "Summary unavailable.")
        recommendations = payload.get("recommendations") or []
        self.summary_browser.setMarkdown(summary)
        if recommendations:
            rec_markdown = "\n".join(f"- {rec}" for rec in recommendations)
            self.recommendations_browser.setMarkdown(rec_markdown)
        else:
            self.recommendations_browser.setHtml(
                "<p style='margin:0; color:#B9BBC6;'>No actionable recommendations were generated.</p>"
            )
        self._ensure_summary_visible()
        self.set_summary_status("Completed ✓")
        self.plan_button.setEnabled(True)
        logger.debug(
            "Summary completed (%d chars) with %d recommendation(s)",
            len(summary),
            len(recommendations),
        )

    def begin_summary_regeneration(self, message: str) -> None:
        self.summary_browser.clear()
        self.recommendations_browser.clear()
        self.set_summary_status(message)
        self.summary_card.show()
        self.plan_button.setEnabled(False)

    def set_summary_status(self, text: str) -> None:
        if not text:
            self.summary_status_label.hide()
            return
        self.summary_status_label.setText(text)
        self.summary_status_label.show()

    def show_summary_error(self, message: str) -> None:
        self.summary_card.show()
        self.recommendations_browser.clear()
        self.summary_browser.setPlainText(message)
        self.set_summary_status("")
        self.plan_button.setEnabled(True)
        self.summary_status_label.hide()

    def apply_theme(self, theme: str) -> None:
        # Global theme handled via qss.
        pass

    def _ensure_summary_visible(self) -> None:
        if not self.summary_card.isVisible():
            self.summary_card.show()

    def _add_sources(self, payload: list[dict]) -> None:
        for item in payload:
            title = item.get("title") or item.get("url") or "Unknown"
            url = item.get("url", "")
            display = title
            if url:
                display = f"{title}\n{url}"
            list_item = QListWidgetItem(display)
            list_item.setData(Qt.ItemDataRole.UserRole, url)
            self.sources_list.addItem(list_item)
            self._sources_cache.append(f"{title} – {url}")
        self._update_status_badge(f"Fetched {len(self._sources_cache)} sources", "info")

    def _add_quotes(self, payload: list[str]) -> None:
        for quote in payload:
            item = QListWidgetItem(f"“{quote}”")
            self.quotes_list.addItem(item)
            self._quotes_cache.append(quote)
        self._update_status_badge(f"Quotes collected: {len(self._quotes_cache)}", "info")

    def _add_notes(self, payload: list[str]) -> None:
        for note in payload:
            item = QListWidgetItem(note)
            self.notes_list.addItem(item)
            self._notes_cache.append(note)
        self._update_status_badge(f"Notes captured: {len(self._notes_cache)}", "info")

    def _clear_lists(self) -> None:
        self.sources_list.clear()
        self.quotes_list.clear()
        self.notes_list.clear()
        self._sources_cache.clear()
        self._quotes_cache.clear()
        self._notes_cache.clear()
        self.export_button.setEnabled(False)

    def _update_status_badge(self, text: str, state: str = "info") -> None:
        self.status_badge.setText(text)
        self.status_badge.setProperty("state", state)
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

    def _status_state_for_text(self, text: str) -> str:
        lowered = (text or "").lower()
        if "error" in lowered or "halted" in lowered:
            return "danger"
        if "running" in lowered or "generating" in lowered:
            return "running"
        if "completed" in lowered or "ready" in lowered or "done" in lowered:
            return "success"
        if "no results" in lowered:
            return "warn"
        return "info"

    def _export_markdown(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Markdown", "", "Markdown Files (*.md)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# Research Summary\n\n## Sources\n")
            for line in self._sources_cache:
                handle.write(f"- {line}\n")
            handle.write("\n## Quotes\n")
            for line in self._quotes_cache:
                handle.write(f"- {line}\n")
            handle.write("\n## Key Notes\n")
            for line in self._notes_cache:
                handle.write(f"- {line}\n")
            summary_text = ""
            recs = []
            if isinstance(self._latest_payload, dict):
                summary_text = self._latest_payload.get("summary", "") or ""
                recs = self._latest_payload.get("recommendations", []) or []
            if not summary_text.strip():
                summary_text = self.summary_browser.toPlainText()
            if summary_text.strip():
                handle.write("\n## AI Summary\n")
                handle.write(summary_text.strip() + "\n")
            if recs:
                handle.write("\n## Recommendations\n")
                for rec in recs:
                    handle.write(f"- {rec}\n")

    def _emit_plan_request(self) -> None:
        if not self._busy:
            self.plan_requested.emit()
