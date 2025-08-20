from PyQt6.QtCore import QThread, pyqtSignal, QObject
from PyQt6.QtWidgets import QVBoxLayout, QLabel, QProgressBar, QWidget

from src.connect_openai import MyOpenAIClient

DEFAULT_PROMPT = """Create an image generation prompt to visually illustrate the meaning of a sentence for use in a language-learning flashcard. Focus especially on representing the target concept or phrase ('focus') in a way that improves memory retention. To achieve this, use realistic or highly detailed scenes, natural colors, emotional or expressive body language, meaningful context, and if needed, metaphor or contrast. The image should be clear, vivid, and designed to strengthen visual and emotional associations with the word or phrase being learned.

Example Input 1: Sentence: 'Finally I got home, besides I brought food.' (focus: 'besides')  
Example Output 1: A realistic scene of a tired person arriving home at dusk, holding grocery bags in both hands, smiling. The house door is open behind them. On the ground, another bag of food rests unexpectedly beside their feet, warm indoor light coming from the house, cozy atmosphere, natural lighting, expressive body language suggesting surprise and generosity.

Example Input 2: Sentence: 'María is the most diligent student in the class.' (focus: 'most diligent student')  
Example Output 2: A photo-realistic classroom with students at desks. One student (a young woman) is at the front, sitting upright with several neatly organized notebooks, highlighters, and open textbooks. She is focused, writing attentively, while other students in the background appear less focused or distracted. Bright natural lighting from windows, realistic expressions, warm colors.

Example Input 3: Sentence: 'You're getting married and didn't tell me.' (focus: 'getting married')  
Example Output 3: A joyful couple standing together at an outdoor wedding ceremony, wearing wedding clothes, with smiling guests in the background. One person in the foreground looks shocked or surprised, with a hand covering their mouth. The setting is bright and colorful with flowers, arch, and trees. Natural lighting, emotional expressions, high detail.

Input sentence: {sentence}
Focus: {focus}"""


class ImageGeneratorWorker(QObject):
    progress = pyqtSignal(int)
    step_result = pyqtSignal(int, str, str)  # card_index, image_prompt, image_url
    done = pyqtSignal()
    internet_error = pyqtSignal()
    generation_error = pyqtSignal(int)

    def __init__(self, app, image_gen_window):
        super().__init__()
        self.app = app
        self.queue = []
        for index, card in enumerate(image_gen_window.cards):
            if card.do_generate_image and not card.image:
                if card.image_prompt:
                    self.queue.append({"index": index, "type": "only_image", "prompt": card.image_prompt})
                else:
                    self.queue.append({"index": index, "type": "prompt_and_image", "sentence": card.source_sentence,
                                       "focus": card.source_word})

        file = image_gen_window.app.sav.get_file("Image Generation.txt")

        self.base_prompt = file.get("Base Prompt", "")
        if not self.base_prompt:
            self.base_prompt = DEFAULT_PROMPT
            file.set("Base Prompt", DEFAULT_PROMPT)

        self.openai_client = image_gen_window.app.openai_client
        self.openai_client: MyOpenAIClient

    def run(self):

        if not self.openai_client:
            self.internet_error.emit()
            return

        total_steps = sum([1 if entry["type"] == "only_image" else 2 for entry in self.queue])
        step_count = 0

        for entry in self.queue:

            if not self.openai_client.check_connection():
                self.internet_error.emit()
                return

            if entry["type"] == "only_image":
                image_prompt = entry["prompt"]
            else:
                step_count += 1
                prompt = self.base_prompt.replace("{sentence}", entry["sentence"]).replace("{focus}", entry["focus"])
                image_prompt = self.openai_client.string_request(prompt)
                if not image_prompt:
                    self.generation_error.emit(entry["index"])
                    continue
                self.step_result.emit(entry["index"], image_prompt, "")
                self.progress.emit(int((step_count / total_steps) * 100))
            step_count += 1
            image_url = self.openai_client.generate_image(image_prompt)
            if not image_url:
                self.generation_error.emit(entry["index"])
                continue
            self.step_result.emit(entry["index"], image_prompt, image_url)
            self.progress.emit(int((step_count / total_steps) * 100))

        self.done.emit()


class ImageGenerationWindow:
    def __init__(self, app):
        self.app = app

        self.window = QWidget()
        self.window.setWindowTitle("Generating Images...")
        self.window.setFixedSize(320, 100)

        layout = QVBoxLayout()
        self.label = QLabel("Generating images...")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)

        layout.addWidget(self.label)
        layout.addWidget(self.progress_bar)
        self.window.setLayout(layout)

        self.cards = []
        self.restore_from_save()

        # Worker setup
        self.thread = QThread()
        self.worker = ImageGeneratorWorker(app, self)
        self.worker.moveToThread(self.thread)

        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.step_result.connect(self.handle_step_result)
        self.worker.done.connect(self.on_done)
        self.thread.started.connect(self.worker.run)

        self.window.closeEvent = self.on_close
        self.window.show()

        self.worker.internet_error.connect(self.on_connection_error)
        self.worker.generation_error.connect(self.on_generation_error)

        self.thread.start()

    def handle_step_result(self, index, prompt, url):
        card = self.cards[index]
        if prompt:
            card.image_prompt = prompt
        if url:
            card.image = url
        self.save_all()

    def on_close(self, event):
        self.thread.quit()
        self.thread.wait()
        event.accept()

    def restore_from_save(self):
        block_name, block = self.app.get_or_create_current_block()
        self.cards = block.cards

    def save_all(self):
        block_name, block = self.app.get_or_create_current_block()
        block.cards = self.cards
        block.save_to_file(self.app.sav.get_file(block_name))
        self.app.sav.save_all()

    def on_done(self):
        self.app.sav.save_all()
        self.window.close()
        self.app.show_appropriate_window()

    def on_connection_error(self):
        self.save_all()

        self.window.close()
        if self.app.check_openai():
            self.app.show_appropriate_window()
        else:
            pass  # Opened connect window

    def on_generation_error(self, index):
        card = self.cards[index]
        card.do_generate_image = False
        self.save_all()
