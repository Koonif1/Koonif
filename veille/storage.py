import json
import os
from datetime import datetime


def save(results: list, data_dir: str) -> str:
    os.makedirs(data_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(data_dir, f"veille_{timestamp}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"generated_at": datetime.now().isoformat(), "sources": results}, f, ensure_ascii=False, indent=2)
    return path


def load_latest(data_dir: str) -> dict | None:
    if not os.path.isdir(data_dir):
        return None
    files = sorted(f for f in os.listdir(data_dir) if f.startswith("veille_") and f.endswith(".json"))
    if not files:
        return None
    with open(os.path.join(data_dir, files[-1]), encoding="utf-8") as f:
        return json.load(f)
