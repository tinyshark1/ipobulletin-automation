from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for p in (ROOT / "wp-plugin").rglob("*.php"):
    text = p.read_text(encoding="utf-8", errors="replace")
    for idx, line in enumerate(text.splitlines(), 1):
        if "sitemap" in line.lower():
            print(f"{p.relative_to(ROOT)}:{idx} -> {line.strip()[:100]}")
