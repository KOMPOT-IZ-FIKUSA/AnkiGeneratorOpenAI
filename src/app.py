import time

import requests

from src import saving
from src.connect_openai import MyOpenAIClient
from src.generated_block import GeneratedBlock
from src.windows.anki_import_window import AnkiImportWindow
from src.windows.connect_window import ConnectionWindow
from src.windows.image_generation_window import ImageGenerationWindow
from src.windows.sentences_input_window import SentencesInputWindow
from src.windows.words_input_window import WordsInputWindow


def try_connect(sav):
    try:
        file = sav.get_file("connection.txt")
        ip = file.get("Anki Connect Ip", "")
        port = file.get("Anki Connect Port", "")

        api_key = file.get("OpenAI API Key", "")
        if not api_key or not ip or not port:
            return None


        response = requests.post('http://localhost:8765', json={
            'action': "version",
            'version': 6,
            'params': {}
        }, timeout=0.1).json()
        if "error" in response and response["error"] is not None:
            return None

        client = MyOpenAIClient(api_key)
        return client
    except:
        return None

class App:
    def __init__(self):
        self.window = None
        self.sav = saving.Saving()
        self.sav.load_all()
        self.openai_client = None


    def get_or_create_current_block(self):
        file = self.sav.get_file("status.txt")
        current_block = file.get("Current Block", "None")
        if current_block == "None":
            # Create a block
            block = GeneratedBlock()

            timestamp = time.time_ns()
            name = f"Blocks/Block {timestamp}.txt"
            block.save_to_file(self.sav.get_file(name))
            file.set("Current Block", name)
            return name, block
        else:
            block_data = self.sav.get_file(current_block)
            block = GeneratedBlock()
            block.from_file(block_data)

            return current_block, block

    def start_new_block(self):
        file = self.sav.get_file("status.txt")
        block = GeneratedBlock()
        timestamp = time.time_ns()
        name = f"Blocks/Block {timestamp}.txt"
        block.save_to_file(self.sav.get_file(name))
        file.set("Current Block", name)
        self.sav.save_all()
        return name, block



    def show_appropriate_window(self):
        block_name, block = self.get_or_create_current_block()
        if not block.words_confirmed:
            self.window = WordsInputWindow(self)
        elif not block.sentences_confirmed:
            self.window = SentencesInputWindow(self)
        elif block.any_image_generation_pending():
            self.window = ImageGenerationWindow(self)
        else:
            self.window = AnkiImportWindow(self)



    def check_openai(self):
        if self.openai_client and self.openai_client.check_connection():
            return True

        if self.openai_client:
            self.openai_client.close()
        file = self.sav.get_file("connection.txt")
        api_key = file.get("OpenAI API Key", "")
        try:
            self.openai_client = MyOpenAIClient(api_key)
            return True
        except:
            self.window = ConnectionWindow(self)
            return False


    def should_open_image_generation_window(self):
        block_name, block = self.get_or_create_current_block()
        return block.words_confirmed and block.general_image_prompt_confirmed and block.sentences_confirmed
