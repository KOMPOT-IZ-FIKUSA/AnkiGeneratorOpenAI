import logging
import os
from datetime import datetime

import openai
import requests
from PIL import Image


def compress_and_convert_png_to_jpg(png_path):
    # Ensure input is a PNG file
    if not png_path.lower().endswith('.png'):
        raise ValueError("Input file must be a PNG")

    # Prepare jpg filename (same base name, .jpg extension)
    jpg_path = os.path.splitext(png_path)[0] + ".jpg"

    # Open the PNG image
    with Image.open(png_path) as img:
        # Convert to RGB (JPEG doesn't support transparency)
        rgb_img = img.convert('RGB')

        # Resize to 512x512 max, preserving aspect ratio
        rgb_img.thumbnail((512, 512))

        # Save as JPG with quality compression
        rgb_img.save(jpg_path, quality=85, optimize=True)

    # Delete the original PNG file
    os.remove(png_path)

    # Return the jpg file name
    return jpg_path

class MyOpenAIClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.client = openai.OpenAI(api_key=api_key)
        self.client.models.list()
        self.logger = self._setup_logger()

    def _setup_logger(self):
        os.makedirs("./Anki Generator Data/logging", exist_ok=True)

        logger = logging.getLogger("OpenAIRequestLogger")
        logger.setLevel(logging.INFO)

        # Avoid adding multiple handlers if reused
        if not logger.hasHandlers():
            log_file = "./Anki Generator Data/logging/openai_text.log"
            handler = logging.FileHandler(log_file, mode='a')
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def string_request(self, prompt):
        temperature = 0.4
        timestamp = datetime.now().isoformat()
        self.logger.info(f"--- REQUEST at {timestamp} ---")
        self.logger.info(f"Prompt:\n{prompt}")

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature
            )
            choice = response.choices[0]

            if choice.message.content:
                result = choice.message.content.strip()
                self.logger.info(f"Response content:\n{result}")
            else:
                result = str(choice.message)
                self.logger.warning("No 'content' field found. Logging full message:")
                self.logger.info(f"Full message:\n{result}")
            return result
        except Exception as e:
            self.logger.error(f"Request failed: {e}")
            return None

    def generate_image(self, prompt):
        timestamp = datetime.now().isoformat()
        self.logger.info(f"--- IMAGE GENERATION at {timestamp} ---")
        self.logger.info(f"Prompt:\n{prompt}")

        try:
            ai_response = self.client.images.generate(
                prompt=prompt,
                n=1,
                size="1024x1024",
                model="dall-e-3"
            )

            if hasattr(ai_response, "data") and ai_response.data and hasattr(ai_response.data[0], "url"):
                url = ai_response.data[0].url
                self.logger.info(f"Image URL:\n{url}")

                image_response = requests.get(url, stream=True)
                if image_response.status_code == 200:
                    nanoseconds = datetime.now().timestamp()
                    os.makedirs("Anki Generator Data\\Images", exist_ok=True)
                    png_path = f"Anki Generator Data\\Images\\{nanoseconds}.png"
                    with open(png_path, 'wb') as f:
                        for chunk in image_response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    self.logger.info(f"Image saved as {nanoseconds}.png")
                    jpg_path = compress_and_convert_png_to_jpg(png_path)
                    return jpg_path
                else:
                    self.logger.info(f"Failed to download image. Status: {image_response.status_code}")
                    return None
            else:
                self.logger.warning("No valid image data returned. Full response:")
                self.logger.info(f"{ai_response}")
                return None

        except Exception as e:
            self.logger.error(f"Image generation failed: {e}")
            return None

    def check_connection(self):
        try:
            self.client.models.list()
            return True
        except:
            return False


    def close(self):
        try:
            self.client.close()
        except:
            pass

