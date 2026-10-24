from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "theme4-style2-shots"

shots = list(SHOTS_DIR.glob("*.png"))
print(f"Total screenshots in theme4-style2-shots: {len(shots)}")
for s in sorted(shots):
    print(f"  {s.name} ({s.stat().st_size:,} bytes)")
