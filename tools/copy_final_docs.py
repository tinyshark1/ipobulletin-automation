import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOR_REV = ROOT / "for-review"
EXCH_REV = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP = Path(r"C:\Users\Raj K Verma\Desktop\1010")

EXCH_REV.mkdir(parents=True, exist_ok=True)
DESKTOP.mkdir(parents=True, exist_ok=True)

files_to_copy = [
    "REPORT_2026-10-18_1500.md",
    "EDITORIAL_POLICY_DRAFT.md",
    "COMMENT_POLICY_DRAFT.md",
    "INDEX.md",
]

for fname in files_to_copy:
    src = FOR_REV / fname
    if src.exists():
        dst_exch = EXCH_REV / fname
        dst_desk = DESKTOP / fname
        shutil.copy2(src, dst_exch)
        shutil.copy2(src, dst_desk)
        print(f"[COPIED] {fname} -> exch ({dst_exch.stat().st_size:,}b) & desktop ({dst_desk.stat().st_size:,}b)")
    else:
        print(f"[MISSING] {fname} in for-review/")
