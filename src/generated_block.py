from . import export_card


class GeneratedBlock:
    def __init__(self):
        self.cards = []
        self.sentences_confirmed = False
        self.words_confirmed = False

    def save_to_file(self, file):
        file.clear()
        file.set("Sentences Confirmed", "True" if self.sentences_confirmed else "False")
        file.set("Words Confirmed", "True" if self.words_confirmed else "False")
        for index, card, in enumerate(self.cards):
            card: export_card.ExportCard
            card.save_to_file(file, f"Card {index}")

    def from_file(self, file):
        self.cards = []
        self.sentences_confirmed = True if file.get("Sentences Confirmed", "False") == "True" else False
        self.words_confirmed = True if file.get("Words Confirmed", "False") == "True" else False
        i = 0
        while True:
            card = export_card.ExportCard()
            success = card.load_from_file(file, f"Card {i}")
            i += 1
            if success:
                self.cards.append(card)
            else:
                break

    def any_image_generation_pending(self):
        if self.words_confirmed and self.sentences_confirmed:
            for card in self.cards:
                if card.do_generate_image and not card.image:
                    return True
        return False
