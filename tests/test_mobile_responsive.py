import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v3.9.3.zip"
LIVE_SLUG = "ipobulletin-v3.9.2"


def test_theme_393_zip_exists():
    assert THEME_ZIP.exists(), f"Theme zip not found at {THEME_ZIP}"
    assert THEME_ZIP.stat().st_size > 100_000


def test_theme_folder_name_equals_live_slug():
    """Ensure top-level folder inside zip strictly matches the live theme slug.
    
    If the folder name changes in WordPress, WP treats it as a brand new theme,
    which drops Customizer settings, active widgets, and menu location assignments.
    """
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        top_folders = set(name.split("/")[0] for name in z.namelist() if "/" in name)
        assert top_folders == {LIVE_SLUG}, f"Expected top-level folder to be {{{LIVE_SLUG}}}, got {top_folders}"
        assert all(name.startswith(f"{LIVE_SLUG}/") for name in z.namelist())


def test_double_ipos_label_fixed():
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        core_php = z.read(f"{LIVE_SLUG}/inc/ipo-core.php").decode("utf-8")
        # Ensure the buggy format string is removed
        assert "View all %s IPOs" not in core_php, "Found uncorrected 'View all %s IPOs' which causes 'Mainboard IPOs IPOs'"
        assert "View all %s" in core_php, "Corrected 'View all %s' format string not found"


def test_upcoming_table_scroll_container_real_containment():
    """Assert real wrapper opens before and closes after upcoming-table in built ipo-core.php."""
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        core_php = z.read(f"{LIVE_SLUG}/inc/ipo-core.php").decode("utf-8")
        
        wrapper_open = '<div class="upcoming-table-scroll">'
        table_open = '<table class="sa-table upcoming-table">'
        table_close = '</table>'
        wrapper_close = '</div>'

        open_wrapper_idx = core_php.find(wrapper_open)
        open_table_idx = core_php.find(table_open)
        
        assert open_wrapper_idx != -1, f"Missing {wrapper_open} in built inc/ipo-core.php"
        assert open_table_idx != -1, f"Missing {table_open} in built inc/ipo-core.php"
        assert open_wrapper_idx < open_table_idx, f"Wrapper must open BEFORE table"

        close_table_idx = core_php.find(table_close, open_table_idx)
        close_wrapper_idx = core_php.find(wrapper_close, close_table_idx)

        assert close_table_idx != -1, f"Missing {table_close} after table opening"
        assert close_wrapper_idx != -1, f"Missing {wrapper_close} after table closing"
        assert close_table_idx < close_wrapper_idx, f"Wrapper must close AFTER table"


def test_mobile_responsive_css_rules():
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        style_css = z.read(f"{LIVE_SLUG}/style.css").decode("utf-8")
        assert "Version: 3.9.3" in style_css
        assert ".upcoming-table-scroll" in style_css
        assert "overflow-x: auto" in style_css
        assert "overflow: hidden" in style_css or "overflow:hidden" in style_css
        assert ".ipo-tabs-section::after" in style_css or "linear-gradient" in style_css


def test_tabs_ready_state_caching_guard():
    """Ensure assets/js/main.js has document.readyState check so delayed/deferred execution initializes tabs."""
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        js = z.read(f"{LIVE_SLUG}/assets/js/main.js").decode("utf-8", errors="replace")
        assert "document.readyState === 'loading'" in js
        assert "DOMContentLoaded" in js


def test_duplicate_meta_description_fallback_guarded():
    """Ensure functions.php does not output raw meta description when AIOSEO is active."""
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        fn_php = z.read(f"{LIVE_SLUG}/functions.php").decode("utf-8")
        assert "function_exists( 'aioseo' )" in fn_php
        assert "defined( 'AIOSEO_VERSION' )" in fn_php


def test_analytics_disabled_when_sitekit_active():
    """Verify built theme guards against duplicate GA4 tags when Google Site Kit is active (Claude 17 Oct Blocker).
    
    1. functions.php disables unconditional require of inc/analytics.php.
    2. inc/analytics.php contains strict check for GOOGLESITEKIT_VERSION / Google\\Site_Kit\\Plugin.
    3. inc/analytics.php has NO hardcoded 'G-5SSGH8LG5W' fallback so it never outputs a tag without explicit config.
    """
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        fn_php = z.read(f"{LIVE_SLUG}/functions.php").decode("utf-8")
        analytics_php = z.read(f"{LIVE_SLUG}/inc/analytics.php").decode("utf-8")

        # 1. functions.php does NOT require inc/analytics.php unconditionally
        assert "// require_once get_template_directory() . '/inc/analytics.php';" in fn_php

        # 2. Hardcoded fallback ID 'G-5SSGH8LG5W' is completely eliminated
        assert "G-5SSGH8LG5W" not in analytics_php, "Found forbidden hardcoded GA4 ID 'G-5SSGH8LG5W' in inc/analytics.php"

        # 3. inc/analytics.php guards against Site Kit
        assert "GOOGLESITEKIT_VERSION" in analytics_php
        assert "Google\\\\Site_Kit\\\\Plugin" in analytics_php or "Google\\Site_Kit\\Plugin" in analytics_php


def test_theme_for_review_zip_exists():
    """Verify package exists in h-a-exchange/antigravity-notes/for-review/ per Claude standing rule."""
    review_zip = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipobulletin-v3.9.3.zip"
    assert review_zip.exists(), f"Review zip not found at {review_zip}"
    assert review_zip.stat().st_size > 100_000
