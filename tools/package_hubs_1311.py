import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "wp-plugin" / "ipob-hubs"
DIST_ZIP = ROOT / "wp-plugin" / "dist" / "ipob-hubs-1.3.11.zip"
REVIEW_ZIP = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipob-hubs-1.3.11.zip"
DESKTOP_ZIP = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-hubs-1.3.11.zip")

for target_zip in [DIST_ZIP, REVIEW_ZIP, DESKTOP_ZIP]:
    target_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        for file_path in SRC_DIR.rglob('*'):
            if file_path.is_file() and not file_path.name.startswith('.'):
                arcname = Path("ipob-hubs") / file_path.relative_to(SRC_DIR)
                z.write(file_path, arcname)
    print(f"Packaged {target_zip}: {target_zip.stat().st_size} bytes")
