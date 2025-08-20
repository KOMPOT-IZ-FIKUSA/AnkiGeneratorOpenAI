import requests
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QLabel, QWidget, QVBoxLayout, QLineEdit,
    QPushButton, QFormLayout, QSpacerItem, QSizePolicy,
    QDialog, QHBoxLayout, QMessageBox
)
from openai import AuthenticationError, APIConnectionError

from src.connect_openai import MyOpenAIClient


class ApiKeyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set API Key")
        self.setModal(True)
        self.api_key = None

        layout = QVBoxLayout()

        layout.addWidget(QLabel("Enter your OpenAI API key:"))

        self.input_field = QLineEdit()
        self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_field.setPlaceholderText("API key...")
        layout.addWidget(self.input_field)

        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        cancel_button = QPushButton("Cancel")
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        save_button.clicked.connect(self.accept)
        cancel_button.clicked.connect(self.reject)

        self.setLayout(layout)

    def get_api_key(self):
        return self.input_field.text()


class ConnectionWindow:
    def __init__(self, app):
        self.app = app
        file = app.sav.get_file("connection.txt")

        # Main window
        self.window = QWidget()
        self.window.setWindowTitle("Connection Settings")
        self.window.resize(800, 600)

        # Main layout
        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(50, 50, 50, 50)
        self.main_layout.setSpacing(30)

        # Title label
        self.title_label = QLabel("Connect to Server")
        self.title_font = QFont("Segoe UI", 24, QFont.Weight.Bold)
        self.title_label.setFont(self.title_font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.title_label)

        # Form layout
        self.form_layout = QFormLayout()
        self.form_layout.setHorizontalSpacing(20)
        self.form_layout.setVerticalSpacing(20)

        self.input_font = QFont("Segoe UI", 14)

        # IP Input
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("Enter IP address")
        self.ip_input.setFont(self.input_font)
        self.ip_input.setFixedWidth(400)
        self.ip_input.setText(file.get("Anki Connect Ip", "127.0.0.1"))

        # Port Input
        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("Enter port")
        self.port_input.setFont(self.input_font)
        self.port_input.setFixedWidth(400)
        self.port_input.setText(file.get("Anki Connect Port", "8765"))

        # Set API Key Button
        self.api_key_button = QPushButton("Set API Key")
        self.api_key_button.setFont(self.input_font)
        self.api_key_button.setFixedWidth(400)
        self.api_key_button.clicked.connect(self.open_api_key_dialog)

        # Add to form
        self.form_layout.addRow("AnkiConnect IP:", self.ip_input)
        self.form_layout.addRow("AnkiConnect Port:", self.port_input)
        self.form_layout.addRow("OpenAI API Key:", self.api_key_button)

        self.form_container = QWidget()
        self.form_container.setLayout(self.form_layout)
        self.form_container.setFixedWidth(600)
        self.main_layout.addWidget(self.form_container, alignment=Qt.AlignmentFlag.AlignCenter)

        # Spacer
        self.main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # Connect button
        self.connect_button = QPushButton("Connect")
        self.connect_button.setFont(QFont("Segoe UI", 14))
        self.connect_button.setFixedWidth(200)
        self.connect_button.setStyleSheet("""
            QPushButton {
                background-color: #0078D7;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #005A9E;
            }
        """)
        self.main_layout.addWidget(self.connect_button, alignment=Qt.AlignmentFlag.AlignCenter)

        self.connect_button.clicked.connect(self.on_connect_pressed)

        # Set layout
        self.window.setLayout(self.main_layout)
        self.window.show()

    def open_api_key_dialog(self):
        dialog = ApiKeyDialog(self.window)
        if dialog.exec():
            key = dialog.get_api_key()
            self.app.sav.get_file("connection.txt").set("OpenAI API Key", key)

    def on_connect_pressed(self):
        ip = self.ip_input.text()
        port = self.port_input.text()
        api_key = self.app.sav.get_file("connection.txt").get("OpenAI API Key", "").strip()

        anki_error = False
        try:
            response = requests.post('http://localhost:8765', json={
                'action': "version",
                'version': 6,
                'params': {}
            }, timeout=0.1).json()
            if "error" in response and response["error"] is not None:
                anki_error = True
        except Exception as e:
            anki_error = True

        if anki_error:
            self.show_anki_error()
            return

        openai_client = None
        try:
            openai_client = MyOpenAIClient(api_key)
        except AuthenticationError:
            if api_key:
                self.show_openai_error("Your OpenAI API key is invalid or expired.", "Set a correct API key.")
            else:
                self.show_openai_error("Empty OpenAI API key.", "Set a correct API key.")
        except (APIConnectionError, requests.exceptions.ConnectionError):
            self.show_no_internet_error()
        except Exception as e:
            print(f"Unexpected error: {e}")

        if openai_client:
            file = self.app.sav.get_file("connection.txt")
            file.set("Anki Connect Ip", self.ip_input.text())
            file.set("Anki Connect Port", self.port_input.text())

            self.app.sav.save_all()

            self.app.openai_client = openai_client

            self.app.show_appropriate_window()
            self.window.close()


    def show_anki_error(self):
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("AnkiConnect Error")
        box.setText("Failed to connect to AnkiConnect.")
        box.setInformativeText("Make sure Anki is running and the AnkiConnect plugin is installed and enabled.")
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()


    def show_no_internet_error(self):
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Connection Error")
        box.setText("Failed to connect to OpenAI servers.")
        box.setInformativeText("Check your internet connection.")
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()

    def show_openai_error(self, message1, message2):
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("OpenAI Connection Error")
        box.setText(message1)
        box.setInformativeText(message2)
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()
