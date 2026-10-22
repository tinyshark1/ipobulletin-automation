import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
DIST_DIR = ROOT / "wp-plugin" / "dist"
REVIEW_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP_READY_DIR = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY")
ARTIFACT_DIR = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0")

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
    print(f"Packed {count} files into {target_zip.name}: {size:,} bytes ({size/1024:.2f} KB)")
    return size

def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    DESKTOP_READY_DIR.mkdir(parents=True, exist_ok=True)

    print("\n--- Packaging Theme 4.0.5 (ipobulletin-v4.0.5.zip) ---")
    theme_dist_zip = DIST_DIR / "ipobulletin-v4.0.5.zip"
    theme_review_zip = REVIEW_DIR / "ipobulletin-v4.0.5.zip"
    
    size = package_dir(THEME_DIR, theme_dist_zip, "ipobulletin-v4")
    shutil.copy2(theme_dist_zip, theme_review_zip)
    print(f"Copied {theme_dist_zip.name} to {theme_review_zip}")

    desktop_dest = DESKTOP_READY_DIR / "ipobulletin-v4.0.5.zip"
    shutil.copy2(theme_dist_zip, desktop_dest)
    print(f"Mirrored {theme_dist_zip.name} to {desktop_dest}")

    if ARTIFACT_DIR.exists():
        shutil.copy2(theme_dist_zip, ARTIFACT_DIR / "ipobulletin-v4.0.5.zip")
        print(f"Mirrored {theme_dist_zip.name} to {ARTIFACT_DIR}")

    # Verification
    with zipfile.ZipFile(theme_dist_zip, 'r') as zf:
        names = zf.namelist()
        print(f"Verified {len(names)} files inside {theme_dist_zip.name}.")
        assert "ipobulletin-v4/style.css" in names
        assert "ipobulletin-v4/functions.php" in names
        assert "ipobulletin-v4/footer.php" in names
        assert "ipobulletin-v4/header.php" in names
        assert "ipobulletin-v4/inc/live-indices.php" in names
        assert "ipobulletin-v4/inc/class-ipo-data.php" in names

        style_content = zf.read("ipobulletin-v4/style.css").decode("utf-8")
        assert "Version: 4.0.5" in style_content, "Version 4.0.5 not found in style.css"
        print("Confirmed Version: 4.0.5 in style.css inside zip.")

        # Ensure unrequested block is NOT in class-ipo-data.php
        class_data = zf.read("ipobulletin-v4/inc/class-ipo-data.php").decode("utf-8")
        assert "Primary API Source: Read from official site-bundle" not in class_data, "Unrequested site-bundle in get_merged_snapshot must be absent!"
        print("Confirmed unrequested site-bundle block is absent from class-ipo-data.php inside zip.")

    print(f"Theme 4.0.5 packaging complete: {size:,} bytes ({size/1024:.2f} KB)")

if __name__ == "__main__":
    main()
