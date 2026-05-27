"""Chat bubble widget — scrollable conversation display."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy,
    QVBoxLayout, QWidget,
)


class ChatBubble(QFrame):
    """A single chat bubble."""

    COLORS = {
        "user": ("#0078D4", "#FFFFFF"),       # Blue bg, white text
        "assistant": ("#E8E8E8", "#1A1A1A"),  # Light grey bg, dark text
        "system": ("#FFF3CD", "#856404"),      # Yellow bg, dark text
        "tool": ("#E3F2FD", "#1565C0"),        # Light blue bg, blue text
    }

    def __init__(self, role, text):
        super().__init__()
        self.bubble_role = role  # store for save
        bg, fg = self.COLORS.get(role, ("#E8E8E8", "#1A1A1A"))

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(f"""
            ChatBubble {{
                background-color: {bg};
                border-radius: 8px;
                padding: 4px;
            }}
        """)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setMaximumWidth(400)
        label.setFont(QFont("Microsoft YaHei", 10))
        label.setStyleSheet(f"color: {fg}; padding: 6px 10px;")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)

        if role == "user":
            layout.addStretch()
            layout.addWidget(label)
        else:
            layout.addWidget(label)
            layout.addStretch()


class ChatWidget(QScrollArea):
    """Scrollable conversation history with chat bubbles."""

    MAX_MESSAGES = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea { border: none; background: #FAFAFA; }")

        container = QWidget()
        self._layout = QVBoxLayout(container)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._layout.addStretch()
        self.setWidget(container)

    def add_message(self, role, text):
        """Add a message bubble to the chat. Prunes oldest messages when over limit."""
        item = self._layout.takeAt(self._layout.count() - 1)  # remove stretch
        bubble = ChatBubble(role, text)
        self._layout.addWidget(bubble)
        self._layout.addStretch()

        # Prune oldest messages if over the limit (layout: bubbles + 1 stretch at end)
        while self._layout.count() - 1 > self.MAX_MESSAGES:
            old = self._layout.takeAt(0)
            if old.widget():
                old.widget().deleteLater()

        from PyQt6.QtCore import QTimer
        QTimer.singleShot(50, self._scroll_bottom)

    def _scroll_bottom(self):
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear(self):
        """Clear all messages."""
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
