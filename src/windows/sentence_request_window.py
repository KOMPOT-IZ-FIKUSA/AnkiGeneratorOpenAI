from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QTextEdit, QPushButton,
    QVBoxLayout, QMessageBox
)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt


class SentenceRequestWindow:
    def __init__(self, app):
        self.app = app

        self.window = QWidget()
        self.window.setWindowTitle("Sentence Generation")
        self.window.setFixedSize(800, 600)

        self.window.closeEvent = self.on_close

        self.title_font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        self.input_font = QFont("Segoe UI", 10)

        layout = QVBoxLayout(self.window)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        file = app.sav.get_file("Words Input Window.txt")

        # Source language
        self.source_label = QLabel("Source language that you speak:")
        self.source_label.setFont(self.title_font)
        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("e.g., English")
        self.source_input.setFont(self.input_font)
        self.source_input.setText(file.get("Source Language", ""))


        # Target language
        self.target_label = QLabel("Target language that you learn:")
        self.target_label.setFont(self.title_font)
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("e.g., Spanish")
        self.target_input.setFont(self.input_font)
        self.target_input.setText(file.get("Target Language", ""))

        # Comment
        self.comment_label = QLabel("Comment:")
        self.comment_label.setFont(self.title_font)

        self.comment_input = QTextEdit()
        self.comment_input.setPlaceholderText("e.g., Use word 'apple' in every sentence (8–12 words long).")
        self.comment_input.setFont(self.input_font)
        self.comment_input.setMinimumHeight(40)
        self.comment_input.setText(file.get("Comment", ""))

        # Apply button
        self.apply_button = QPushButton("Apply")
        self.apply_button.setFont(self.title_font)
        self.apply_button.clicked.connect(self.on_submit)

        # Add to layout
        layout.addWidget(self.source_label)
        layout.addWidget(self.source_input)
        layout.addWidget(self.target_label)
        layout.addWidget(self.target_input)
        layout.addWidget(self.comment_label)
        layout.addWidget(self.comment_input)
        layout.addWidget(self.apply_button, alignment=Qt.AlignmentFlag.AlignCenter)

        self.window.show()

    def pre_submit(self, save: bool):
        source_lang = self.source_input.text().strip()
        target_lang = self.target_input.text().strip()
        comment = self.comment_input.toPlainText().strip()

        if not source_lang or not target_lang:
            self.show_error("Prompt error", "Language is empty.", "Specify source language and target language.")
            return False
        else:
            if save:
                file = self.app.sav.get_file("Words Input Window.txt")
                file.set("Source Language", source_lang)
                file.set("Target Language", target_lang)
                file.set("Comment", comment)
            return True

    def on_close(self, event):
        if self.pre_submit(False):
            event.accept()
            self.app.show_appropriate_window()
        else:
            event.ignore()



    def show_error(self, label, message1, message2):
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle(label)
        box.setText(message1)
        box.setInformativeText(message2)
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()

    def on_submit(self):
        if self.pre_submit(True):
            self.window.close()


