from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE = ROOT / "wp-theme" / "ipobulletin-v4" / "style.css"

text = STYLE.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
for idx, line in enumerate(lines, 1):
    if any(k in line for k in [".article-container", ".article-header", ".article-body"]):
        print(f"{idx}: {line}")
        for j in range(idx, min(idx+15, len(lines))):
            print(f"   {lines[j]}")
        print("---")
