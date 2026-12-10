import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QLineEdit


EDITABLE_TIME = re.compile(r"([0-9:]{0,11})([.,][0-9]{0,3})?\Z")
COMPLETE_TIME = re.compile(r"[0-9]{1,5}:[0-9]{2}:[0-9]{2}(?:[.,][0-9]{1,3})?\Z")


class TimeValidator(QValidator):
    def validate(self, text, position):
        match = EDITABLE_TIME.fullmatch(text)
        if not match or text.count(":") > 2:
            return self.State.Invalid, text, position

        clock, fraction = match.groups()
        if position == len(text):
            parts = clock.split(":")
            while len(parts) < 3 and len(parts[-1]) >= 2:
                part = parts.pop()
                parts.extend((part[:2], part[2:]))
            text = ":".join(parts) + (fraction or "")
            position = len(text)

        state = self.State.Acceptable if COMPLETE_TIME.fullmatch(text) else self.State.Intermediate
        return state, text, position


class TimeField(QLineEdit):
    def __init__(self):
        super().__init__()
        self._prefilled = False
        self.setPlaceholderText("HH:MM:SS")
        self.setMaxLength(15)
        self.setValidator(TimeValidator(self))
        self.textChanged.connect(self.clear_prefill_flag)

    def prefill(self, value: str):
        self.setText(value)
        self._prefilled = True

    def clear_prefill_flag(self):
        self._prefilled = False

    def mousePressEvent(self, event):
        if self._prefilled and event.button() == Qt.MouseButton.LeftButton:
            self.clear()
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        position = self.cursorPosition()
        text = self.text()
        if not self.hasSelectedText():
            if event.text() == ":":
                if text[position:position + 1] == ":":
                    self.setCursorPosition(position + 1)
                    return
                if text[position - 1:position] == ":":
                    return
            if event.key() == Qt.Key.Key_Backspace and position >= 2 and text[position - 1:position] == ":":
                if position == len(text):
                    self.setSelection(position - 2, 2)
                else:
                    self.setCursorPosition(position - 1)
        super().keyPressEvent(event)
