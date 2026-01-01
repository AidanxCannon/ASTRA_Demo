from __future__ import annotations

from datetime import datetime
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QFrame,
    QLabel,
    QLineEdit,
    QPushButton,
    QGraphicsOpacityEffect,
)


class AvatarBadge(QLabel):
    def __init__(self, letter: str, accent: str) -> None:
        super().__init__(letter)
        self.setFixedSize(32, 32)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            f"""
            background-color: {accent};
            color: #FFFFFF;
            border-radius: 16px;
            font-weight: 600;
        """
        )


class MessageBubble(QFrame):
    def __init__(self, role: str, text: str = "", timestamp: str | None = None) -> None:
        super().__init__()
        self.setProperty("role", role)
        self._text_label = QLabel(text)
        self._text_label.setWordWrap(True)
        self._text_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self._timestamp_label = QLabel(timestamp or datetime.now().strftime("%H:%M"))
        self._timestamp_label.setObjectName("Timestamp")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)
        layout.addWidget(self._text_label)
        layout.addWidget(self._timestamp_label, alignment=Qt.AlignmentFlag.AlignRight)
        self._text_label.adjustSize()

    def append_text(self, text: str) -> None:
        self._text_label.setText(self._text_label.text() + text)
        self._text_label.adjustSize()

    def set_text(self, text: str) -> None:
        self._text_label.setText(text)
        self._text_label.adjustSize()

    def set_timestamp(self, timestamp: str | None = None) -> None:
        self._timestamp_label.setText(timestamp or datetime.now().strftime("%H:%M"))


class MessageRow(QWidget):
    def __init__(self, role: str, bubble: MessageBubble) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 6)
        layout.setSpacing(10)

        if role == "user":
            layout.addStretch()
            layout.addWidget(bubble, 0, Qt.AlignmentFlag.AlignRight)
            layout.addWidget(AvatarBadge("U", "#9D5CFF"))
        else:
            layout.addWidget(AvatarBadge("A", "#3B82F6"))
            layout.addWidget(bubble, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addStretch()


class TypingIndicator(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("TypingIndicator")
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)
        self._fade_anim: QPropertyAnimation | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        badge = AvatarBadge("A", "#3B82F6")
        layout.addWidget(badge)

        label = QLabel("ASTRA is thinking…")
        label.setStyleSheet("color: rgba(255,255,255,0.75); font-style: italic;")
        layout.addWidget(label)
        layout.addStretch()

    def show_indicator(self) -> None:
        if self._fade_anim:
            self._fade_anim.stop()
            self._fade_anim.deleteLater()
            self._fade_anim = None
        self.show()
        self._animate_opacity(self._opacity.opacity(), 1.0)

    def hide_indicator(self, immediate: bool = False) -> None:
        if immediate:
            self._opacity.setOpacity(0.0)
            self.hide()
            if self._fade_anim:
                self._fade_anim.stop()
                self._fade_anim.deleteLater()
                self._fade_anim = None
            return
        if not self.isVisible():
            return
        if self._fade_anim:
            self._fade_anim.stop()
            self._fade_anim.deleteLater()
        self._animate_opacity(self._opacity.opacity(), 0.0, hide_on_complete=True)

    def _animate_opacity(self, start: float, end: float, hide_on_complete: bool = False) -> None:
        anim = QPropertyAnimation(self._opacity, b"opacity", self)
        anim.setDuration(200)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        if hide_on_complete:
            anim.finished.connect(self.hide)
        anim.start()
        self._fade_anim = anim


class ChatWindow(QWidget):
    send_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ConversationArea")
        self._stream_bubble: MessageBubble | None = None
        self._scroll_anim: QPropertyAnimation | None = None

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.messages_widget = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_widget)
        self.messages_layout.setContentsMargins(24, 24, 24, 24)
        self.messages_layout.setSpacing(0)
        self.messages_layout.addStretch()
        self.typing_indicator = TypingIndicator()
        self.typing_indicator.hide()
        self.messages_layout.addWidget(self.typing_indicator)
        self.scroll_area.setWidget(self.messages_widget)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Send a message to ASTRA…")
        self.input_field.returnPressed.connect(self._emit_send)

        self.send_button = QPushButton("Send ▷")
        self.send_button.clicked.connect(self._emit_send)

        self.input_bar = QFrame()
        self.input_bar.setObjectName("InputBar")
        bar_layout = QHBoxLayout(self.input_bar)
        bar_layout.setContentsMargins(12, 6, 12, 6)
        bar_layout.setSpacing(8)
        bar_layout.addWidget(self.input_field, 1)
        bar_layout.addWidget(self.send_button)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        root.addWidget(self.scroll_area, 1)
        root.addWidget(self.input_bar, 0)

    # ------------------------------------------------------------------
    # Messaging helpers
    # ------------------------------------------------------------------
    def clear_messages(self) -> None:
        while self.messages_layout.count() > 2:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._stream_bubble = None
        self.hide_typing_indicator(immediate=True)

    def append_message(self, role: str, content: str, timestamp: str | None = None) -> MessageBubble:
        bubble = MessageBubble(role, content, timestamp)
        row = MessageRow(role, bubble)
        row.setProperty("role", role)
        insert_index = max(self.messages_layout.count() - 2, 0)
        self.messages_layout.insertWidget(insert_index, row)
        QTimer.singleShot(0, lambda: self._scroll_to_bottom(smooth=True))
        return bubble

    def start_stream(self, role: str = "astra", force_new: bool = False) -> MessageBubble:
        if force_new:
            self._stream_bubble = None
        if self._stream_bubble:
            return self._stream_bubble
        self._stream_bubble = self.append_message(role, "")
        return self._stream_bubble

    def append_stream_text(self, text: str) -> None:
        if not text:
            return
        bubble = self._stream_bubble or self.start_stream("astra")
        self.hide_typing_indicator()
        bubble.append_text(text)
        self._scroll_to_bottom(smooth=True)

    def complete_stream(self) -> None:
        if not self._stream_bubble:
            return
        self._stream_bubble.set_timestamp()
        self._stream_bubble = None
        self.hide_typing_indicator()
        self._scroll_to_bottom(smooth=True)

    def _scroll_to_bottom(self, smooth: bool = False) -> None:
        bar = self.scroll_area.verticalScrollBar()
        if smooth:
            if self._scroll_anim:
                self._scroll_anim.stop()
                self._scroll_anim.deleteLater()
            anim = QPropertyAnimation(bar, b"value", self)
            anim.setDuration(150)
            anim.setStartValue(bar.value())
            anim.setEndValue(bar.maximum())
            anim.start()
            self._scroll_anim = anim
        else:
            bar.setValue(bar.maximum())

    def show_typing_indicator(self) -> None:
        self.typing_indicator.show_indicator()
        self._scroll_to_bottom(smooth=True)

    def hide_typing_indicator(self, immediate: bool = False) -> None:
        self.typing_indicator.hide_indicator(immediate=immediate)

    def typing_indicator_visible(self) -> bool:
        return self.typing_indicator.isVisible()

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------
    def _emit_send(self) -> None:
        text = self.input_field.text().strip()
        if not text:
            return
        self.input_field.clear()
        self.send_requested.emit(text)
