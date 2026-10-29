import hashlib
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINAL_UPLOAD = ROOT / "FINAL_UPLOAD"
OLD_DIR = FINAL_UPLOAD / "_old"
OLD_DIR.mkdir(parents=True, exist_ok=True)

SKIP = {".git", "node_modules", ".github", ".DS_Store", "Thumbs.db", "__pycache__"}


def should_skip(path: Path) -> bool:
    for part in path.parts:
        if part in SKIP or part.endswith(".pyc"):
            return True
    return False


def build_zip(src_dir: Path, zip_root_name: str, out_zip: Path):
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / zip_root_name
        dest.mkdir(parents=True, exist_ok=True)
        # Copy files
        for root, dirs, files in os.walk(src_dir):
            rel_dir = Path(root).relative_to(src_dir)
            target_dir = dest / rel_dir
            target_dir.mkdir(parents=True, exist_ok=True)
            for f in files:
                src_file = Path(root) / f
                if should_skip(src_file):
                    continue
                shutil.copy2(src_file, target_dir / f)

        # Write zip
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(dest):
                for f in files:
                    file_path = Path(root) / f
                    arcname = file_path.relative_to(td).as_posix()
                    zf.write(file_path, arcname)

    sha = hashlib.sha256(out_zip.read_bytes()).hexdigest()
    print(f"Built {out_zip.name}: {out_zip.stat().st_size} bytes, SHA256: {sha}")
    return sha


# 1. Move 04_ipobulletin-v4.1.17.zip and 03_ipob-glossary-1.1.1.zip to _old
old_theme = FINAL_UPLOAD / "04_ipobulletin-v4.1.17.zip"
if old_theme.exists():
    shutil.move(str(old_theme), str(OLD_DIR / "04_ipobulletin-v4.1.17.zip"))
    print("Moved 04_ipobulletin-v4.1.17.zip to FINAL_UPLOAD/_old/")

old_glossary = FINAL_UPLOAD / "03_ipob-glossary-1.1.1.zip"
if old_glossary.exists():
    shutil.move(str(old_glossary), str(OLD_DIR / "03_ipob-glossary-1.1.1.zip"))
    print("Moved 03_ipob-glossary-1.1.1.zip to FINAL_UPLOAD/_old/")

# 2. Build 04_ipobulletin-v4.1.18.zip from wp-theme/ipobulletin-v4-409/
theme_zip = FINAL_UPLOAD / "04_ipobulletin-v4.1.18.zip"
theme_sha = build_zip(ROOT / "wp-theme" / "ipobulletin-v4-409", "ipobulletin-v4", theme_zip)

# 3. Build 03_ipob-glossary-1.1.2.zip from wp-plugin/ipob-glossary/
glossary_zip = FINAL_UPLOAD / "03_ipob-glossary-1.1.2.zip"
glossary_sha = build_zip(ROOT / "wp-plugin" / "ipob-glossary", "ipob-glossary", glossary_zip)

# 4. Generate SHA256SUMS.txt
sha_lines = []
for z in sorted(FINAL_UPLOAD.glob("*.zip")):
    sha = hashlib.sha256(z.read_bytes()).hexdigest()
    sha_lines.append(f"{sha}  {z.name}")

sha_content = "\n".join(sha_lines) + "\n"
(FINAL_UPLOAD / "SHA256SUMS.txt").write_text(sha_content, encoding="utf-8")
print("\nGenerated SHA256SUMS.txt:\n" + sha_content)
