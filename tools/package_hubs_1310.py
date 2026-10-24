import shutil
import zipfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def package():
    plugin_dir = ROOT / "wp-plugin" / "ipob-hubs"
    dist_dir = ROOT / "wp-plugin" / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    
    out_zip = dist_dir / "ipob-hubs-1.3.10.zip"
    if out_zip.exists():
        out_zip.unlink()
        
    print(f"Packaging {plugin_dir} into {out_zip}...")

    count = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in plugin_dir.rglob("*"):
            if f.is_file() and not f.name.startswith(".") and not f.name.endswith(".pyc"):
                rel = f.relative_to(plugin_dir.parent).as_posix()
                zf.write(f, arcname=rel)
                count += 1
                
    size = out_zip.stat().st_size
    print(f"[OK] Packed {count} files into {out_zip.name} ({size:,} bytes)")
    
    # Mirror to for-review and desktop
    review_dst = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipob-hubs-1.3.10.zip"
    review_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_zip, review_dst)
    print(f"[OK] Copied to for-review: {review_dst}")

    desktop_dst = Path(r"C:\Users\Raj K Verma\Desktop\1010\ipob-hubs-1.3.10.zip")
    if desktop_dst.parent.exists():
        shutil.copy2(out_zip, desktop_dst)
        print(f"[OK] Mirrored to Desktop: {desktop_dst}")

if __name__ == "__main__":
    package()
