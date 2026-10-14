"""Packages WordPress plugins under wp-plugin/ into wp-plugin/dist/ zip archives."""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WP_PLUGIN_DIR = ROOT / "wp-plugin"
DIST_DIR = WP_PLUGIN_DIR / "dist"

def package_plugin(plugin_name: str) -> Path:
    p_dir = WP_PLUGIN_DIR / plugin_name
    main_file = p_dir / f"{plugin_name}.php"
    if not main_file.exists():
        raise FileNotFoundError(f"Main plugin file not found: {main_file}")
    
    content = main_file.read_text(encoding="utf-8")
    m = re.search(r"Version:\s*([0-9.]+)", content)
    ver = m.group(1).strip() if m else "1.0.0"
    
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_zip = DIST_DIR / f"{plugin_name}-{ver}.zip"
    
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for p in p_dir.rglob("*"):
            if p.is_file() and not p.name.endswith(".DS_Store"):
                arcname = p.relative_to(WP_PLUGIN_DIR)
                z.write(p, arcname)
    print(f"[ZIP] Successfully built {out_zip.name} ({out_zip.stat().st_size} bytes)")
    return out_zip

def main():
    names = sys.argv[1:] or ["ipob-hubs", "ipob-mail", "ipob-publisher"]
    for n in names:
        p_dir = WP_PLUGIN_DIR / n
        if p_dir.is_dir() and (p_dir / f"{n}.php").exists():
            package_plugin(n)

if __name__ == "__main__":
    main()
