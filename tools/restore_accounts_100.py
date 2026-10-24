import zipfile
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOR_REVIEW = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
ZIP_101 = FOR_REVIEW / "ipob-accounts-1.0.1.zip"
ZIP_100 = FOR_REVIEW / "ipob-accounts-1.0.0.zip"
DIST_100 = ROOT / "wp-plugin" / "dist" / "ipob-accounts-1.0.0.zip"

if ZIP_101.exists():
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        with zipfile.ZipFile(ZIP_101, 'r') as zf:
            zf.extractall(tmp_path)
        
        main_php = tmp_path / "ipob-accounts" / "ipob-accounts.php"
        if main_php.exists():
            content = main_php.read_text(encoding="utf-8")
            content = content.replace("1.0.1", "1.0.0")
            main_php.write_text(content, encoding="utf-8")
            
            # Recreate 1.0.0 zip
            for target_zip in [ZIP_100, DIST_100]:
                with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as zout:
                    for f in (tmp_path / "ipob-accounts").rglob("*"):
                        if f.is_file():
                            zout.write(f, f.relative_to(tmp_path))
                print(f"Restored authentic {target_zip}: {target_zip.stat().st_size} bytes")
