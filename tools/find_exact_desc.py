from pathlib import Path
import re

needle = "Complete list of upcoming"
for p in Path(".").rglob("*.php"):
    try:
        txt = p.read_text(encoding="utf-8")
        if needle in txt:
            print(f"Found in {p}")
    except Exception:
        pass
for p in Path(".").rglob("*.json"):
    try:
        txt = p.read_text(encoding="utf-8")
        if needle in txt:
            print(f"Found in {p}")
    except Exception:
        pass
