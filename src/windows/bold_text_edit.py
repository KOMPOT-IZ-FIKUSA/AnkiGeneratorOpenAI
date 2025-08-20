import re

from PyQt6.QtGui import QTextCharFormat, QFont
from PyQt6.QtWidgets import (
    QTextEdit
)


class BoldTextEdit(QTextEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.installEventFilter(self)
        self.focus_event_callback = None

    def toggle_bold(self):
        cursor = self.textCursor()
        if not cursor.hasSelection():
            return

        start = cursor.selectionStart()
        end = cursor.selectionEnd()

        # Get the format of the first character in the selection
        temp_cursor = self.textCursor()
        temp_cursor.setPosition(start)
        temp_cursor.movePosition(temp_cursor.MoveOperation.Right, temp_cursor.MoveMode.KeepAnchor, 1)
        first_char_format = temp_cursor.charFormat()
        is_bold = first_char_format.fontWeight() == QFont.Weight.Bold

        # Now apply the opposite weight to the whole selection
        new_format = QTextCharFormat()
        new_format.setFontWeight(QFont.Weight.Normal if is_bold else QFont.Weight.Bold)

        cursor.setPosition(start)
        cursor.setPosition(end, cursor.MoveMode.KeepAnchor)
        cursor.mergeCharFormat(new_format)

    def get_clean_html(self) -> str:
        """Return string with only <b> preserved from QTextEdit HTML."""
        raw_html = self.toHtml()

        # Convert bold spans to <b> tags
        raw_html = re.sub(r'<span[^>]*font-weight:700[^>]*>', '<b>', raw_html)
        raw_html = re.sub(r'</span>', '</b>', raw_html)

        # Extract <body> content and strip other tags
        match = re.search(r"<body[^>]*>(.*?)</body>", raw_html, re.DOTALL)
        body = match.group(1).strip() if match else raw_html
        body = re.sub(r'<(?!(\/?b))[^>]+>', '', body)

        return body


    def eventFilter(self, obj, event):
        if event.type() == event.Type.FocusIn:
            if self.focus_event_callback:
                self.focus_event_callback(self)
        return super().eventFilter(obj, event)
