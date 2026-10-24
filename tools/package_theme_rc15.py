import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
DIST_DIR = ROOT / "wp-plugin" / "dist"
REVIEW_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP_READY_DIR = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY")
DESKTOP_1010_DIR = Path(r"C:\Users\Raj K Verma\Desktop\1010")

def package_dir(source_dir: Path, target_zip: Path, root_folder_name: str):
    target_zip.parent.mkdir(parents=True, exist_ok=True)
    if target_zip.exists():
        target_zip.unlink()

    count = 0
    with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(source_dir.rglob('*')):
            if file_path.is_file():
                if file_path.name.startswith('.') or file_path.name.endswith('.pyc') or '__pycache__' in file_path.parts:
                    continue
                rel_path = file_path.relative_to(source_dir)
                archive_name = f"{root_folder_name}/{rel_path.as_posix()}"
                zf.write(file_path, archive_name)
                count += 1

    size = target_zip.stat().st_size
    print(f"Packed {count} files into {target_zip.name}: {size:,} bytes")
    return size

def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    DESKTOP_READY_DIR.mkdir(parents=True, exist_ok=True)

    print("\n--- Packaging Theme 4.0 rc15 (ipobulletin-v4) ---")
    theme_dist_zip = DIST_DIR / "ipobulletin-v4.zip"
    theme_review_zip = REVIEW_DIR / "ipobulletin-v4.zip"
    size = package_dir(THEME_DIR, theme_dist_zip, "ipobulletin-v4")
    shutil.copy2(theme_dist_zip, theme_review_zip)
    print(f"Copied {theme_dist_zip.name} to {theme_review_zip}")

    shutil.copy2(theme_dist_zip, DESKTOP_READY_DIR / "ipobulletin-v4.zip")
    print(f"Mirrored {theme_dist_zip.name} to {DESKTOP_READY_DIR}")

    if DESKTOP_1010_DIR.exists():
        shutil.copy2(theme_dist_zip, DESKTOP_1010_DIR / "ipobulletin-v4.zip")
        print(f"Mirrored {theme_dist_zip.name} to {DESKTOP_1010_DIR}")

    # Verify Zip
    with zipfile.ZipFile(theme_review_zip, 'r') as zf:
        names = zf.namelist()
        print(f"Verified {len(names)} files inside {theme_review_zip.name}.")
        assert "ipobulletin-v4/style.css" in names
        assert "ipobulletin-v4/functions.php" in names
        assert "ipobulletin-v4/footer.php" in names
        assert "ipobulletin-v4/header.php" in names

    assert size < 200 * 1024, f"Zip size {size} exceeds 200 KB limit!"
    print(f"\n[SUCCESS] ipobulletin-v4.zip (rc15) created successfully! Size: {size:,} bytes (< 200 KB).")

if __name__ == "__main__":
    main()
