import ast
import os
from typing import TextIO


class SaveFile:
    def __init__(self):
        self._data = {}

    def get(self, key, default):
        return self._data.get(key) or default

    def set(self, key, value):
        self._data[key] = value

    def save(self, file_stream: TextIO):
        for key, value in self._data.items():
            if isinstance(value, list):
                file_stream.write(f"{key} = {value}\n")  # list as repr
            elif isinstance(value, str) and "\n" in value:
                file_stream.write(f"{key} = '''\n{value}\n'''\n")
            else:
                file_stream.write(f"{key} = {value}\n")

    def load(self, file_stream: TextIO):
        self._data.clear()
        current_key = None
        multiline_buffer = []

        for line in file_stream:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Multiline block end
            if line == "'''":
                if current_key:
                    self._data[current_key] = "\n".join(multiline_buffer)
                    current_key = None
                    multiline_buffer.clear()
                continue

            # Inside multiline block
            if current_key:
                multiline_buffer.append(line)
                continue

            # New entry
            if "=" in line:
                key, raw_value = line.split("=", 1)
                key = key.strip()
                value = raw_value.strip()

                if value == "'''":
                    current_key = key
                    multiline_buffer.clear()
                elif value.startswith("[") and value.endswith("]"):
                    try:
                        self._data[key] = ast.literal_eval(value)
                    except Exception:
                        self._data[key] = value
                else:
                    self._data[key] = value

    def print(self):
        print(self._data)

    def clear(self):
        self._data.clear()
class Saving:
    def __init__(self):
        self.files = {}

    def save_all(self):
        for name, file in self.files.items():
            path = f"Anki Generator Data/Saved Files/{name}"
            dirname = os.path.dirname(path)
            os.makedirs(dirname, exist_ok=True)
            with open(f"Anki Generator Data/Saved Files/{name}", "w", encoding="utf-8") as file_stream:
                file.save(file_stream)



    def load_all(self):
        base_dir = "Anki Generator Data/Saved Files"
        for root, _, files in os.walk(base_dir):
            for filename in files:
                try:
                    full_path = os.path.join(root, filename)
                    relative_path = os.path.relpath(full_path, base_dir)

                    self.files[relative_path] = SaveFile()
                    with open(full_path, "r", encoding="utf-8") as file_stream:

                        self.files[relative_path].load(file_stream)
                except Exception:
                    print("Cannot open file:", filename)

    def get_file(self, name) -> SaveFile:
        name = name.replace("/", "\\")
        if name in self.files:
            return self.files[name]
        else:
            self.files[name] = SaveFile()
            return self.files[name]
