

class ExportCard:
    def __init__(self):
        self.input_word = ""

        self.target_word = ""
        self.source_word = ""
        self.target_sentence = ""
        self.source_sentence = ""

        self.do_generate_image = True
        self.image_prompt = ""

        self.image = ""

        self.exported = False

    def __str__(self):
        return f"ExportCard({self.target_word})"

    def __repr__(self):
        return f"ExportCard({self.target_word})"

    def has_only_input_word(self):
        return not (self.target_word or self.source_word or self.target_sentence or self.source_sentence or self.image_prompt)

    def save_to_file(self, file, prefix):
        file.set(f"{prefix} Input Word", self.input_word)
        file.set(f"{prefix} Target Word", self.target_word)
        file.set(f"{prefix} Source Word", self.source_word)
        file.set(f"{prefix} Target Sentence", self.target_sentence)
        file.set(f"{prefix} Source Sentence", self.source_sentence)
        file.set(f"{prefix} Do Generate Image", "True" if self.do_generate_image else "False")
        file.set(f"{prefix} Exported", "True" if self.exported else "False")
        file.set(f"{prefix} Image Prompt", self.image_prompt)
        file.set(f"{prefix} Image Url", self.image)

    def load_from_file(self, file, prefix):
        self.input_word = file.get(f"{prefix} Input Word", "")
        self.target_word = file.get(f"{prefix} Target Word", "")
        self.source_word = file.get(f"{prefix} Source Word", "")
        self.target_sentence = file.get(f"{prefix} Target Sentence", "")
        self.source_sentence = file.get(f"{prefix} Source Sentence", "")
        self.do_generate_image = file.get(f"{prefix} Do Generate Image", "False") == "True"
        self.exported = file.get(f"{prefix} Exported", "False") == "True"
        self.image_prompt = file.get(f"{prefix} Image Prompt", "")
        self.image = file.get(f"{prefix} Image Url", "")

        return self.input_word != ""
