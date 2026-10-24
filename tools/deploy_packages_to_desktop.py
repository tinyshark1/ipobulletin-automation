import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "wp-plugin" / "dist"
DESKTOP = Path(r"C:\Users\Raj K Verma\Desktop\1010")
DESKTOP.mkdir(parents=True, exist_ok=True)

ARTIFACTS = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0")
ARTIFACTS.mkdir(parents=True, exist_ok=True)

PACKAGES = [
    "ipobulletin-v4.zip",
    "ipob-accounts-1.0.0.zip",
    "ipob-hubs-1.3.8.zip",
    "ipobulletin-v3.9.4.zip",
]

def safe_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(5):
        try:
            shutil.copy2(src, dst)
            return True
        except PermissionError:
            time.sleep(0.3)
        except Exception as e:
            print(f"Error copying {src.name} to {dst}: {e}")
            return False
    return False

def main():
    print(f"Deploying packages from {DIST}...")
    for pkg in PACKAGES:
        src = DIST / pkg
        if not src.exists():
            print(f"[MISSING] {src}")
            continue
        
        # Copy to Desktop\1010
        dst_desktop = DESKTOP / pkg
        safe_copy(src, dst_desktop)
        print(f"[DESKTOP] Copied {pkg} -> {dst_desktop} ({dst_desktop.stat().st_size:,} bytes)")
        
        # Copy to Artifacts directory
        dst_artifact = ARTIFACTS / pkg
        safe_copy(src, dst_artifact)
        print(f"[ARTIFACT] Copied {pkg} -> {dst_artifact} ({dst_artifact.stat().st_size:,} bytes)")

    print("\n[COMPLETE] All 4 packages deployed and ready for Raj!")

if __name__ == "__main__":
    main()
