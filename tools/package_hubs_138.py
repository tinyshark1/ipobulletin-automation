import shutil
import zipfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.verify_redirect_endpoints import verify_all_targets


def package():
    repo = Path(__file__).resolve().parent.parent
    
    print("--- Running Pre-Packaging Live Endpoint Verification ---")
    if not verify_all_targets():
        raise RuntimeError("Pre-packaging verification failed: redirect targets do not return HTTP 200!")
    print("[PASS] Pre-packaging live verification succeeded.")
    
    plugin_dir = repo / "wp-plugin" / "ipob-hubs"
    dist_dir = repo / "wp-plugin" / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    
    out_zip = dist_dir / "ipob-hubs-1.3.8.zip"
    if out_zip.exists():
        out_zip.unlink()
        
    print(f"Packaging {plugin_dir} into {out_zip}...")

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in plugin_dir.rglob("*"):
            if f.is_file() and not f.name.startswith(".") and not f.name.endswith(".DS_Store"):
                rel = f.relative_to(plugin_dir.parent).as_posix()
                zf.write(f, arcname=rel)
                
    print(f"[OK] Created {out_zip} ({out_zip.stat().st_size:,} bytes)")
    
    # Copy to for-review directory
    for_review_dst = repo / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipob-hubs-1.3.8.zip"
    for_review_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_zip, for_review_dst)
    print(f"[OK] Copied to for-review: {for_review_dst}")

if __name__ == "__main__":
    package()
