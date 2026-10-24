from pathlib import Path
import json

for fname in ["data/text_spend.json", "data/image_spend.json"]:
    p = Path(fname)
    if p.exists():
        print(f"=== {fname} ===")
        print(p.read_text(encoding="utf-8"))
    else:
        print(f"=== {fname} (not found) ===")
