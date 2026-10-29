import os
import shutil
from pathlib import Path

DESKTOP_DIR = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY")
OLD_ZIPS = DESKTOP_DIR / "_old_zips"
OLD_ZIPS.mkdir(parents=True, exist_ok=True)

ROOT = Path(__file__).resolve().parent.parent
FINAL_UPLOAD = ROOT / "FINAL_UPLOAD"

# Copy newly built zips and readme/sha to Desktop
for f in ["04_ipobulletin-v4.1.18.zip", "03_ipob-glossary-1.1.2.zip", "00_README_UPLOAD_STEPS.txt", "SHA256SUMS.txt"]:
    src = FINAL_UPLOAD / f
    if src.exists():
        shutil.copy2(src, DESKTOP_DIR / f)
        print(f"Copied {f} to {DESKTOP_DIR}")

KEEP = {
    "02_ipob-data-1.2.3.zip",
    "06_ipob-accounts-1.0.6.zip",
    "04_ipobulletin-v4.1.18.zip",
    "03_ipob-glossary-1.1.2.zip",
}

moved_files = []
for item in sorted(DESKTOP_DIR.glob("*.zip")):
    if item.name not in KEEP:
        target = OLD_ZIPS / item.name
        shutil.move(str(item), str(target))
        moved_files.append(item.name)

print("\nMoved the following old zips to _old_zips:")
for m in moved_files:
    print(f" - {m}")
print(f"\nTotal moved: {len(moved_files)}")
print("\nRemaining active zips on Desktop:")
for r in sorted(DESKTOP_DIR.glob("*.zip")):
    print(f" + {r.name}")
