"""Small helpers."""
import json
import os
from typing import List


def log(message: str) -> None:
    print(message, flush=True)


def save_json(path: str, records: List[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
