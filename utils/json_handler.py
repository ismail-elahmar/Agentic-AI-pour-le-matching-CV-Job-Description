
import json
from pathlib import Path


OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)


def save_json(data, filename):

    file_path = OUTPUT_DIR / filename

    with open(file_path, "w", encoding="utf-8") as f:

        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=4
        )

    return file_path


def load_json(filename):

    file_path = OUTPUT_DIR / filename

    with open(file_path, "r", encoding="utf-8") as f:

        return json.load(f)
