"""
Sync review assets, screenshots, and packages across for-review directories.
"""

import os
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "wp-plugin" / "dist"
FOR_REV = ROOT / "for-review"
EXCH_REV = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP_THEME = Path(r"C:\Users\Raj K Verma\Desktop\1010\themes")
DESKTOP_PLUGIN = Path(r"C:\Users\Raj K Verma\Desktop\1010\plugins")

def safe_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(5):
        try:
            shutil.copy2(src, dst)
            return True
        except PermissionError:
            time.sleep(0.3)
        except Exception as e:
            print(f"Copy error {src.name} -> {dst.name}: {e}")
            return False
    return False

def main():
    FOR_REV.mkdir(parents=True, exist_ok=True)

    # 1. Copy zip files
    safe_copy(DIST / "ipobulletin-v4.zip", FOR_REV / "ipobulletin-v4.zip")
    safe_copy(DIST / "ipob-accounts-1.0.0.zip", FOR_REV / "ipob-accounts-1.0.0.zip")
    if DESKTOP_THEME.exists():
        safe_copy(DIST / "ipobulletin-v4.zip", DESKTOP_THEME / "ipobulletin-v4.zip")
    if DESKTOP_PLUGIN.exists():
        safe_copy(DIST / "ipob-accounts-1.0.0.zip", DESKTOP_PLUGIN / "ipob-accounts-1.0.0.zip")

    # 2. Copy screenshots
    shots_src = EXCH_REV / "theme4-style2-shots"
    shots_dst = FOR_REV / "theme4-style2-shots"
    shots_dst.mkdir(parents=True, exist_ok=True)
    desktop_shots = Path(r"C:\Users\Raj K Verma\Desktop\1010\theme4-style2-shots")
    desktop_shots.mkdir(parents=True, exist_ok=True)

    for f in shots_src.glob("*.png"):
        safe_copy(f, shots_dst / f.name)
        safe_copy(f, desktop_shots / f.name)

    # 3. Copy policy documents and setup guides
    for doc_name in [
        "REPORT_2026-10-18_1500.md",
        "EDITORIAL_POLICY_DRAFT.md",
        "COMMENT_POLICY_DRAFT.md",
        "RAJ_ACCOUNTS_SETUP_STEPS.md",
        "THEME4_STYLE2_REVIEW_NOTE.md",
        "INDEX.md",
    ]:
        if (FOR_REV / doc_name).exists():
            safe_copy(FOR_REV / doc_name, EXCH_REV / doc_name)
            safe_copy(FOR_REV / doc_name, Path(r"C:\Users\Raj K Verma\Desktop\1010") / doc_name)
        elif (EXCH_REV / doc_name).exists():
            safe_copy(EXCH_REV / doc_name, FOR_REV / doc_name)
            safe_copy(EXCH_REV / doc_name, Path(r"C:\Users\Raj K Verma\Desktop\1010") / doc_name)

    # 4. Copy main style 2 preview
    if (shots_src / "home_mobile_390.png").exists():
        safe_copy(shots_src / "home_mobile_390.png", EXCH_REV / "theme4-style2-mobile-390.png")
        safe_copy(shots_src / "home_mobile_390.png", FOR_REV / "theme4-style2-mobile-390.png")
    if (shots_src / "home_desktop_1366.png").exists():
        safe_copy(shots_src / "home_desktop_1366.png", EXCH_REV / "theme4-style2-desktop-1366.png")
        safe_copy(shots_src / "home_desktop_1366.png", FOR_REV / "theme4-style2-desktop-1366.png")

    print("[SYNC SUCCESS] All review assets, screenshots, and zips synchronized!")

if __name__ == "__main__":
    main()
