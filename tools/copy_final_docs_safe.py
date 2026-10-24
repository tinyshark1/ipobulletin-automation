import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOR_REV = ROOT / "for-review"
EXCH_REV = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP = Path(r"C:\Users\Raj K Verma\Desktop\1010")

files_to_copy = [
    "REPORT_2026-10-18_1500.md",
    "EDITORIAL_POLICY_DRAFT.md",
    "COMMENT_POLICY_DRAFT.md",
    "INDEX.md",
]

def safe_write(src_path: Path, dst_path: Path):
    content = src_path.read_text(encoding="utf-8", errors="replace")
    for attempt in range(10):
        try:
            dst_path.write_text(content, encoding="utf-8")
            print(f"  Successfully wrote {dst_path.name} to {dst_path.parent.name}")
            return True
        except PermissionError:
            time.sleep(0.5)
        except Exception as e:
            print(f"  Error writing to {dst_path}: {e}")
            return False
    print(f"  Failed to write {dst_path} after 10 attempts")
    return False

for fname in files_to_copy:
    src = FOR_REV / fname
    if src.exists():
        print(f"Copying {fname}...")
        safe_write(src, EXCH_REV / fname)
        safe_write(src, DESKTOP / fname)
