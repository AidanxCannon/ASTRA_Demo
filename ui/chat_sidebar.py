from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QHBoxLayout,
    QLabel,
    QFrame,
    QMenu,
    QAbstractItemView,
    QSizePolicy,
)


class ChatSidebar(QWidget):
    chat_selected = pyqtSignal(str)
    new_chat_requested = pyqtSignal()
    rename_requested = pyqtSignal(str)
    delete_requested = pyqtSignal(str)
    duplicate_requested = pyqtSignal(str)
    settings_requested = pyqtSignal()
    restyle_requested = pyqtSignal()
    changes_requested = pyqtSignal()
    research_requested = pyqtSignal()
    build_assistant_requested = pyqtSignal()
    pin_requested = pyqtSignal(str, bool)
    favorite_requested = pyqtSignal(str, bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self._all_items: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        profile_card = QFrame()
        profile_card.setObjectName("SidebarCard")
        profile_layout = QVBoxLayout(profile_card)
        profile_layout.setContentsMargins(12, 12, 12, 12)
        profile_layout.setSpacing(6)

        title = QLabel("ASTRA")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")
        subtitle = QLabel("Conversational Assistant")
        subtitle.setStyleSheet("color: rgba(255,255,255,0.6); font-size: 12px;")
        profile_layout.addWidget(title)
        profile_layout.addWidget(subtitle)

        layout.addWidget(profile_card)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search conversations…")
        self.search_box.textChanged.connect(self._refresh)
        layout.addWidget(self.search_box)

        recent_label = QLabel("Recent")
        recent_label.setProperty("class", "h2")
        layout.addWidget(recent_label)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list_widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_widget.setStyleSheet(
            """
            QListWidget {
                background-color: #1C1C1F;
                border: none;
                padding: 8px;
                outline: 0;
            }
            QListWidget::item {
                padding: 10px 14px;
                margin: 2px 0;
                border-radius: 8px;
                color: #E0E0E6;
            }
            QListWidget::item:selected {
                background-color: #7C3AED;
                color: #FFFFFF;
            }
            QListWidget::item:hover {
                background-color: #2A2A2E;
            }
            """
        )
        self.list_widget.itemClicked.connect(self._item_clicked)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.list_widget, 1)
        layout.addStretch(1)

        toolbar = QWidget()
        toolbar_layout = QVBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(16, 0, 16, 16)
        toolbar_layout.setSpacing(10)

        action_column = QVBoxLayout()
        action_column.setSpacing(10)
        self.new_chat_button = QPushButton("New Chat")
        self.new_chat_button.clicked.connect(self.new_chat_requested.emit)
        self.research_button = QPushButton("Research")
        self.research_button.clicked.connect(self.research_requested.emit)
        self.restyle_button = QPushButton("Restyle")
        self.restyle_button.clicked.connect(self.restyle_requested.emit)
        self.changes_button = QPushButton("Changes")
        self.changes_button.clicked.connect(self.changes_requested.emit)
        self.settings_button = QPushButton("Settings")
        self.settings_button.clicked.connect(self.settings_requested.emit)
        self.build_assistant_button = QPushButton("Build Assistant")
        self.build_assistant_button.clicked.connect(self.build_assistant_requested.emit)
        for btn in (
            self.new_chat_button,
            self.research_button,
            self.restyle_button,
            self.changes_button,
            self.settings_button,
            self.build_assistant_button,
        ):
            btn.setProperty("class", "ghost")
            btn.setFixedHeight(44)
            btn.setMinimumWidth(140)
            btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            action_column.addWidget(btn)
        toolbar_layout.addLayout(action_column)

        layout.addWidget(toolbar)

    # ------------------------------------------------------------------
    def load_chats(self, chats: list[dict]) -> None:
        self._all_items = chats or []
        self._refresh()

    def _refresh(self) -> None:
        self.list_widget.clear()
        query = (self.search_box.text() or "").lower()

        def _add_section(label: str) -> None:
            if self.list_widget.count() and self.list_widget.item(self.list_widget.count() - 1).data(Qt.UserRole) is None:
                return
            item = QListWidgetItem(label.upper())
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            font = item.font()
            font.setPointSize(11)
            font.setBold(True)
            item.setFont(font)
            item.setData(Qt.ItemDataRole.UserRole, None)
            self.list_widget.addItem(item)

        pinned = [entry for entry in self._all_items if entry.get("pinned")]
        favorites = [entry for entry in self._all_items if entry.get("favorite") and entry not in pinned]
        recents = [entry for entry in self._all_items if entry not in pinned and entry not in favorites]

        if pinned:
            _add_section("Pinned")
            for entry in pinned:
                self._add_chat_entry(entry, query)
        if favorites:
            _add_section("Favorites")
            for entry in favorites:
                self._add_chat_entry(entry, query)
        if recents:
            _add_section("Recent")
            for entry in recents:
                self._add_chat_entry(entry, query)

    def _add_chat_entry(self, entry: dict, query: str) -> None:
        title = entry.get("title", "Untitled")
        if query and query not in title.lower():
            return
        label = title
        if entry.get("favorite"):
            label = f"★ {label}"
        item = QListWidgetItem(label)
        item.setData(Qt.ItemDataRole.UserRole, entry.get("id"))
        self.list_widget.addItem(item)

    def _item_clicked(self, item: QListWidgetItem) -> None:
        chat_id = item.data(Qt.ItemDataRole.UserRole)
        if chat_id:
            self.chat_selected.emit(chat_id)

    def _show_context_menu(self, pos) -> None:
        item = self.list_widget.itemAt(pos)
        if item is None:
            return
        chat_id = item.data(Qt.ItemDataRole.UserRole)
        if not chat_id:
            return
        meta = next((entry for entry in self._all_items if entry.get("id") == chat_id), {})
        menu = QMenu(self)
        rename_action = menu.addAction("Rename")
        delete_action = menu.addAction("Delete")
        duplicate_action = menu.addAction("Duplicate")
        menu.addSeparator()
        pin_text = "Unpin" if meta.get("pinned") else "Pin"
        fav_text = "Remove Favorite" if meta.get("favorite") else "Mark Favorite"
        pin_action = menu.addAction(pin_text)
        favorite_action = menu.addAction(fav_text)

        selected = menu.exec(self.list_widget.viewport().mapToGlobal(pos))
        if selected == rename_action:
            self.rename_requested.emit(chat_id)
        elif selected == delete_action:
            self.delete_requested.emit(chat_id)
        elif selected == duplicate_action:
            self.duplicate_requested.emit(chat_id)
        elif selected == pin_action:
            self.pin_requested.emit(chat_id, not meta.get("pinned"))
        elif selected == favorite_action:
            self.favorite_requested.emit(chat_id, not meta.get("favorite"))
