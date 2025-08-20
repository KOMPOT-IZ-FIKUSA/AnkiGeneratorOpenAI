import datetime
import os
import re

import gtts
from PyQt6.QtCore import QTimer, pyqtSignal, QObject, QThread
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QProgressBar
)
from PyQt6.QtWidgets import (
    QWidget, QLabel, QComboBox, QPushButton,
    QVBoxLayout, QSpacerItem, QSizePolicy
)
from gtts import gTTS

from src import connect_anki
from src.export_card import ExportCard
from src.windows.connect_window import ConnectionWindow


def remove_html_tags(text):
    clean = re.compile(r'<.*?>')
    return re.sub(clean, '', text)
def generate_audio(sentence, lang):
    sentence = remove_html_tags(sentence)
    timestamp = datetime.datetime.now().timestamp()
    path = f"Anki Generator Data\\Audio\\{timestamp}.mp3"
    os.makedirs("Anki Generator Data\\Audio", exist_ok=True)
    tts = gTTS(text=sentence, lang=lang)
    tts.save(path)
    return path


def upload_audio_get_tag(audio_file_path):
    return f"[sound:{connect_anki.upload_file(audio_file_path)}]"
def upload_image_get_tag(image_file_path):
    if not image_file_path:
        return ""
    else:
        return f'<img style="max-width: 30%; max-height: 30%;" src="{connect_anki.upload_file(image_file_path)}"><br>'

def export_card(card: ExportCard, deck_name, audio_lang):
    connect_anki.ensure_reverse_model_exists()

    target_word_audio_path = generate_audio(card.target_word, audio_lang)
    target_sentence_audio_path = generate_audio(card.target_sentence, audio_lang)

    target_word_audio_tag = upload_audio_get_tag(target_word_audio_path)
    target_sentence_audio_tag = upload_audio_get_tag(target_sentence_audio_path)
    image_tag = upload_image_get_tag(card.image)


    source_sentence_content = f"{image_tag}{card.source_sentence}"
    target_sentence_content = f"{target_sentence_audio_tag}<br>{card.target_sentence}"
    source_word_content = f"{image_tag}{card.source_word}"
    target_word_content = f"{target_word_audio_tag}<br>{card.target_word}"


    connect_anki.add_note(source_word_content, target_word_content, deck_name, ["auto-generated", "auto-generated-word"])
    connect_anki.add_note(source_sentence_content, target_sentence_content, deck_name, ["auto-generated", "auto-generated-sentence"])


class ExportWorker(QObject):
    progress = pyqtSignal(int)
    done = pyqtSignal()
    error = pyqtSignal()

    def __init__(self, cards, deck_name, target_lang):
        super().__init__()
        self.cards = cards
        self.index = 0
        self.deck_name = deck_name
        self.target_lang = target_lang

    def run(self):
        for index, card in enumerate(self.cards):
            if not card.exported:
                try:
                    export_card(card, self.deck_name, self.target_lang)
                except Exception:
                    self.error.emit()
                    return
            self.progress.emit(index)
        self.done.emit()




class AnkiImportWindow:
    def __init__(self, app):

        self.app = app

        self.window = QWidget()
        self.window.setWindowTitle("Anki Import")
        self.window.setFixedSize(800, 600)

        self.title_font = QFont("Segoe UI", 18, QFont.Weight.Bold)
        self.input_font = QFont("Segoe UI", 12)

        layout = QVBoxLayout(self.window)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)

        title = QLabel("Import Card to Anki")
        title.setFont(self.title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Deck selector
        deck_label = QLabel("Choose deck:")
        deck_label.setFont(self.input_font)
        self.deck_combo = QComboBox()
        self.deck_combo.setFont(self.input_font)
        layout.addWidget(deck_label)
        layout.addWidget(self.deck_combo)

        file = self.app.sav.get_file("Words Input Window.txt")
        chosen_target_lang = file.get("Target Language", "")

        self.audio_lang_label = QLabel(f"Select target language for audio ({chosen_target_lang}):")
        self.audio_lang_label.setFont(self.title_font)
        layout.addWidget(self.audio_lang_label)

        self.lang_combo = QComboBox()
        self.lang_combo.setFont(self.input_font)
        for contraction, name in gtts.lang.tts_langs().items():
            self.lang_combo.addItem(f"{contraction} - {name}")
        layout.addWidget(self.lang_combo)

        # Progress bar
        self.progress_label = QLabel("")
        self.progress_label.setFont(self.input_font)
        layout.addWidget(self.progress_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        layout.addSpacerItem(QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # Import button
        self.import_button = QPushButton("Import to Anki")
        self.import_button.setFont(self.input_font)
        self.import_button.setFixedHeight(40)
        self.import_button.setStyleSheet("""
            QPushButton {
                background-color: #28A745;
                color: white;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.import_button.clicked.connect(self.on_import_clicked)

        self.new_words_button = QPushButton("New word list")
        self.new_words_button.setFont(self.input_font)
        self.new_words_button.setFixedHeight(40)
        self.new_words_button.setStyleSheet("""
            QPushButton {
                background-color: #0078D7;
                color: white;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #005A9E;
            }
        """)
        self.new_words_button.hide()
        self.new_words_button.clicked.connect(self.on_click_new_words)


        layout.addWidget(self.import_button)
        layout.addWidget(self.new_words_button)

        self.load_decks()
        self.restore_from_save()

        self.window.show()

        self.window.closeEvent = self.on_close

        QTimer.singleShot(500, self.on_startup)

        self.thread = None
        self.worker = None




    def restore_from_save(self):
        file = self.app.sav.get_file("Export.txt")
        last_used_deck = file.get("Last Export Deck", "")
        if last_used_deck:
            found_index = self.deck_combo.findText(last_used_deck, Qt.MatchFlag.MatchFixedString)
            if found_index >= 0:
                self.deck_combo.setCurrentIndex(found_index)
        last_used_lang = file.get("Sound Language", "")
        if last_used_lang:
            found_index = self.lang_combo.findText(last_used_lang, Qt.MatchFlag.MatchFixedString)
            if found_index >= 0:
                self.lang_combo.setCurrentIndex(found_index)

    def on_startup(self):
        if not connect_anki.check_connection():
            self.window.close()
            self.app.window = ConnectionWindow(self.app)

    def on_close(self, event):
        file = self.app.sav.get_file("Export.txt")
        file.set("Last Export Deck", self.deck_combo.currentText())
        file.set("Sound Language", self.lang_combo.currentText())
        self.app.sav.save_all()
        event.accept()

    def load_decks(self):
        try:
            decks = connect_anki.invoke("deckNames")
            self.deck_combo.clear()
            self.deck_combo.addItems(decks)
        except Exception:
            self.deck_combo.addItem("Failed to load decks")

    def on_import_clicked(self):
        if not connect_anki.check_connection():
            self.window.close()
            self.app.window = ConnectionWindow(self.app)
            return

        deck_name = self.deck_combo.currentText()
        block_name, block = self.app.get_or_create_current_block()
        cards = block.cards

        if not cards:
            self.progress_label.setText("No cards to import.")
            return

        # Disable import button to prevent re-entry
        self.import_button.setEnabled(False)

        self.progress_bar.setMaximum(len(cards))
        self.progress_bar.setValue(0)
        self.progress_label.setText(f"Importing 1 of {len(cards)} cards...")

        # Setup worker and thread
        self.thread = QThread()
        sound_lang = self.lang_combo.currentText().split(" - ")[0]
        self.worker = ExportWorker(cards, deck_name, sound_lang)
        self.worker.moveToThread(self.thread)

        # Connect signals
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.error.connect(self.on_error)
        self.worker.done.connect(self.thread.quit)
        self.worker.done.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.thread.start()


    def on_progress(self, index):
        total = self.progress_bar.maximum()
        self.progress_bar.setValue(index + 1)
        self.progress_label.setText(f"Importing {index + 1} of {total} cards...")

        block_name, block = self.app.get_or_create_current_block()
        block.cards[index].exported = True
        block.save_to_file(self.app.sav.get_file(block_name))
        self.app.sav.save_all()

    def are_all_exported(self):
        block_name, block = self.app.get_or_create_current_block()
        return all([card.exported for card in block.cards])

    def on_done(self):
        self.progress_label.setText("Import complete!")
        self.import_button.hide()
        self.new_words_button.show()
        self.app.start_new_block()

    def on_error(self):
        self.progress_label.setText("Error occurred during import.")
        self.import_button.setEnabled(True)

    def on_click_new_words(self):
        self.window.close()
        self.app.show_appropriate_window()