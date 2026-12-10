from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


def label(text: str = "", style: str = "", *, wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(style)
    widget.setWordWrap(wrap)
    return widget


def heading(layout: QVBoxLayout, title: str, description: str):
    layout.addWidget(label(title, "pageTitle"))
    layout.addWidget(label(description, "muted", wrap=True))


def card() -> QFrame:
    frame = QFrame()
    frame.setObjectName("card")
    return frame
