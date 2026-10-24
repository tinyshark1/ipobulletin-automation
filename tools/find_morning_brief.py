from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"

for p in THEME_DIR.rglob("*.php"):
    text = p.read_text(encoding="utf-8", errors="replace")
    if "Morning Brief" in text:
        print(f"Found in {p.name}:")
        for idx, line in enumerate(text.splitlines(), 1):
            if "Morning Brief" in line:
                print(f"  {idx}: {line.strip()[:100]}")
