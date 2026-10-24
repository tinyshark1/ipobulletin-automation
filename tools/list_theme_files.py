from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"

print("--- Files in wp-theme/ipobulletin-v4 ---")
for p in sorted(THEME_DIR.rglob("*")):
    if p.is_file():
        size = p.stat().st_size
        print(f"{p.relative_to(THEME_DIR)} ({size:,} bytes)")
