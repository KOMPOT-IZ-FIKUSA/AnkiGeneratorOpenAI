from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout
)

from src.windows.bold_text_edit import BoldTextEdit


class SentencesInputWindow:
    def __init__(self, app):
        self.app = app

        self.cards = []

        self.current_index = 0

        # ---- UI ----
        self.window = QWidget()
        self.window.setWindowTitle("Review Sentences & Image Prompts")
        self.window.setFixedSize(800, 600)

        self.title_font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        self.label_font = QFont("Segoe UI", 11)

        self.layout = QVBoxLayout(self.window)
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(2)

        title = QLabel("Review each sentence and image prompt")
        title.setFont(self.title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(title)

        file = self.app.sav.get_file("Words Input Window.txt")
        chosen_source_lang = file.get("Source Language", "")
        chosen_target_lang = file.get("Target Language", "")

        # Target / Source words (read-only)
        self.target_word_label = self._field_label(f"Target Word ({chosen_target_lang})")
        self.target_word_edit = BoldTextEdit()
        self.target_word_edit.setFont(self.label_font)
        self.target_word_edit.focus_event_callback = self._on_bold_text_edit_focus

        self.source_word_label = self._field_label(f"Source Word ({chosen_source_lang})")
        self.source_word_edit = BoldTextEdit()
        self.source_word_edit.setFont(self.label_font)
        self.source_word_edit.focus_event_callback = self._on_bold_text_edit_focus

        # Editable sentences (rich text to preserve <b>)
        self.target_sentence_label = self._field_label(f"Target Sentence ({chosen_target_lang})")
        self.target_sentence_edit = BoldTextEdit()
        self.target_sentence_edit.setAcceptRichText(True)
        self.target_sentence_edit.setFont(self.label_font)
        self.target_sentence_edit.focus_event_callback = self._on_bold_text_edit_focus

        self.source_sentence_label = self._field_label(f"Source Sentence ({chosen_source_lang})")
        self.source_sentence_edit = BoldTextEdit()
        self.source_sentence_edit.setAcceptRichText(True)
        self.source_sentence_edit.setFont(self.label_font)
        self.source_sentence_edit.focus_event_callback = self._on_bold_text_edit_focus


        for w in [
            self.target_word_label, self.target_word_edit,
            self.source_word_label, self.source_word_edit,
            self.target_sentence_label, self.target_sentence_edit,
            self.source_sentence_label, self.source_sentence_edit,
        ]:
            self.layout.addWidget(w)

        # Buttons layout
        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setSpacing(12)

        self.toggle_bold_button = QPushButton("𝐁")

        self.prev_button = QPushButton("← Previous")
        self.next_button = QPushButton("Next →")
        self.finish_button = QPushButton("✅ Finish")
        self.toggle_image_generation_button = QPushButton("Generate Image? ◉")
        self.delete_button = QPushButton("🗑️ Delete Card")

        self.toggle_bold_button.setFont(QFont("Segoe UI", 15, QFont.Weight.Medium))
        self.toggle_bold_button.setFixedHeight(36)
        self.toggle_bold_button.setStyleSheet("""
                QPushButton {
                    background-color: #fff;
                    color: #000;
                    border: 1px solid black;
                    border-radius: 8px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background-color: #DDD;
                }
            """)

        # Style all buttons
        for b in (self.prev_button, self.next_button, self.finish_button, self.delete_button, self.toggle_image_generation_button):
            b.setFont(QFont("Segoe UI", 10, QFont.Weight.Medium))
            b.setFixedHeight(36)
            b.setStyleSheet("""
                QPushButton {
                    background-color: #4A90E2;
                    color: white;
                    border-radius: 8px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background-color: #357ABD;
                }
                QPushButton:disabled {
                    background-color: #CCCCCC;
                    color: #666666;
                }
            """)

        self.toggle_bold_button.clicked.connect(self._toggle_bold)
        self.prev_button.clicked.connect(self._go_prev)
        self.next_button.clicked.connect(self._go_next)
        self.finish_button.clicked.connect(self._finish)
        self.delete_button.clicked.connect(self._delete_current_card)
        self.toggle_image_generation_button.clicked.connect(self._on_toggle_image_gen)

        self.buttons_layout.addWidget(self.toggle_bold_button)
        self.buttons_layout.addStretch()
        self.buttons_layout.addWidget(self.prev_button)
        self.buttons_layout.addWidget(self.next_button)
        self.buttons_layout.addStretch()
        self.buttons_layout.addWidget(self.delete_button)
        self.buttons_layout.addWidget(self.toggle_image_generation_button)
        self.buttons_layout.addWidget(self.finish_button)

        # Add some space before buttons
        self.layout.addSpacing(12)
        self.layout.addLayout(self.buttons_layout)

        self.window.show()

        self.restore_from_save()

        self.window.closeEvent = self.on_close

    def _toggle_bold(self):
        for text_edit in [self.target_word_edit, self.source_word_edit, self.source_sentence_edit, self.target_sentence_edit]:
            if text_edit.textCursor().hasSelection():
                text_edit.toggle_bold()

    def _on_bold_text_edit_focus(self, focused_text_edit):
        for text_edit in [self.target_word_edit, self.source_word_edit, self.source_sentence_edit, self.target_sentence_edit]:
            if text_edit != focused_text_edit:
                cursor = text_edit.textCursor()
                cursor.clearSelection()
                text_edit.setTextCursor(cursor)
    def _on_toggle_image_gen(self):
        self._save_current()
        card = self.cards[self.current_index]
        card.do_generate_image = not card.do_generate_image
        self._update_current_card_view()

    def _delete_current_card(self):
        self.cards.pop(self.current_index)
        if self.current_index == len(self.cards):
            self.current_index -= 1

        if not self.cards:
            # Push an empty block object
            self.app.start_new_block()
            self.app.sav.save_all()
            self.window.close()
            self.app.show_appropriate_window()
            return

        self._update_current_card_view()

    def restore_from_save(self):
        block_name, block = self.app.get_or_create_current_block()

        if len(block.cards) == 0:
            self.app.start_new_block()
            self.window.close()
            self.app.show_appropriate_window()
            return

        self.cards = block.cards
        self.current_index = 0
        self._update_current_card_view()

    def on_close(self, event):
        if len(self.cards) > 0:
            self._save_current()
        self.save_all()
        event.accept()

    def save_all(self):
        block_name, block = self.app.get_or_create_current_block()
        file = self.app.sav.get_file(block_name)
        block.cards = self.cards
        block.save_to_file(file)
        self.app.sav.save_all()

    def _field_label(self, text):
        label = QLabel(text)
        label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        return label

    def _save_current(self):
        if len(self.cards) == 0:
            return
        card = self.cards[self.current_index]
        card.target_word = self.target_word_edit.toPlainText()
        card.source_word = self.source_word_edit.toPlainText()
        card.target_sentence = self.target_sentence_edit.get_clean_html()
        card.source_sentence = self.source_sentence_edit.get_clean_html()

    def _update_current_card_view(self):
        if len(self.cards) == 0:
            self.window.close()
            self.app.sav.save_all()
            self.app.show_appropriate_window()
            raise Exception("Trying to update view with 0 cards.")


        card = self.cards[self.current_index]

        self.target_word_edit.setText(card.target_word)
        self.source_word_edit.setText(card.source_word)

        self.target_sentence_edit.setHtml(card.target_sentence)
        self.source_sentence_edit.setHtml(card.source_sentence)
        #self.image_prompt_edit.setHtml(card.image_prompt)

        self.prev_button.setEnabled(self.current_index > 0)
        self.next_button.setEnabled(self.current_index < len(self.cards) - 1)
        self.finish_button.setEnabled(self.current_index == len(self.cards) - 1)

        if card.do_generate_image:
            self.toggle_image_generation_button.setText("🛑 Turn Off Image Generation")
        else:
            self.toggle_image_generation_button.setText("🔄 Turn On Image Generation")

    def _go_next(self):
        self._save_current()
        if self.current_index < len(self.cards) - 1:
            self.current_index += 1
            self._update_current_card_view()

    def _go_prev(self):
        self._save_current()
        if self.current_index > 0:
            self.current_index -= 1
            self._update_current_card_view()

    def _finish(self):
        self._save_current()

        block_name, block = self.app.get_or_create_current_block()
        file = self.app.sav.get_file(block_name)

        block.cards = self.cards
        block.sentences_confirmed = True

        block.save_to_file(file)
        self.app.sav.save_all()

        self.window.close()
        self.app.show_appropriate_window()

