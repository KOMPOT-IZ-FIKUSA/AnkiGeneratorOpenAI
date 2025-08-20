import base64
import os.path

import requests

MODEL_NAME = "OpenAI Anki Generator Reverse"

def invoke(action, params=None, version=6, timeout=0.1):
    payload = {"action": action, "version": version}
    if params:
        payload["params"] = params
    response = requests.post("http://localhost:8765", json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    if data["error"]:
        raise Exception(data["error"])
    return data["result"]

def check_connection():
    try:
        result = invoke("version")
        return True
    except:
        return False

def upload_file(filepath):
    with open(filepath, "rb") as f:
        audio_data_b64 = base64.b64encode(f.read()).decode("utf-8")
    filename = os.path.basename(filepath)  # just file name, no path
    invoke("storeMediaFile", {
        "filename": filename,
        "data": audio_data_b64
    }, timeout=10)
    return filename


def ensure_reverse_model_exists():
    field_names = ["Field 1", "Field 2"]

    if MODEL_NAME in invoke("modelNames"):
        return

    # Get styling and templates from Basic model
    base_model = "Basic"
    base_models = invoke("modelNames")
    if base_model not in base_models:
        base_model = base_models[0]  # fallback

    style = invoke("modelStyling", {"modelName": base_model})["css"]

    templates = [
        {
            "Name": "Card 1",
            "Front": "{{Field 1}}",
            "Back": "{{Field 1}}<hr id=answer>{{Field 2}}"
        },
        {
            "Name": "Card 2",
            "Front": "{{Field 2}}",
            "Back": "{{Field 2}}<hr id=answer>{{Field 1}}"
        }
    ]

    invoke("createModel", {
        "modelName": MODEL_NAME,
        "inOrderFields": field_names,
        "css": style,
        "cardTemplates": templates
    })



def add_note(side1, side2, deck, tags):
    invoke("addNote", {
        "note": {
            "deckName": deck,
            "modelName": MODEL_NAME,
            "fields": {
                "Field 1": side1,
                "Field 2": side2
            },
            "options": {
                "allowDuplicate": True
            },
            "tags": tags
        }
    })
