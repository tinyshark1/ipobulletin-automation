"""
Packages both Theme 4.0 (ipobulletin-v4.zip) and the new Reader Accounts plugin (ipob-accounts-1.0.0.zip).
Outputs to wp-plugin/dist/ and mirrors untracked review copies to h-a-exchange/antigravity-notes/for-review/.
"""

import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
PLUGIN_DIR = ROOT / "wp-plugin" / "ipob-accounts"
DIST_DIR = ROOT / "wp-plugin" / "dist"
REVIEW_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"

def package_dir(source_dir: Path, target_zip: Path, root_folder_name: str):
    target_zip.parent.mkdir(parents=True, exist_ok=True)
    if target_zip.exists():
        target_zip.unlink()

    count = 0
    with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in source_dir.rglob('*'):
            if file_path.is_file():
                # Avoid temporary files or system artifacts
                if file_path.name.startswith('.') or file_path.name.endswith('.pyc'):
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

    # 1. Package Theme 4.0
    print("\n--- Packaging Theme 4.0 (ipobulletin-v4) ---")
    theme_dist_zip = DIST_DIR / "ipobulletin-v4.zip"
    theme_review_zip = REVIEW_DIR / "ipobulletin-v4.zip"
    package_dir(THEME_DIR, theme_dist_zip, "ipobulletin-v4")
    shutil.copy2(theme_dist_zip, theme_review_zip)
    print(f"Copied {theme_dist_zip.name} to {theme_review_zip}")

    # 2. Package Reader Accounts Plugin
    print("\n--- Packaging IPOB Accounts Plugin (ipob-accounts) ---")
    plugin_dist_zip = DIST_DIR / "ipob-accounts-1.0.0.zip"
    plugin_review_zip = REVIEW_DIR / "ipob-accounts-1.0.0.zip"
    package_dir(PLUGIN_DIR, plugin_dist_zip, "ipob-accounts")
    shutil.copy2(plugin_dist_zip, plugin_review_zip)
    desktop_dir = Path(r"C:\Users\Raj K Verma\Desktop\1010")
    if desktop_dir.exists():
        shutil.copy2(theme_dist_zip, desktop_dir / "ipobulletin-v4.zip")
        shutil.copy2(plugin_dist_zip, desktop_dir / "ipob-accounts-1.0.0.zip")
        print(f"Mirrored packages to {desktop_dir}")

    # 3. Verify Zip Contents
    print("\n--- Verifying Zip Integrity ---")
    with zipfile.ZipFile(theme_review_zip, 'r') as zf:
        theme_files = zf.namelist()
        print(f"ipobulletin-v4.zip contains {len(theme_files)} files. First 5: {theme_files[:5]}")
        assert "ipobulletin-v4/style.css" in theme_files
        assert "ipobulletin-v4/functions.php" in theme_files
        assert "ipobulletin-v4/comments.php" in theme_files

    with zipfile.ZipFile(plugin_review_zip, 'r') as zf:
        plugin_files = zf.namelist()
        print(f"ipob-accounts-1.0.0.zip contains {len(plugin_files)} files: {plugin_files}")
        assert "ipob-accounts/ipob-accounts.php" in plugin_files
        assert "ipob-accounts/includes/roles.php" in plugin_files
        assert "ipob-accounts/includes/otp.php" in plugin_files
        assert "ipob-accounts/includes/comments.php" in plugin_files
        assert "ipob-accounts/includes/profile.php" in plugin_files

    print("\n[SUCCESS] Both packages generated and verified successfully!")

if __name__ == "__main__":
    main()
