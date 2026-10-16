import os
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_ZIP = Path(r"C:\Users\Raj K Verma\Desktop\1010\themes\ipobulletin-v3.9.2.zip")
OUTPUT_ZIP = Path(r"C:\Users\Raj K Verma\Desktop\1010\themes\ipobulletin-v3.9.3.zip")
DIST_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v3.9.3.zip"

BUILD_DIR = ROOT / "scratch" / "theme_build_393"


def build_theme():
    if not BASE_ZIP.exists():
        raise FileNotFoundError(f"Source theme zip not found at {BASE_ZIP}")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[THEME] Unpacking {BASE_ZIP.name}...")
    with zipfile.ZipFile(BASE_ZIP, "r") as z:
        z.extractall(BUILD_DIR)

    # Detect extracted theme folder
    subdirs = [d for d in BUILD_DIR.iterdir() if d.is_dir()]
    if not subdirs:
        raise RuntimeError("No theme folder found in extracted zip")
    theme_dir = subdirs[0]
    target_dir = BUILD_DIR / "ipobulletin-v3.9.3"
    theme_dir.rename(target_dir)

    # 1. Patch style.css
    style_file = target_dir / "style.css"
    style_content = style_file.read_text(encoding="utf-8")
    
    # Bump version
    style_content = re.sub(
        r"(Version:\s*)3\.9\.\d+",
        r"\g<1>3.9.3",
        style_content
    )

    # Mobile responsive fixes
    mobile_fixes_css = """
/* ============================================================
   v3.9.3 Mobile Overflow & Tab Scroll Fixes (Claude Priority 2)
   ============================================================ */
.upcoming-table-scroll {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin-bottom: 12px;
  scrollbar-width: thin;
}
.upcoming-table-scroll::-webkit-scrollbar {
  height: 4px;
}
.upcoming-table-scroll::-webkit-scrollbar-thumb {
  background: var(--line, #e2e8f0);
  border-radius: 4px;
}

.upcoming-panel {
  max-width: 100%;
  box-sizing: border-box;
  overflow: hidden;
}

@media (max-width: 600px) {
  .upcoming-panel {
    padding: 14px 12px 12px;
  }
  .ipo-tabs-section {
    position: relative;
  }
  .ipo-tabs-section::after {
    content: '';
    position: absolute;
    top: 0;
    right: 0;
    width: 28px;
    height: 45px;
    background: linear-gradient(to right, transparent, var(--bg, #ffffff));
    pointer-events: none;
    z-index: 2;
  }
}
"""
    style_content += "\n" + mobile_fixes_css
    style_file.write_text(style_content, encoding="utf-8")
    print("[THEME] Patched style.css to Version: 3.9.3 with responsive overflow rules")

    # 2. Patch inc/ipo-core.php
    core_file = target_dir / "inc" / "ipo-core.php"
    core_content = core_file.read_text(encoding="utf-8")

    # Fix A: Remove double "IPOs IPOs" bug
    old_printf = "printf( esc_html__( 'View all %s IPOs', 'ipo-bulletin' ), esc_html( $panel['label'] ) );"
    new_printf = "printf( esc_html__( 'View all %s', 'ipo-bulletin' ), esc_html( $panel['label'] ) );"
    if old_printf in core_content:
        core_content = core_content.replace(old_printf, new_printf)
        print("[THEME] Fixed double 'IPOs IPOs' label in inc/ipo-core.php")
    else:
        print("[WARN] Double 'IPOs IPOs' string pattern not found directly; checking regex")
        core_content = re.sub(
            r"printf\(\s*esc_html__\(\s*'View all %s IPOs',\s*'ipo-bulletin'\s*\),\s*esc_html\(\s*\$panel\['label'\]\s*\)\s*\);",
            "printf( esc_html__( 'View all %s', 'ipo-bulletin' ), esc_html( $panel['label'] ) );",
            core_content
        )

    # Fix B: Wrap upcoming table in .upcoming-table-scroll wrapper
    old_table_block = """					<?php else : ?>
						<table class="sa-table upcoming-table">"""
    new_table_block = """					<?php else : ?>
						<div class="upcoming-table-scroll">
						<table class="sa-table upcoming-table">"""

    old_table_end = """						</table>
					<?php endif; ?>"""
    new_table_end = """						</table>
						</div>
					<?php endif; ?>"""

    if old_table_block in core_content and old_table_end in core_content:
        core_content = core_content.replace(old_table_block, new_table_block, 1)
        core_content = core_content.replace(old_table_end, new_table_end, 1)
        print("[THEME] Wrapped upcoming-table in .upcoming-table-scroll container")
    else:
        print("[WARN] upcoming-table markup pattern not matched exactly; applying regex wrap")
        core_content = re.sub(
            r'(<table class="sa-table upcoming-table">[\s\S]*?</table>)',
            r'<div class="upcoming-table-scroll">\n\1\n</div>',
            core_content
        )

    core_file.write_text(core_content, encoding="utf-8")

    # 3. Package new zip
    DIST_ZIP.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_ZIP.parent.mkdir(parents=True, exist_ok=True)

    for out_path in [OUTPUT_ZIP, DIST_ZIP]:
        if out_path.exists():
            out_path.unlink()
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z_out:
            for root, dirs, files in os.walk(target_dir):
                for f in files:
                    full_p = Path(root) / f
                    arcname = full_p.relative_to(BUILD_DIR)
                    z_out.write(full_p, arcname)
        print(f"[THEME] Successfully built {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_theme()
