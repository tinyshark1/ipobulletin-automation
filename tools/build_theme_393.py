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
LIVE_THEME_SLUG = "ipobulletin-v3.9.2"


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

    # CRITICAL FIX (Claude blocker): Keep exact live theme slug so WordPress
    # performs an in-place upgrade and does not reset Customizer settings or menus.
    if theme_dir.name != LIVE_THEME_SLUG:
        raise RuntimeError(f"Expected extracted theme folder '{LIVE_THEME_SLUG}', found '{theme_dir.name}'")
    target_dir = theme_dir

    # 1. Patch style.css
    style_file = target_dir / "style.css"
    style_content = style_file.read_text(encoding="utf-8")
    
    # Bump version
    style_content, count = re.subn(
        r"(Version:\s*)3\.9\.\d+",
        r"\g<1>3.9.3",
        style_content
    )
    if count == 0:
        raise RuntimeError("Version: 3.9.x string not found in style.css")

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

    # Fix A: Remove double "IPOs IPOs" bug - fail if not matched exactly
    old_printf = "printf( esc_html__( 'View all %s IPOs', 'ipo-bulletin' ), esc_html( $panel['label'] ) );"
    new_printf = "printf( esc_html__( 'View all %s', 'ipo-bulletin' ), esc_html( $panel['label'] ) );"
    if old_printf not in core_content:
        raise RuntimeError(f"Exact string pattern {old_printf!r} not found in inc/ipo-core.php")
    core_content = core_content.replace(old_printf, new_printf, 1)
    print("[THEME] Fixed double 'IPOs IPOs' label in inc/ipo-core.php")

    # Fix B: Wrap upcoming table in .upcoming-table-scroll wrapper - fail if not matched exactly
    nl = "\r\n" if "\r\n" in core_content else "\n"
    open_table = '\t\t\t\t\t\t<table class="sa-table upcoming-table">'
    wrapped_open_table = f'\t\t\t\t\t\t<div class="upcoming-table-scroll">{nl}\t\t\t\t\t\t<table class="sa-table upcoming-table">'

    close_table = f'\t\t\t\t\t\t</table>{nl}\t\t\t\t\t<?php endif; ?>'
    wrapped_close_table = f'\t\t\t\t\t\t</table>{nl}\t\t\t\t\t\t</div>{nl}\t\t\t\t\t<?php endif; ?>'

    if open_table not in core_content:
        raise RuntimeError(f"Exact open_table pattern not found in inc/ipo-core.php")
    if close_table not in core_content:
        raise RuntimeError(f"Exact close_table pattern not found in inc/ipo-core.php")

    core_content = core_content.replace(open_table, wrapped_open_table, 1)
    core_content = core_content.replace(close_table, wrapped_close_table, 1)
    print("[THEME] Wrapped upcoming-table in .upcoming-table-scroll container")

    core_file.write_text(core_content, encoding="utf-8")

    # 3. Patch assets/js/main.js: Fix intermittent tab failure from deferred caching
    js_file = target_dir / "assets" / "js" / "main.js"
    js_content = js_file.read_text(encoding="utf-8")

    js_nl = "\r\n" if "\r\n" in js_content else "\n"
    old_dom_start = "document.addEventListener('DOMContentLoaded', function () {"
    new_dom_start = "function ipobInitAll() {"
    if old_dom_start not in js_content:
        raise RuntimeError("Exact DOMContentLoaded listener start not found in assets/js/main.js")
    
    closing_dom = f"{js_nl}{js_nl}}});{js_nl}"
    if closing_dom not in js_content:
        closing_dom = f"{js_nl}{js_nl}}});"
        if closing_dom not in js_content:
            raise RuntimeError("Exact closing '});' for DOMContentLoaded not found in assets/js/main.js")

    new_closing_dom = f"""{js_nl}{js_nl}}}
if (document.readyState === 'loading') {{
  document.addEventListener('DOMContentLoaded', ipobInitAll);
}} else {{
  ipobInitAll();
}}{js_nl}"""

    js_content = js_content.replace(old_dom_start, new_dom_start, 1)
    js_content = js_content.replace(closing_dom, new_closing_dom, 1)
    js_file.write_text(js_content, encoding="utf-8")
    print("[THEME] Patched assets/js/main.js with document.readyState caching guard for tabs")

    # 4. Patch functions.php: Eliminate duplicate meta description on static pages when AIOSEO is active
    # and disable standalone analytics.php (Site Kit is the sole tracking source)
    fn_file = target_dir / "functions.php"
    fn_content = fn_file.read_text(encoding="utf-8")

    old_aioseo_check = "if ( $custom && ! did_action( 'aioseo_head' ) ) {"
    new_aioseo_check = "if ( $custom && ! did_action( 'aioseo_head' ) && ! function_exists( 'aioseo' ) && ! defined( 'AIOSEO_VERSION' ) && ! class_exists( 'AIOSEO\\\\Plugin\\\\AIOSEO' ) ) {"
    if old_aioseo_check not in fn_content:
        raise RuntimeError(f"Exact string pattern {old_aioseo_check!r} not found in functions.php")
    fn_content = fn_content.replace(old_aioseo_check, new_aioseo_check, 1)

    old_analytics_req = "require_once get_template_directory() . '/inc/analytics.php';"
    new_analytics_req = (
        "// Standalone analytics disabled: Google Site Kit manages primary GA4 (GT-T5JNTPMZ) to prevent double-counting tag emission.\n"
        "// require_once get_template_directory() . '/inc/analytics.php';"
    )
    if old_analytics_req not in fn_content:
        raise RuntimeError(f"Exact string pattern {old_analytics_req!r} not found in functions.php")
    fn_content = fn_content.replace(old_analytics_req, new_analytics_req, 1)
    fn_file.write_text(fn_content, encoding="utf-8")
    print("[THEME] Patched functions.php: strict AIOSEO guard added, standalone analytics.php require disabled")

    # 5. Patch inc/analytics.php: Guard against Site Kit and eliminate hardcoded default GA4 ID
    analytics_file = target_dir / "inc" / "analytics.php"
    analytics_content = analytics_file.read_text(encoding="utf-8")

    old_tracking_start = "function ipob_output_head_tracking() {\n\t$ga4_id = trim( get_theme_mod( 'ipob_ga4_id', 'G-5SSGH8LG5W' ) );\n\tif ( empty( $ga4_id ) ) {\n\t\t$ga4_id = 'G-5SSGH8LG5W';\n\t}"
    if old_tracking_start not in analytics_content:
        old_tracking_start_crlf = "function ipob_output_head_tracking() {\r\n\t$ga4_id = trim( get_theme_mod( 'ipob_ga4_id', 'G-5SSGH8LG5W' ) );\r\n\tif ( empty( $ga4_id ) ) {\r\n\t\t$ga4_id = 'G-5SSGH8LG5W';\r\n\t}"
        if old_tracking_start_crlf not in analytics_content:
            raise RuntimeError("Exact ipob_output_head_tracking signature not found in inc/analytics.php")
        old_tracking_start = old_tracking_start_crlf

    new_tracking_start = (
        "function ipob_output_head_tracking() {\n"
        "\t// If Google Site Kit is active, return early (prevent double-counting)\n"
        "\tif ( defined( 'GOOGLESITEKIT_VERSION' ) || class_exists( 'Google\\\\Site_Kit\\\\Plugin' ) || did_action( 'googlesitekit_head' ) ) {\n"
        "\t\treturn;\n"
        "\t}\n"
        "\t$ga4_id = trim( get_theme_mod( 'ipob_ga4_id', '' ) );\n"
        "\tif ( empty( $ga4_id ) ) {\n"
        "\t\treturn;\n"
        "\t}"
    )
    if "\r\n" in analytics_content:
        new_tracking_start = new_tracking_start.replace("\n", "\r\n")

    analytics_content = analytics_content.replace(old_tracking_start, new_tracking_start, 1)

    # Purge any remaining occurrence of the hardcoded default ID across settings, controls, and docstrings
    analytics_content = analytics_content.replace("'G-5SSGH8LG5W'", "''")
    analytics_content = analytics_content.replace("G-5SSGH8LG5W", "G-XXXXXXXXXX")

    analytics_file.write_text(analytics_content, encoding="utf-8")
    print("[THEME] Patched inc/analytics.php: Site Kit guard active, hardcoded GA4 default removed")

    # 6. Package new zip
    REVIEW_ZIP = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipobulletin-v3.9.3.zip"
    REVIEW_ZIP.parent.mkdir(parents=True, exist_ok=True)
    DIST_ZIP.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_ZIP.parent.mkdir(parents=True, exist_ok=True)

    for out_path in [OUTPUT_ZIP, DIST_ZIP, REVIEW_ZIP]:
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
