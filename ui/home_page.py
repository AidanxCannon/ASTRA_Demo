from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFrame,
    QHBoxLayout,
)


class HomePage(QWidget):
    new_chat = pyqtSignal()
    chat_open = pyqtSignal(str)
    resume_last = pyqtSignal()
    view_memory = pyqtSignal()
    autonomy_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(48, 48, 48, 48)
        root.setSpacing(24)

        heading = QLabel("Welcome back, Creator.")
        heading.setStyleSheet("font-size: 28px; font-weight: 700;")
        subheading = QLabel("Pick up where you left off or explore something new.")
        subheading.setStyleSheet("color: rgba(255,255,255,0.6); font-size: 16px;")
        root.addWidget(heading)
        root.addWidget(subheading)

        actions = QHBoxLayout()
        actions.setSpacing(16)
        self.new_button = QPushButton("New Chat")
        self.new_button.clicked.connect(self.new_chat.emit)
        self.resume_button = QPushButton("Resume Last Chat")
        self.resume_button.clicked.connect(self.resume_last.emit)
        self.memory_button = QPushButton("View Memory")
        self.memory_button.clicked.connect(self.view_memory.emit)
        self.auto_button = QPushButton("Autonomous Task")
        self.auto_button.clicked.connect(self.autonomy_requested.emit)
        actions.addWidget(self.new_button)
        actions.addWidget(self.resume_button)
        actions.addWidget(self.memory_button)
        actions.addWidget(self.auto_button)
        root.addLayout(actions)

        cards = QHBoxLayout()
        cards.setSpacing(24)

        # Recent chats card
        recent_card = QFrame()
        recent_card.setObjectName("SidebarCard")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(16, 16, 16, 16)
        recent_layout.setSpacing(8)
        recent_layout.addWidget(QLabel("Recent Chats"))
        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(self._open_chat)
        recent_layout.addWidget(self.recent_list)
        cards.addWidget(recent_card, 1)

        # Memory preview card
        memory_card = QFrame()
        memory_card.setObjectName("SidebarCard")
        memory_layout = QVBoxLayout(memory_card)
        memory_layout.setContentsMargins(16, 16, 16, 16)
        memory_layout.setSpacing(8)
        memory_layout.addWidget(QLabel("Memory Highlights"))
        self.memory_list = QListWidget()
        self.memory_list.itemDoubleClicked.connect(lambda _: self.view_memory.emit())
        memory_layout.addWidget(self.memory_list)
        cards.addWidget(memory_card, 1)

        root.addLayout(cards, 1)

        root.addStretch(1)
        self._last_chat_id: str | None = None

    def load_recent(self, entries: list[dict]) -> None:
        self.recent_list.clear()
        for entry in entries:
            item = QListWidgetItem(entry.get("title", "Untitled"))
            item.setData(Qt.ItemDataRole.UserRole, entry.get("id"))
            self.recent_list.addItem(item)

    def set_last_chat(self, chat_id: str | None) -> None:
        self._last_chat_id = chat_id
        self.resume_button.setEnabled(bool(chat_id))

    def update_memory_preview(self, snippets: list[str]) -> None:
        self.memory_list.clear()
        for snippet in snippets:
            item = QListWidgetItem(snippet)
            self.memory_list.addItem(item)

    def _open_chat(self, item: QListWidgetItem) -> None:
        chat_id = item.data(Qt.ItemDataRole.UserRole)
        if chat_id:
            self.chat_open.emit(chat_id)
