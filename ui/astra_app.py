"""PyQt6 desktop application for ASTRA with a modernized chat experience."""

from __future__ import annotations

import json
import os
import queue
import warnings
import webbrowser
from datetime import datetime
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from PyQt6.QtCore import (
    QObject,
    Qt,
    QTimer,
    QThread,
    pyqtSignal,
    pyqtSlot,
    QMutex,
    QMutexLocker,
)
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QStackedWidget,
    QWidget,
    QVBoxLayout,
    QInputDialog,
    QFileDialog,
)

from core import state_bus, controller
from core.chat_manager import ChatManager
from core.memory_engine import MEMORY_ENGINE
from core.logging_setup import setup_logging
from core.controller import run_task_async as controller_run_task_async
from core.persistent_memory import MEMORY as PERSISTENT_MEMORY
from core.agent.autonomy import apply_patch_worker, retry_step_worker, run_task_worker
from ui.research_worker import ResearchWorker, SummaryWorker
from core.ui_changes.planner import generate_plan_worker
from core.ui_changes.diff import apply_plan_worker
from core.codex.workers import apply_patches_worker
from data import setup as data_setup
from ui.astra_app_style import themed_stylesheet
from ui.build_assistant import BuildAssistantWindow
from ui.build_assistant import BuildAssistantWindow
from ui.build_assistant_pipeline import BuildAssistantActionWorker, BuildAssistantPipeline
from ui.chat_sidebar import ChatSidebar
from ui.chat_window import ChatWindow
from ui.home_page import HomePage
from ui.plan_timeline import PlanTimeline
from ui.research_panel import ResearchPanel
from ui.ui_change_panel import UIChangePanel
from ui.preview_server import PREVIEW_SERVER
from ui.patch_panel import PatchPanel
from ui.theme import THEME
from ui.settings_panel import SettingsPanel

setup_logging()
data_setup.ensure_directories()
warnings.filterwarnings("ignore", category=UserWarning, module="pkg_resources")
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.*=false")


class _StreamBridge(QObject):
    chunk = pyqtSignal(str)
    done = pyqtSignal(str)


class ASTRAConsole(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.chat_manager = ChatManager()
        self.memory_engine = MEMORY_ENGINE
        self.persistent_memory = PERSISTENT_MEMORY
        self.current_chat_id: Optional[str] = None
        self.current_chat_data: Optional[dict] = None
        self._streaming_active = False
        self._current_ui_plan: Optional[Dict[str, Any]] = None
        self.current_theme = "dark"
        self.font_size = 14
        stored_theme = self.persistent_memory.get_pref("theme")
        if isinstance(stored_theme, str) and stored_theme:
            self.current_theme = stored_theme
        stored_font = self.persistent_memory.get_pref("font_size")
        if isinstance(stored_font, int):
            self.font_size = stored_font

        self.autonomy_task_id: Optional[str] = None
        self._research_worker: Optional[ResearchWorker] = None
        self._summary_worker: Optional[SummaryWorker] = None
        self._latest_research_payload: Optional[dict] = None
        self._current_research_query: str = ""
        self.ui_plan_task_id: Optional[str] = None

        self.sidebar = ChatSidebar()
        self.sidebar.chat_selected.connect(self.load_chat)
        self.sidebar.new_chat_requested.connect(self.create_new_chat)
        self.sidebar.rename_requested.connect(self.rename_chat)
        self.sidebar.delete_requested.connect(self.delete_chat)
        self.sidebar.duplicate_requested.connect(self.duplicate_chat)
        self.sidebar.settings_requested.connect(self._show_settings)
        self.sidebar.research_requested.connect(self._show_research_panel)
        self.sidebar.restyle_requested.connect(self._show_ui_change_panel)
        self.sidebar.changes_requested.connect(self._show_patch_panel)
        self.sidebar.build_assistant_requested.connect(self.open_build_assistant)
        self.sidebar.pin_requested.connect(self._toggle_pin)
        self.sidebar.favorite_requested.connect(self._toggle_favorite)
        self.sidebar.setFixedWidth(280)

        self.home_page = HomePage()
        self.home_page.new_chat.connect(self.create_new_chat)
        self.home_page.chat_open.connect(self.load_chat)
        self.home_page.resume_last.connect(self._resume_last_chat)
        self.home_page.view_memory.connect(self._show_memory_preview)
        self.home_page.autonomy_requested.connect(self._prompt_autonomy)
        self._build_assistant_window: Optional[BuildAssistantWindow] = None

        self.chat_window = ChatWindow()
        self.chat_window.send_requested.connect(self.send_message_text)

        self.settings_panel = SettingsPanel()
        self.settings_panel.theme_changed.connect(self._apply_theme)
        self.settings_panel.font_size_changed.connect(self._update_font_size)
        self.settings_panel.clear_memory_requested.connect(self._clear_memory)
        self.settings_panel.export_chats_requested.connect(self._export_chats)

        self.research_panel = ResearchPanel()
        self.research_panel.run_requested.connect(self._start_research_query)
        self.research_panel.plan_requested.connect(self._request_plan_regeneration)

        self.ui_change_panel = UIChangePanel()
        self.ui_change_panel.plan_requested.connect(self._start_ui_plan)
        self.ui_change_panel.preview_requested.connect(self._open_ui_preview)
        self.ui_change_panel.apply_requested.connect(self._apply_ui_plan)

        self.patch_panel = PatchPanel()
        self.patch_panel.apply_requested.connect(self._submit_patches)

        self._build_assistant_window: Optional[BuildAssistantWindow] = None
        self._build_pipeline: Optional[BuildAssistantPipeline] = None
        self._build_thread: Optional[QThread] = None
        self._build_action_thread: Optional[QThread] = None
        self._build_action_worker: Optional[BuildAssistantActionWorker] = None

        self.stack = QStackedWidget()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.chat_window)
        self.stack.addWidget(self.settings_panel)
        self.stack.addWidget(self.research_panel)
        self.stack.addWidget(self.ui_change_panel)
        self.stack.addWidget(self.patch_panel)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        self.timeline = PlanTimeline()
        self.timeline.retry_requested.connect(self._retry_autonomy_step)
        self.timeline.apply_requested.connect(self._apply_autonomy_patch)
        self.timeline.hide()

        content_wrapper = QWidget()
        self.main_layout = QVBoxLayout(content_wrapper)
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        self.main_layout.setSpacing(12)
        self.main_layout.addWidget(self.progress_bar, 0)
        self.main_layout.addWidget(self.timeline, 0)
        self.main_layout.addWidget(self.stack, 1)

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(content_wrapper, 1)
        self.setCentralWidget(container)

        self.ui_bridge = _StreamBridge(self)
        self.ui_bridge.chunk.connect(self._on_stream_chunk, type=Qt.ConnectionType.QueuedConnection)
        self.ui_bridge.done.connect(self._on_stream_done, type=Qt.ConnectionType.QueuedConnection)
        self._stream_buf: queue.Queue[str] = queue.Queue()
        self._stream_mutex = QMutex()
        self._current_stream_text = ""
        self._current_stream_chat_id: Optional[str] = None
        self._flush_timer = QTimer(self)
        self._flush_timer.setInterval(33)
        self._flush_timer.timeout.connect(self._flush_stream_buffer)
        self._flush_timer.start()

        state_bus.subscribe("status", self._handle_status_event)
        state_bus.subscribe("stream_update", self._handle_stream_meta_event)
        state_bus.subscribe("progress_update", self._handle_progress_event)
        state_bus.subscribe("task_complete", self._handle_task_complete_event)
        state_bus.subscribe("selfheal_suggestion", self._handle_selfheal_event)
        state_bus.subscribe("heartbeat", self._handle_heartbeat_event)
        state_bus.subscribe_stream(self._handle_stream_event, self._handle_stream_complete_event)

        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(30_000)
        self.autosave_timer.timeout.connect(self._autosave_current_chat)
        self.autosave_timer.start()

        self._apply_theme(self.current_theme)
        self._update_font_size(self.font_size)
        self._load_initial_state()

    # ------------------------------------------------------------------
    # Chat persistence
    # ------------------------------------------------------------------
    def _load_initial_state(self) -> None:
        chat_id = self.chat_manager.get_last_opened()
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
        self.home_page.set_last_chat(chat_id)
        self._refresh_memory_panel()
        if chat_id:
            self.load_chat(chat_id)
        else:
            self.stack.setCurrentWidget(self.home_page)

    def create_new_chat(self) -> None:
        chat = self.chat_manager.new_chat()
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
        self.home_page.set_last_chat(chat["id"])
        self.load_chat(chat["id"])

    def load_chat(self, chat_id: str) -> None:
        self._persist_session_summary()
        try:
            data = self.chat_manager.load_chat(chat_id)
        except FileNotFoundError:
            QMessageBox.warning(self, "Chat Missing", f"Chat {chat_id} no longer exists.")
            return
        self.current_chat_id = chat_id
        self.current_chat_data = data
        self.chat_manager.set_last_opened(chat_id)
        self.home_page.set_last_chat(chat_id)
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
        self.chat_window.clear_messages()
        for msg in data.get("messages", []):
            timestamp = msg.get("timestamp")
            self.chat_window.append_message(msg.get("role", "astra"), msg.get("content", ""), timestamp)
        self.stack.setCurrentWidget(self.chat_window)

    def rename_chat(self, chat_id: str) -> None:
        title, ok = QInputDialog.getText(self, "Rename Chat", "New title:")
        if not ok or not title.strip():
            return
        self.chat_manager.rename_chat(chat_id, title.strip())
        if self.current_chat_id == chat_id and self.current_chat_data:
            self.current_chat_data["title"] = title.strip()
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))

    def delete_chat(self, chat_id: str) -> None:
        if QMessageBox.question(self, "Delete Chat", "Permanently delete this chat?") != QMessageBox.StandardButton.Yes:
            return
        self.chat_manager.delete_chat(chat_id)
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
        if self.current_chat_id == chat_id:
            self.current_chat_id = None
            self.current_chat_data = None
            self.stack.setCurrentWidget(self.home_page)

    def duplicate_chat(self, chat_id: str) -> None:
        new_chat = self.chat_manager.duplicate_chat(chat_id)
        self.sidebar.load_chats(self.chat_manager.list_chats())
        self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
        self.load_chat(new_chat["id"])

    def _toggle_pin(self, chat_id: str, value: bool) -> None:
        self.chat_manager.set_pinned(chat_id, value)
        self.sidebar.load_chats(self.chat_manager.list_chats())

    def _toggle_favorite(self, chat_id: str, value: bool) -> None:
        self.chat_manager.set_favorite(chat_id, value)
        self.sidebar.load_chats(self.chat_manager.list_chats())

    def _autosave_current_chat(self) -> None:
        if self.current_chat_id and self.current_chat_data:
            self.chat_manager.save_chat(self.current_chat_id, self.current_chat_data)

    def _persist_session_summary(self) -> None:
        if not self.current_chat_id:
            return
        data = self.current_chat_data
        if not data:
            try:
                data = self.chat_manager.load_chat(self.current_chat_id)
            except FileNotFoundError:
                return
        self.persistent_memory.store_session_summary(self.current_chat_id, data.get("messages", []))

    def _prompt_autonomy(self) -> None:
        goal, ok = QInputDialog.getText(self, "Autonomous Task", "Describe the objective:")
        if not ok or not goal.strip():
            return
        self._start_autonomy(goal.strip())

    def _start_autonomy(self, goal: str) -> None:
        task_id = f"autonomy_{uuid.uuid4().hex[:8]}"
        self.autonomy_task_id = task_id
        self.timeline.show()
        controller_run_task_async(
            goal,
            callback=self._handle_autonomy_result,
            task_type="autonomy",
            worker=run_task_worker,
            worker_kwargs={
                "task_id": task_id,
                "metadata": {"source": "ui"},
                "max_cycles": 5,
            },
        )
        QMessageBox.information(self, "Autonomy", "Autonomous run started. Monitor progress above the chat window.")

    def _handle_autonomy_result(self, _result) -> None:
        QMessageBox.information(self, "Autonomy", "Autonomous run completed.")

    def _retry_autonomy_step(self, step_id: str) -> None:
        if not self.autonomy_task_id:
            return
        controller_run_task_async(
            f"retry {step_id}",
            task_type="autonomy_retry",
            worker=retry_step_worker,
            worker_kwargs={"task_id": self.autonomy_task_id, "step_id": step_id},
        )

    def _apply_autonomy_patch(self, patch_id: str) -> None:
        if not self.autonomy_task_id:
            return
        controller_run_task_async(
            f"patch {patch_id}",
            task_type="autonomy_apply",
            worker=apply_patch_worker,
            worker_kwargs={"task_id": self.autonomy_task_id, "patch_id": patch_id},
        )

    def _start_research_query(self, goal: str) -> None:
        if self._research_worker and self._research_worker.isRunning():
            self._research_worker.requestInterruption()
            self._research_worker.wait(100)
        self._current_research_query = goal
        self._latest_research_payload = None
        worker = ResearchWorker(goal)
        worker.progress.connect(
            self._handle_research_progress,
            type=Qt.ConnectionType.QueuedConnection,
        )
        worker.finished.connect(
            lambda: setattr(self, "_research_worker", None),
            type=Qt.ConnectionType.QueuedConnection,
        )
        self._research_worker = worker
        worker.start()

    def _submit_patches(self, patches: list) -> None:
        self.patch_panel.set_busy(True)
        controller_run_task_async(
            "apply patches",
            callback=self._handle_patch_result,
            task_type="codex_apply",
            worker=apply_patches_worker,
            worker_kwargs={"task_id": f"patch_{uuid.uuid4().hex[:8]}", "patches": patches},
        )

    def _handle_patch_result(self, result: Dict[str, Any]) -> None:
        self.patch_panel.set_busy(False)
        if not isinstance(result, dict):
            QMessageBox.warning(self, "Patches", "Unexpected response from worker.")
            return
        patch_result = result.get("patch_result", {})
        rebased = patch_result.get("rebased") or []
        errors = patch_result.get("errors") or []
        tests = result.get("tests", {})
        if rebased:
            rebased_payload = [entry["rebased_patch"] for entry in rebased]
            self.patch_panel.load_rebased(rebased_payload)
            QMessageBox.information(
                self,
                "Patches Require Rebase",
                "Some files changed since the patch was generated. Review updated hashes and try again.",
            )
            return
        if errors:
            QMessageBox.critical(self, "Patch Errors", json.dumps(errors, indent=2))
            return
        status = tests.get("status", "skipped")
        if status != "passed":
            QMessageBox.warning(
                self,
                "Golden Tests Failed",
                tests.get("output", "Tests failed; changes were rolled back."),
            )
        else:
            QMessageBox.information(self, "Patches Applied", "All patches applied and golden tests passed.")

    def _handle_research_progress(self, stage: str, payload: object) -> None:
        if stage == "done" and isinstance(payload, dict):
            self._latest_research_payload = payload
        self.research_panel.handle_progress(stage, payload)

    @pyqtSlot(str)
    def _handle_summary_stream_chunk(self, chunk: str) -> None:
        self.research_panel.handle_progress("summary_stream", chunk)

    def _request_plan_regeneration(self) -> None:
        if not self._latest_research_payload:
            QMessageBox.information(self, "Research", "Run a research query first.")
            return
        if self._summary_worker and self._summary_worker.isRunning():
            return
        notes = self._latest_research_payload.get("notes") or []
        quotes = self._latest_research_payload.get("quotes") or []
        if not notes and not quotes:
            QMessageBox.information(self, "Research", "No notes or quotes available yet.")
            return
        self.research_panel.begin_summary_regeneration("🧠 Generating project plan…")
        worker = SummaryWorker(self._current_research_query or "research topic", notes, quotes)
        worker.stream_chunk.connect(
            self._handle_summary_stream_chunk,
            type=Qt.ConnectionType.QueuedConnection,
        )
        worker.summary_ready.connect(
            self._handle_summary_ready,
            type=Qt.ConnectionType.QueuedConnection,
        )
        worker.error.connect(
            self._handle_summary_error,
            type=Qt.ConnectionType.QueuedConnection,
        )
        self._summary_worker = worker
        worker.start()

    def _handle_summary_ready(self, payload: Dict[str, Any]) -> None:
        self._summary_worker = None
        self.research_panel.handle_progress("summary", payload)
        self.research_panel.set_summary_status("")

    def _handle_summary_error(self, message: str) -> None:
        self._summary_worker = None
        self.research_panel.show_summary_error(f"⚠️ {message}")

    def _start_ui_plan(self, prompt: str) -> None:
        self.ui_plan_task_id = f"ui_plan_{uuid.uuid4().hex[:8]}"
        self.ui_change_panel.set_busy(True)
        controller_run_task_async(
            prompt,
            callback=self._handle_ui_plan_result,
            task_type="ui_plan",
            worker=generate_plan_worker,
            worker_kwargs={"task_id": self.ui_plan_task_id},
        )

    def _handle_ui_plan_result(self, result: Dict[str, Any]) -> None:
        self.ui_change_panel.set_busy(False)
        if not isinstance(result, dict) or "plan" not in result:
            QMessageBox.warning(self, "UI Planner", "Failed to generate restyle plan.")
            return
        plan = dict(result["plan"])
        plan["json"] = json.dumps(plan, indent=2, ensure_ascii=False)
        self._current_ui_plan = plan
        PREVIEW_SERVER.update(plan)
        self.ui_change_panel.show_plan(plan)

    def _open_ui_preview(self, plan: dict) -> None:
        PREVIEW_SERVER.update(plan)
        PREVIEW_SERVER.start()
        webbrowser.open(PREVIEW_SERVER.url())

    def _apply_ui_plan(self, plan: dict, critique: str) -> None:
        self.ui_change_panel.set_busy(True)
        controller_run_task_async(
            critique or "UI apply",
            callback=self._handle_ui_apply_result,
            task_type="ui_apply",
            worker=apply_plan_worker,
            worker_kwargs={"task_id": f"ui_apply_{uuid.uuid4().hex[:8]}", "plan": plan},
        )

    def _handle_ui_apply_result(self, result: Dict[str, Any]) -> None:
        self.ui_change_panel.set_busy(False)
        if not isinstance(result, dict):
            QMessageBox.warning(self, "UI Apply", "Unexpected response.")
            return
        apply_result = result.get("apply", {})
        status = apply_result.get("status")
        diff = result.get("diff", "")
        if status == "merged":
            QMessageBox.information(self, "UI Apply", "Restyle merged successfully.")
        elif status == "rollback":
            QMessageBox.warning(self, "UI Apply", f"Smoke test failed. Changes rolled back.\n\n{apply_result.get('message', '')}\n\nDiff:\n{diff}")
        else:
            QMessageBox.warning(self, "UI Apply", f"Unable to apply changes: {apply_result.get('message', 'Unknown error')}")

    # ------------------------------------------------------------------
    # Messaging
    # ------------------------------------------------------------------
    def send_message_text(self, text: str) -> None:
        if not text or not self.current_chat_id:
            return
        self.chat_window.append_message("user", text)
        updated = self.chat_manager.append_message(self.current_chat_id, "user", text)
        if updated:
            self.current_chat_data = updated
        self._prime_stream_placeholder()
        controller_run_task_async(
            text,
            callback=self._handle_stream_completion,
            task_type="chat",
            worker=controller.stream_chat_response,
            worker_kwargs={"task_id": self.current_chat_id},
        )

    def _handle_stream_completion(self, _result) -> None:
        # Streaming completion handled in _on_stream_done.
        pass

    # ------------------------------------------------------------------
    # Stream bridge
    # ------------------------------------------------------------------
    def _handle_stream_event(self, text: str, task_id: str) -> None:
        if not text or task_id != self.current_chat_id:
            return
        locker = QMutexLocker(self._stream_mutex)
        try:
            self._stream_buf.put(text)
            if self._current_stream_chat_id != task_id:
                self._current_stream_chat_id = task_id
                self._current_stream_text = ""
            self._current_stream_text += text
        finally:
            del locker
        self.ui_bridge.chunk.emit(text)

    def _handle_stream_complete_event(self, task_id: str) -> None:
        if task_id != self.current_chat_id:
            return
        self.ui_bridge.done.emit(task_id)

    def _flush_stream_buffer(self) -> None:
        locker = QMutexLocker(self._stream_mutex)
        try:
            if self._stream_buf.empty():
                return
            chunks = []
            while not self._stream_buf.empty():
                try:
                    chunks.append(self._stream_buf.get_nowait())
                except queue.Empty:
                    break
        finally:
            del locker
        if not chunks:
            return
        if not self._streaming_active:
            self.chat_window.start_stream("astra")
            self._streaming_active = True
        self.chat_window.append_stream_text("".join(chunks))

    def _on_stream_chunk(self, _: str) -> None:
        self._flush_stream_buffer()

    def _on_stream_done(self, chat_id: str) -> None:
        self._flush_stream_buffer()
        self.chat_window.complete_stream()
        self.chat_window.hide_typing_indicator()
        self._streaming_active = False
        final_text = self._current_stream_text.strip()
        self._current_stream_text = ""
        if chat_id and chat_id == self.current_chat_id and final_text:
            updated = self.chat_manager.append_message(chat_id, "astra", final_text)
            if updated:
                self.current_chat_data = updated
            self.sidebar.load_chats(self.chat_manager.list_chats())
            self.home_page.load_recent(self.chat_manager.list_chats(limit=10))
            self._refresh_memory_panel()
        if self.current_chat_id and self.current_chat_data:
            self.chat_manager.save_chat(self.current_chat_id, self.current_chat_data)

    def _prime_stream_placeholder(self) -> None:
        if not self.current_chat_id or self._streaming_active:
            return
        self.chat_window.show_typing_indicator()
        self.chat_window.start_stream("astra", force_new=True)
        locker = QMutexLocker(self._stream_mutex)
        try:
            while not self._stream_buf.empty():
                try:
                    self._stream_buf.get_nowait()
                except queue.Empty:
                    break
        finally:
            del locker
        self._current_stream_chat_id = self.current_chat_id
        self._current_stream_text = ""
        self._streaming_active = False

    # ------------------------------------------------------------------
    # Theme + settings
    # ------------------------------------------------------------------
    def _show_settings(self) -> None:
        self.stack.setCurrentWidget(self.settings_panel)

    def _show_research_panel(self) -> None:
        self.stack.setCurrentWidget(self.research_panel)

    def _show_ui_change_panel(self) -> None:
        self.stack.setCurrentWidget(self.ui_change_panel)

    def _show_patch_panel(self) -> None:
        self.stack.setCurrentWidget(self.patch_panel)

    def _resume_last_chat(self) -> None:
        chat_id = self.chat_manager.get_last_opened()
        if chat_id:
            self.load_chat(chat_id)

    def open_build_assistant(self) -> None:
        if self._build_assistant_window:
            self._build_assistant_window.raise_()
            self._build_assistant_window.activateWindow()
            return
        window = BuildAssistantWindow(self)
        view = window.central
        view.run_requested.connect(self._start_build_run)
        view.cancel_requested.connect(self._cancel_build_pipeline)
        view.approve_requested.connect(self._approve_build)
        view.reject_requested.connect(self._reject_build)
        window.closed.connect(self._reset_build_window)
        window.show()
        self._build_assistant_window = window
        view.append_log("Build Assistant ready.")

    def _reset_build_window(self) -> None:
        self._cleanup_pipeline()
        self._build_assistant_window = None

    def _start_build_run(self, prompt: str, attachments: object) -> None:
        if not self._build_assistant_window or self._build_pipeline:
            return
        view = self._build_assistant_window.central
        view.reset_diff_and_plan()
        view.run_button.setEnabled(False)
        view.cancel_button.setEnabled(True)
        view.approve_button.setEnabled(False)
        view.reject_button.setEnabled(False)
        pipeline = BuildAssistantPipeline(prompt, attachments or [], Path.cwd())
        thread = QThread(self)
        pipeline.moveToThread(thread)
        pipeline.log.connect(view.append_log, type=Qt.ConnectionType.QueuedConnection)
        pipeline.plan_ready.connect(view.set_plan_text, type=Qt.ConnectionType.QueuedConnection)
        pipeline.diff_ready.connect(view.set_diff_text, type=Qt.ConnectionType.QueuedConnection)
        pipeline.review_ready.connect(view.set_review_text, type=Qt.ConnectionType.QueuedConnection)
        pipeline.ready_for_review.connect(lambda: view.append_log("Ready for human review."), type=Qt.ConnectionType.QueuedConnection)
        pipeline.error.connect(self._on_build_error, type=Qt.ConnectionType.QueuedConnection)
        pipeline.finished.connect(self._on_build_finished, type=Qt.ConnectionType.QueuedConnection)
        pipeline.finished.connect(thread.quit)
        thread.started.connect(pipeline.run)
        thread.finished.connect(thread.deleteLater)
        self._build_pipeline = pipeline
        self._build_thread = thread
        thread.start()

    def _cancel_build_pipeline(self) -> None:
        if self._build_pipeline:
            self._build_pipeline.cancel()
            if self._build_assistant_window:
                self._build_assistant_window.central.append_log("Cancelling build run...")

    def _approve_build(self) -> None:
        self._start_action("approve")

    def _reject_build(self) -> None:
        self._start_action("reject")

    def _on_build_error(self, message: str) -> None:
        if self._build_assistant_window:
            self._build_assistant_window.central.append_log(f"[Error] {message}")

    def _on_build_finished(self, success: bool) -> None:
        if not self._build_assistant_window:
            self._cleanup_pipeline()
            return
        view = self._build_assistant_window.central
        view.run_button.setEnabled(True)
        view.cancel_button.setEnabled(False)
        if success:
            view.append_log("Build pipeline completed; awaiting approval.")
            view.approve_button.setEnabled(True)
            view.reject_button.setEnabled(True)
        else:
            view.append_log("Build pipeline did not finish successfully.")
            view.approve_button.setEnabled(False)
            view.reject_button.setEnabled(False)
            self._cleanup_pipeline()

    def _start_action(self, action: str) -> None:
        if not self._build_pipeline or not self._build_assistant_window:
            return
        view = self._build_assistant_window.central
        view.approve_button.setEnabled(False)
        view.reject_button.setEnabled(False)
        view.run_button.setEnabled(False)
        worker = BuildAssistantActionWorker(
            action,
            Path.cwd(),
            self._build_pipeline.branch_name,
            self._build_pipeline.original_branch,
        )
        thread = QThread(self)
        worker.moveToThread(thread)
        worker.log.connect(view.append_log, type=Qt.ConnectionType.QueuedConnection)
        worker.error.connect(self._on_action_error, type=Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(lambda success, msg: self._on_action_finished(action, success, msg), type=Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(thread.quit)
        thread.started.connect(worker.run)
        thread.finished.connect(thread.deleteLater)
        self._build_action_worker = worker
        self._build_action_thread = thread
        thread.start()

    def _on_action_error(self, message: str) -> None:
        if self._build_assistant_window:
            self._build_assistant_window.central.append_log(f"[Action Error] {message}")

    def _on_action_finished(self, action: str, success: bool, message: str) -> None:
        if self._build_assistant_window:
            self._build_assistant_window.central.append_log(f"{action.capitalize()} finished: {message}")
            self._build_assistant_window.central.run_button.setEnabled(True)
        if self._build_action_thread:
            self._build_action_thread.quit()
        if self._build_action_worker:
            self._build_action_worker.deleteLater()
        self._build_action_thread = None
        self._build_action_worker = None
        self._cleanup_pipeline()

    def _cleanup_pipeline(self) -> None:
        if self._build_pipeline:
            self._build_pipeline.cancel()
            self._build_pipeline.deleteLater()
        if self._build_thread:
            self._build_thread.quit()
            self._build_thread.wait(100)
        self._build_pipeline = None
        self._build_thread = None

    def _show_memory_preview(self) -> None:
        snippets = self.memory_engine.recent(limit=5)
        if not snippets:
            QMessageBox.information(self, "Memory", "No stored memories yet.")
            return
        text = "\n\n".join(entry.text for entry in snippets)
        QMessageBox.information(self, "Memory Highlights", text)

    def _clear_memory(self) -> None:
        if (
            QMessageBox.question(self, "Clear Memory", "Erase all stored memories?")
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.memory_engine.clear()
        self._refresh_memory_panel()

    def _export_chats(self) -> None:
        default_dir = Path("data/exports")
        default_dir.mkdir(parents=True, exist_ok=True)
        default_name = default_dir / f"chats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path, _ = QFileDialog.getSaveFileName(self, "Export Chats", str(default_name), "JSON Files (*.json)")
        if not path:
            return
        bundle = []
        for entry in self.chat_manager.list_chats():
            chat_id = entry.get("id")
            if not chat_id:
                continue
            try:
                bundle.append(self.chat_manager.load_chat(chat_id))
            except FileNotFoundError:
                continue
        Path(path).write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
        QMessageBox.information(self, "Export Complete", f"Saved {len(bundle)} chats to {path}.")

    def _apply_theme(self, theme: str) -> None:
        self.current_theme = theme
        self.setStyleSheet(themed_stylesheet(theme))
        self.research_panel.apply_theme(theme)
        self.settings_panel.set_theme_value(theme)
        self.persistent_memory.set_pref("theme", theme)

    def _update_font_size(self, size: int) -> None:
        self.font_size = size
        font = QApplication.instance().font()
        font.setPointSize(size)
        QApplication.instance().setFont(font)
        self.settings_panel.set_font_value(size)
        self.persistent_memory.set_pref("font_size", size)

    def _refresh_memory_panel(self) -> None:
        snippets = [entry.text for entry in self.memory_engine.recent(limit=5)]
        self.home_page.update_memory_preview(snippets)

    def closeEvent(self, event) -> None:
        self._persist_session_summary()
        super().closeEvent(event)

    # ------------------------------------------------------------------
    # Status/progress/heartbeat handlers (retained for compatibility)
    # ------------------------------------------------------------------
    def _handle_status_event(self, entry: Dict[str, Any]) -> None:
        data = entry.get("data", {})
        kind = data.get("kind")
        if not kind:
            return
        task_id = data.get("task_id")
        if kind == "autonomy_plan":
            if task_id:
                self.autonomy_task_id = task_id
            plan = data.get("plan") or {}
            self.timeline.show()
            self.timeline.load_plan(plan)
        elif kind == "autonomy_step":
            if self.autonomy_task_id != task_id:
                return
            self.timeline.update_step(data)
        elif kind == "autonomy_patch":
            if self.autonomy_task_id != task_id:
                return
            self.timeline.register_patch(data.get("step_id"), data.get("patch"))
        elif kind == "autonomy_plan_complete":
            if self.autonomy_task_id != task_id:
                return
            QMessageBox.information(self, "Autonomy", "Latest autonomous plan finished.")
        # ignore other kinds

    def _handle_stream_meta_event(self, entry: Dict[str, Any]) -> None:
        del entry

    def _handle_progress_event(self, entry: Dict[str, Any]) -> None:
        data = entry.get("data", {})
        if not data or self.current_chat_id != data.get("task_id"):
            return

        def _apply() -> None:
            percent = data.get("percent", 0)
            self.progress_bar.show()
            self.progress_bar.setValue(percent)
            if percent >= 100 or data.get("status") == "complete":
                self.progress_bar.hide()

        QTimer.singleShot(0, _apply)

    def _handle_task_complete_event(self, entry: Dict[str, Any]) -> None:
        del entry

    def _handle_selfheal_event(self, entry: Dict[str, Any]) -> None:
        del entry

    def _handle_heartbeat_event(self, entry: Dict[str, Any]) -> None:
        del entry

    # ------------------------------------------------------------------
    # Misc placeholders (retain compatibility)
    # ------------------------------------------------------------------
    def send_message(self) -> None:
        pass

    def load_chat_history(self) -> None:
        pass

    def refresh_tasks_from_plans(self) -> None:
        pass

    def refresh_thoughts_panel(self) -> None:
        pass

def launch_app() -> None:
    app = QApplication([])
    _configure_app(app)
    window = ASTRAConsole()
    window.show()
    app.exec()


def _configure_app(app: QApplication) -> None:
    def _set_attr(name: str) -> None:
        attr = getattr(Qt, name, None)
        if attr is not None:
            app.setAttribute(attr, True)

    _set_attr("AA_EnableHighDpiScaling")
    _set_attr("AA_UseHighDpiPixmaps")
    app.setFont(QFont("Segoe UI", THEME.fontSize))
    qss_path = Path(__file__).parent / "global.qss"
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    launch_app()
