import zipfile
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation")
src = ROOT / "wp-plugin" / "ipob-accounts"
dist = ROOT / "wp-plugin" / "dist" / "ipob-accounts-1.0.3.zip"
desktop_uploads = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-accounts-1.0.3.zip")
desktop_1010 = Path(r"C:\Users\Raj K Verma\Desktop\1010\ipob-accounts-1.0.3.zip")
review = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipob-accounts-1.0.3.zip"

dist.parent.mkdir(parents=True, exist_ok=True)
count = 0
with zipfile.ZipFile(dist, "w", zipfile.ZIP_DEFLATED) as zf:
    for f in src.rglob("*"):
        if f.is_file() and not f.name.startswith(".") and not f.name.endswith(".pyc"):
            zf.write(f, f"ipob-accounts/{f.relative_to(src).as_posix()}")
            count += 1

print(f"[OK] Packed {count} files into {dist.name} ({dist.stat().st_size:,} bytes)")

for target in [desktop_uploads, desktop_1010, review]:
    if target.parent.exists():
        shutil.copy2(dist, target)
        print(f"[OK] Mirrored to: {target}")

# Remove obsolete/broken 1.0.2 from IPOB_UPLOADS_READY so Raj doesn't pick it
bad_102 = Path(r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-accounts-1.0.2.zip")
if bad_102.exists():
    bad_102.unlink()
    print("[OK] Removed obsolete ipob-accounts-1.0.2.zip from Desktop/IPOB_UPLOADS_READY")
