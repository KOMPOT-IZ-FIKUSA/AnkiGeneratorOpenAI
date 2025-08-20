from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QCheckBox,
    QScrollArea, QGridLayout, QSpacerItem, QSizePolicy
)

from src.export_card import ExportCard
from src.generated_block import GeneratedBlock
from src.windows.sentence_request_window import SentenceRequestWindow


class WordsInputWindow:
    def __init__(self, app):
        self.app = app

        self.max_inputs_count = 20

        self.input_fields = []
        self.checkboxes = []
        self.row_count = 0

        self.window = QWidget()
        self.window.setWindowTitle("Word Selection")
        self.window.setFixedSize(800, 600)

        self.title_font = QFont("Segoe UI", 18, QFont.Weight.Bold)
        self.input_font = QFont("Segoe UI", 12)

        self.main_layout = QVBoxLayout(self.window)
        self.main_layout.setContentsMargins(30, 30, 30, 30)
        self.main_layout.setSpacing(10)

        title = QLabel("Enter words and select them")
        title.setFont(self.title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(title)

        # Scrollable table
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.table_widget = QWidget()
        self.grid_layout = QGridLayout(self.table_widget)
        self.grid_layout.setHorizontalSpacing(20)
        self.grid_layout.setVerticalSpacing(10)

        # Column headers
        self.grid_layout.addWidget(self._header_label("Word"), 0, 0)
        self.grid_layout.addWidget(self._header_label("Generate sentence"), 0, 1)

        self.scroll_area.setWidget(self.table_widget)
        self.main_layout.addWidget(self.scroll_area, stretch=1)

        # Bold "Request:" label
        self.request_title_label = QLabel("Request:")
        self.request_title_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.main_layout.addWidget(self.request_title_label)

        # Multiline content label
        self.request_content_label = QLabel("Line one\nLine two\nLine three")
        self.request_content_label.setFont(QFont("Segoe UI", 12))
        self.request_content_label.setWordWrap(True)
        self.main_layout.addWidget(self.request_content_label)

        # Spacer
        self.main_layout.addSpacerItem(QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # Submit / Cancel / Edit buttons
        button_layout = QHBoxLayout()
        self.submit_button = QPushButton("Submit")
        self.edit_button = QPushButton("Edit request")
        self.cancel_button = QPushButton("Cancel")

        for btn in (self.submit_button, self.edit_button, self.cancel_button):
            btn.setFont(self.input_font)
            btn.setFixedWidth(150)

        self.submit_button.setStyleSheet("""
            QPushButton {
                background-color: #4A90E2;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #357ABD;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
                color: #666666;
            }
        """)
        self.edit_button.setStyleSheet("""
            QPushButton {
                background-color: #FFA500;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #E69500;
            }
        """)
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #777;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #555;
            }
        """)

        button_layout.addWidget(self.submit_button)
        button_layout.addWidget(self.edit_button)
        button_layout.addWidget(self.cancel_button)
        self.main_layout.addLayout(button_layout)

        self.submit_button.clicked.connect(self.on_submit)
        self.edit_button.clicked.connect(self.open_edit_prompt)
        self.cancel_button.clicked.connect(self.window.close)

        self.window.show()

        self.open_edit_prompt_if_necessary()
        self.display_prompt()

        self.restore_from_save()

        self.window.closeEvent = self.on_close

    def restore_from_save(self):

        file = self.app.sav.get_file("status.txt")
        current_block = file.get("Current Block", "None")
        block_data = self.app.sav.get_file(current_block)
        block = GeneratedBlock()
        block.from_file(block_data)

        while self.row_count < len(block.cards):
            self.add_row(False)

        while self.row_count > len(block.cards):
            self.remove_row()

        for i in range(len(block.cards)):
            self.input_fields[i].setText(block.cards[i].input_word)

        if self.row_count < self.max_inputs_count:
            self.add_row(True)

        self.display_prompt()

    def _header_label(self, text):
        label = QLabel(text)
        label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    def add_row(self, focus):
        word_input = QLineEdit()
        word_input.setFont(self.input_font)
        word_input.setPlaceholderText(f"Word {self.row_count + 1}")
        word_input.textEdited.connect(self.on_text_edited)
        checkbox = QCheckBox()
        checkbox.setChecked(True)
        checkbox.clicked.connect(self.on_checkbox_clicked)

        self.input_fields.append(word_input)
        self.checkboxes.append(checkbox)

        self.grid_layout.addWidget(word_input, self.row_count + 1, 0)
        self.grid_layout.addWidget(checkbox, self.row_count + 1, 1, alignment=Qt.AlignmentFlag.AlignCenter)

        self.row_count += 1

        if focus:
            QTimer.singleShot(100, lambda: self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().maximum()))

    def remove_row(self):
        if self.row_count == 0:
            return  # Nothing to remove

        # Get the last widgets
        word_input = self.input_fields.pop()
        checkbox = self.checkboxes.pop()

        # Remove widgets from layout and delete them
        self.grid_layout.removeWidget(word_input)
        word_input.deleteLater()

        self.grid_layout.removeWidget(checkbox)
        checkbox.deleteLater()

        self.row_count -= 1

    def on_text_edited(self):
        # Add new row if last input is edited and not empty
        if self.input_fields and self.input_fields[-1].text().strip():
            sender = self.window.sender()
            if sender == self.input_fields[-1]:
                self.add_row(True)

        self.display_prompt()

    def on_checkbox_clicked(self):
        self.display_prompt()

    def get_entered_words(self):
        checked = []
        unchecked = []
        for input_field, checkbox in zip(self.input_fields, self.checkboxes):
            input_field: QLineEdit
            s = input_field.text().strip()
            if s:
                if  checkbox.isChecked():
                    checked.append(s)
                else:
                    unchecked.append(s)
        return checked, unchecked

    def display_prompt(self):
        success, prompt, words = self.compose_prompt()
        self.request_content_label.setText(prompt)
        self.app.sav.save_all()

        checked, unchecked = self.get_entered_words()
        total = len(checked) + len(unchecked)
        self.submit_button.setEnabled(total > 0)

    def create_cards_from_response(self, words, multiline_response):
        cards = []
        response_lines = multiline_response.split("\n")
        for rl, input_word in zip(response_lines, words):
            card = ExportCard()
            card.input_word = input_word

            parts = rl.split("\",\"")
            if len(parts) != 4:
                continue

            card.target_word = parts[0][1:]
            card.source_word = parts[1]
            card.target_sentence = parts[2]
            card.source_sentence = parts[3][:-1]
            cards.append(card)
        return cards

    def on_submit(self):

        checked_words, unchecked_words = self.get_entered_words()
        if len(checked_words) + len(unchecked_words) == 0:
            return

        if not self.app.check_openai():
            self.window.close()
            return

        block_name, block = self.app.get_or_create_current_block()
        block.cards = []

        if len(checked_words) > 0:
            success, prompt, words = self.compose_prompt()
            response = self.app.openai_client.string_request(prompt)
            block.cards = self.create_cards_from_response(checked_words, response)

        if len(unchecked_words) > 0:
            for word in unchecked_words:
                card = ExportCard()
                card.input_word = word
                card.target_word = word
                card.source_word = word
                card.target_sentence = word
                card.source_sentence = word
                block.cards.append(card)

        block.words_confirmed = True
        block_file = self.app.sav.get_file(block_name)
        block.save_to_file(block_file)

        self.app.sav.save_all()
        self.window.close()
        self.app.show_appropriate_window()


    def open_edit_prompt(self):
        self.app.window = SentenceRequestWindow(self.app)
        self.window.close()

    def on_prompt_change_callback(self):
        self.display_prompt()

    def open_edit_prompt_if_necessary(self):
        file = self.app.sav.get_file("Words Input Window.txt")
        target_lang = file.get("Target Language", "")
        source_lang = file.get("Source Language", "")
        if not target_lang or not source_lang:
            self.open_edit_prompt()

    def compose_prompt(self):
        file = self.app.sav.get_file("Words Input Window.txt")
        target_lang = file.get("Target Language", "")
        source_lang = file.get("Source Language", "")
        comment = file.get("Comment", "")

        checked_words = self.get_entered_words()[0]

        if not checked_words:
            return False, "No words entered.", []

        prompt = (f"Create sentences in {target_lang} and {source_lang} for every expression from the list"
                  f" in a csv format. No header. Give me only the CSV output, no explanation, no formatting, no backticks. Format each line:\n"
                  f"\"Expression {target_lang}\",\"Expression translated to {source_lang}\",\"Sentence {target_lang}\",\"Sentence translated to {source_lang}\"\n"
                  f"Use <b> html tag to highlight a part of the target expression in a sentence in both {source_lang} and {target_lang}. ")
        prompt += comment + "\n"
        prompt += "Expressions: " + ", ".join(checked_words)
        return True, prompt, checked_words

    def on_close(self, event):

        block_name, block = self.app.get_or_create_current_block()

        if block.words_confirmed:
            event.accept()
            return

        block.cards = []
        for field in self.input_fields:
            text = field.text().strip()
            if text:
                card = ExportCard()
                card.input_word = text
                block.cards.append(card)

        block_file = self.app.sav.get_file(block_name)
        block.save_to_file(block_file)
        self.app.sav.save_all()

        event.accept()
