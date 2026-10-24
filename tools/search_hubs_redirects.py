from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUBS_DIR = ROOT / "wp-plugin" / "ipob-hubs"

print("--- Searching ipob-hubs for redirect and option usages ---")
for p in HUBS_DIR.rglob("*.php"):
    text = p.read_text(encoding="utf-8", errors="replace")
    for idx, line in enumerate(text.splitlines(), 1):
        if any(w in line.lower() for w in ["redirect", "get_option", "update_option"]):
            print(f"{p.name}:{idx} -> {line.strip()[:100]}")
