import shutil
import zipfile
from pathlib import Path

def package():
    repo = Path(__file__).resolve().parent.parent
    plugin_dir = repo / "wp-plugin" / "ipob-hubs"
    dist_dir = repo / "wp-plugin" / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    
    out_zip = dist_dir / "ipob-hubs-1.3.7.zip"
    if out_zip.exists():
        out_zip.unlink()
        
    print(f"Packaging {plugin_dir} into {out_zip}...")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in plugin_dir.rglob("*"):
            if f.is_file() and not f.name.startswith(".") and not f.name.endswith(".DS_Store"):
                rel = f.relative_to(plugin_dir.parent).as_posix()
                zf.write(f, arcname=rel)
                
    print(f"[OK] Created {out_zip} ({out_zip.stat().st_size:,} bytes)")
    
    # Copy to Desktop
    desktop_dst = Path(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\ipob-hubs-1.3.7.zip")
    shutil.copy2(out_zip, desktop_dst)
    print(f"[OK] Copied to Desktop: {desktop_dst}")

if __name__ == "__main__":
    package()
