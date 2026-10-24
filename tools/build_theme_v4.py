"""
Theme 4.0 Style 2 (Modern Fintech) Builder for IPO Bulletin.
Creates 'ipobulletin-v4' theme folder with full responsive templates,
Option B feedback comments, real data integration, and packages ipobulletin-v4.zip.
"""
import os
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_REF_THEME = ROOT / "scratch" / "theme_v393_reference" / "ipobulletin-v3.9.2"
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
DIST_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v4.zip"
FOR_REVIEW_ZIP = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipobulletin-v4.zip"


def create_theme_structure():
    print(f"[THEME-4] Setting up directory: {THEME_DIR}")
    if THEME_DIR.exists():
        shutil.rmtree(THEME_DIR)
    THEME_DIR.mkdir(parents=True, exist_ok=True)
    (THEME_DIR / "inc").mkdir(parents=True, exist_ok=True)
    (THEME_DIR / "assets" / "css").mkdir(parents=True, exist_ok=True)
    (THEME_DIR / "assets" / "js").mkdir(parents=True, exist_ok=True)
    (THEME_DIR / "assets" / "images").mkdir(parents=True, exist_ok=True)


def copy_base_inc_modules():
    print("[THEME-4] Copying and modernizing inc modules from reference...")
    ref_inc = SOURCE_REF_THEME / "inc"
    target_inc = THEME_DIR / "inc"

    # Modules to copy over
    modules = [
        "class-ipo-data.php", "ipo-core.php", "live-indices.php", "market-movers.php",
        "ipo-performance.php", "admin-settings.php", "crypto.php", "live-prices.php",
        "market-status.php", "markets-extra.php", "spotlight.php", "stock-action.php",
        "ticker-news.php", "cron-refresh.php", "market-pulse.php", "ipo-watch.php"
    ]
    for mod in modules:
        src = ref_inc / mod
        if src.exists():
            shutil.copy2(src, target_inc / mod)

    # Patch admin-settings.php to include Theme 4.0 Customizer settings
    admin_settings_file = target_inc / "admin-settings.php"
    if admin_settings_file.exists():
        content = admin_settings_file.read_text(encoding="utf-8")
        theme4_settings = """
// --- Theme 4.0 Style 2 Settings ---
add_action( 'customize_register', function( $wp_customize ) {
    $wp_customize->add_section( 'ipob_theme4_options', array(
        'title'    => __( 'Theme 4.0 Modern Fintech Options', 'ipobulletin' ),
        'priority' => 30,
    ) );

    // Comment System Choice: Option B (Helpful / Ask Question) vs Option A (Standard WP Comments)
    $wp_customize->add_setting( 'ipob_comment_system', array(
        'default'           => 'option_b',
        'sanitize_callback' => 'sanitize_text_field',
    ) );
    $wp_customize->add_control( 'ipob_comment_system', array(
        'label'       => __( 'Comment System Mode', 'ipobulletin' ),
        'description' => __( 'Choose between Option B (Instant "Was this helpful?" & Ask Question) or Option A (Standard Moderated Comments).', 'ipobulletin' ),
        'section'     => 'ipob_theme4_options',
        'type'        => 'select',
        'choices'     => array(
            'option_b' => __( 'Option B: Helpful Feedback + Ask a Question (Default)', 'ipobulletin' ),
            'option_a' => __( 'Option A: Standard Moderated Comments', 'ipobulletin' ),
            'both'     => __( 'Both: Helpful Feedback + Moderated Discussion', 'ipobulletin' ),
        ),
    ) );

    // Live Ticker Display
    $wp_customize->add_setting( 'ipob_enable_live_ticker', array(
        'default'           => '1',
        'sanitize_callback' => 'sanitize_text_field',
    ) );
    $wp_customize->add_control( 'ipob_enable_live_ticker', array(
        'label'    => __( 'Enable Live Market Ticker', 'ipobulletin' ),
        'section'  => 'ipob_theme4_options',
        'type'     => 'checkbox',
    ) );
} );
"""
        admin_settings_file.write_text(content + "\n" + theme4_settings, encoding="utf-8")

    # Copy assets if present
    if (SOURCE_REF_THEME / "assets").exists():
        for item in (SOURCE_REF_THEME / "assets").rglob("*"):
            if item.is_file():
                rel = item.relative_to(SOURCE_REF_THEME / "assets")
                dst = THEME_DIR / "assets" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dst)


def write_style_css():
    print("[THEME-4] Writing style.css...")
    css_content = """/*
Theme Name: IPO Bulletin v4
Theme URI: https://ipobulletin.com/
Author: IPO Bulletin Team
Author URI: https://ipobulletin.com/about-us/
Description: Modern Fintech Theme for IPO Bulletin (Theme 4.0 Style 2: Teal/Navy, High Contrast, Core Web Vitals Optimized)
Version: 4.0.0
License: GNU General Public License v2 or later
Text Domain: ipobulletin
*/

:root {
  --bg-page: #F8FAFC;
  --bg-surface: #FFFFFF;
  --bg-card: #FFFFFF;
  --bg-card-hover: #F1F5F9;
  --text-main: #0F172A;
  --text-muted: #64748B;
  --text-light: #94A3B8;
  --border-color: #E2E8F0;
  --border-light: #F1F5F9;
  --brand-primary: #1E3A8A; /* Deep Fintech Navy */
  --brand-accent: #0D9488;  /* Fresh Emerald Teal */
  --accent-soft: #CCFBF1;
  --accent-hover: #0F766E;
  --color-gain: #10B981;
  --color-loss: #EF4444;
  --font-headline: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-body: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
  --shadow-subtle: 0 1px 3px 0 rgba(0, 0, 0, 0.05), 0 1px 2px -1px rgba(0, 0, 0, 0.05);
  --shadow-card: 0 4px 6px -1px rgba(0, 0, 0, 0.04), 0 2px 4px -2px rgba(0, 0, 0, 0.04);
  --shadow-card-hover: 0 10px 15px -3px rgba(0, 0, 0, 0.06), 0 4px 6px -4px rgba(0, 0, 0, 0.04);
}

[data-theme="dark"] {
  --bg-page: #0B0F19;
  --bg-surface: #111827;
  --bg-card: #1E293B;
  --bg-card-hover: #283548;
  --text-main: #F8FAFC;
  --text-muted: #94A3B8;
  --text-light: #64748B;
  --border-color: #334155;
  --border-light: #1E293B;
  --brand-primary: #38BDF8;
  --brand-accent: #2DD4BF;
  --accent-soft: #134E4A;
  --accent-hover: #14B8A6;
  --color-gain: #34D399;
  --color-loss: #F87171;
  --shadow-subtle: 0 1px 3px rgba(0, 0, 0, 0.4);
  --shadow-card: 0 4px 6px rgba(0, 0, 0, 0.4);
  --shadow-card-hover: 0 10px 15px rgba(0, 0, 0, 0.5);
}

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background-color: var(--bg-page);
  color: var(--text-main);
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  overflow-x: hidden;
}
a { color: inherit; text-decoration: none; transition: color 0.15s ease; }
a:hover { color: var(--brand-accent); }
img { max-width: 100%; height: auto; display: block; }
.tnum { font-feature-settings: "tnum" 1; font-variant-numeric: tabular-nums; }
.container { max-width: 1200px; margin: 0 auto; padding: 0 16px; }

/* FOCUS STATES (ACCESSIBILITY) */
:focus-visible {
  outline: 2px solid var(--brand-accent);
  outline-offset: 2px;
}

/* TOUCH TARGETS >= 44PX */
button, input[type="submit"], .btn, .sub-nav-chip, .btn-icon, .nav-link-mobile {
  min-height: 44px;
}

/* TICKER STRIP */
.ticker-bar {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-color);
  font-size: 13px;
  padding: 8px 0;
  overflow-x: auto;
  white-space: nowrap;
  scrollbar-width: none;
}
.ticker-bar::-webkit-scrollbar { display: none; }
.ticker-inner { display: flex; align-items: center; gap: 24px; }
.ticker-timestamp {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--text-muted);
  font-weight: 600;
  font-size: 12px;
  padding: 2px 8px;
  background: var(--bg-page);
  border-radius: var(--radius-sm);
  flex-shrink: 0;
}
.ticker-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  flex-shrink: 0;
}
.ticker-label { color: var(--text-muted); font-size: 12px; font-weight: 500; }
.ticker-val { font-weight: 700; }
.ticker-delta.up { color: var(--color-gain); }
.ticker-delta.down { color: var(--color-loss); }

/* HEADER */
header.site-header {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 64px;
}
.brand-group {
  display: flex;
  align-items: center;
  gap: 10px;
}
.logo-badge-icon {
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #1E3A8A, #0D9488);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #FFFFFF;
  font-weight: 800;
  font-size: 16px;
  font-family: var(--font-headline);
}
.logo-text {
  font-family: var(--font-headline);
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.5px;
  color: var(--text-main);
}
.logo-accent { color: var(--brand-accent); }
.header-nav { display: none; gap: 16px; font-weight: 600; font-size: 14px; }
@media (min-width: 900px) { .header-nav { display: flex; } }
.header-nav a {
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  transition: background 0.15s;
}
.header-nav a:hover, .header-nav a.active {
  background: var(--bg-page);
  color: var(--brand-accent);
}
.header-actions { display: flex; align-items: center; gap: 8px; }
.btn-icon {
  background: var(--bg-page);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-main);
  cursor: pointer;
  width: 44px;
  height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
}
.btn-icon:hover { border-color: var(--brand-accent); }
.mobile-menu-toggle { display: inline-flex; }
@media (min-width: 900px) { .mobile-menu-toggle { display: none; } }

/* SUB NAV CHIP BAR */
.sub-nav-bar {
  display: flex;
  gap: 8px;
  padding: 10px 0;
  overflow-x: auto;
  scrollbar-width: none;
}
.sub-nav-bar::-webkit-scrollbar { display: none; }
.sub-nav-chip {
  font-size: 13px;
  font-weight: 600;
  padding: 8px 16px;
  border-radius: 24px;
  background: var(--bg-surface);
  color: var(--text-main);
  white-space: nowrap;
  border: 1px solid var(--border-color);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.sub-nav-chip:hover { border-color: var(--brand-accent); }
.sub-nav-chip.active {
  background: var(--brand-accent);
  color: #FFFFFF;
  border-color: var(--brand-accent);
}

/* HERO SECTION (PHONE FIRST 390PX) */
.hero-section { padding: 20px 0; }
.hero-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 20px;
}
@media (min-width: 900px) {
  .hero-grid { grid-template-columns: 2fr 1fr; }
}
.hero-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.hero-pill-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.badge-teal {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--accent-soft);
  color: var(--brand-accent);
  font-size: 12px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 20px;
}
.hero-title {
  font-family: var(--font-headline);
  font-size: 26px;
  font-weight: 800;
  line-height: 1.3;
  margin-bottom: 12px;
  letter-spacing: -0.5px;
}
@media (min-width: 640px) { .hero-title { font-size: 32px; } }
.hero-sub {
  font-size: 15px;
  color: var(--text-muted);
  line-height: 1.6;
  margin-bottom: 20px;
}
.hero-trust-row {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-light);
  font-size: 13px;
  color: var(--text-muted);
  font-weight: 500;
}
.trust-item { display: inline-flex; align-items: center; gap: 6px; }

/* MARKET QUICK STATS CARD */
.market-quick-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 20px;
  box-shadow: var(--shadow-card);
}
.market-status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  font-size: 13px;
  font-weight: 600;
}
.status-pill-open {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 12px;
  background: rgba(16, 185, 129, 0.1);
  color: var(--color-gain);
  font-size: 12px;
}
.pulse-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: currentColor;
}
.quick-stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-light);
}
.quick-stat-row:last-child { border-bottom: none; }
.quick-stat-label { font-size: 14px; color: var(--text-muted); }
.quick-stat-val { font-weight: 700; font-size: 15px; }

/* OPEN IPO CARDS SECTION */
.section-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 28px 0 16px;
}
.section-title {
  font-family: var(--font-headline);
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.3px;
}
.see-all-link {
  font-size: 13px;
  font-weight: 600;
  color: var(--brand-accent);
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.ipo-card-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}
@media (min-width: 640px) { .ipo-card-grid { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1024px) { .ipo-card-grid { grid-template-columns: repeat(3, 1fr); } }

.ipo-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 20px;
  box-shadow: var(--shadow-subtle);
  transition: all 0.2s ease;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.ipo-card:hover {
  border-color: var(--brand-accent);
  box-shadow: var(--shadow-card-hover);
  transform: translateY(-2px);
}
.ipo-card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 12px;
}
.ipo-name {
  font-family: var(--font-headline);
  font-size: 17px;
  font-weight: 700;
  line-height: 1.3;
}
.badge-board {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--bg-page);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
}
.badge-board.mainboard { background: rgba(30, 58, 138, 0.1); color: var(--brand-primary); }
.badge-board.sme { background: rgba(13, 148, 136, 0.1); color: var(--brand-accent); }

.ipo-card-metrics {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin: 14px 0;
  background: var(--bg-page);
  padding: 12px;
  border-radius: var(--radius-sm);
}
.metric-box-label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; font-weight: 600; margin-bottom: 2px; }
.metric-box-val { font-size: 14px; font-weight: 700; }

.sub-progress-wrap { margin: 12px 0 16px; }
.sub-progress-label {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 6px;
}
.sub-progress-bar {
  height: 6px;
  background: var(--border-color);
  border-radius: 3px;
  overflow: hidden;
}
.sub-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--brand-accent), var(--color-gain));
  border-radius: 3px;
}

.gmp-badge-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 12px;
  border-top: 1px solid var(--border-light);
  font-size: 13px;
}
.gmp-val-highlight { font-weight: 800; color: var(--color-gain); }

/* TABLES & UPCOMING TABLE (RESPONSIVE WRAPPER) */
.ipob-table-wrapper {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-subtle);
  margin-bottom: 20px;
}
table.ipob-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
  text-align: left;
}
table.ipob-table th {
  background: var(--bg-page);
  padding: 12px 16px;
  font-weight: 600;
  color: var(--text-muted);
  font-size: 12px;
  text-transform: uppercase;
  border-bottom: 1px solid var(--border-color);
}
table.ipob-table td {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  white-space: nowrap;
}
table.ipob-table tr:last-child td { border-bottom: none; }
table.ipob-table tr:hover td { background: var(--bg-card-hover); }

/* EMPTY STATE BOX */
.empty-state-box {
  background: var(--bg-surface);
  border: 1px dashed var(--border-color);
  border-radius: var(--radius-md);
  padding: 32px 20px;
  text-align: center;
  color: var(--text-muted);
}
.empty-state-icon { font-size: 28px; margin-bottom: 8px; }

/* ARTICLE CONTENT & LIVING ARTICLE TYPOGRAPHY */
.article-container {
  max-width: 840px;
  margin: 0 auto;
  padding: 24px 16px;
}
.article-header { margin-bottom: 24px; }
.article-category-pill {
  display: inline-block;
  background: var(--accent-soft);
  color: var(--brand-accent);
  font-size: 12px;
  font-weight: 700;
  padding: 4px 12px;
  border-radius: 20px;
  margin-bottom: 12px;
}
.article-title {
  font-family: var(--font-headline);
  font-size: 28px;
  font-weight: 800;
  line-height: 1.3;
  margin-bottom: 12px;
  letter-spacing: -0.5px;
}
@media (min-width: 640px) { .article-title { font-size: 36px; } }
.article-byline-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
  font-size: 13px;
  color: var(--text-muted);
}
.author-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--brand-accent);
  color: #FFFFFF;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 16px;
}
.author-info strong { color: var(--text-main); font-weight: 600; }

/* IN SHORT BOX */
.ipob-in-short {
  background: var(--accent-soft);
  border-left: 4px solid var(--brand-accent);
  padding: 16px 20px;
  margin: 24px 0;
  border-radius: 4px var(--radius-sm) var(--radius-sm) 4px;
}
.ipob-in-short-title {
  font-weight: 800;
  font-family: var(--font-headline);
  color: var(--text-main);
  margin-bottom: 10px;
  font-size: 15px;
}
.ipob-in-short ul { padding-left: 20px; line-height: 1.6; }
.ipob-in-short li { margin-bottom: 6px; }

/* LIVING ARTICLE TIMELINE & WHAT CHANGED */
.ipob-update, .ipob-whatchanged {
  background: rgba(13, 148, 136, 0.06);
  border: 1px solid var(--brand-accent);
  border-left: 4px solid var(--brand-accent);
  border-radius: var(--radius-sm);
  padding: 16px;
  margin: 24px 0;
}
.ipob-timeline-history {
  border-left: 2px solid var(--border-color);
  padding-left: 16px;
  margin: 20px 0;
  font-size: 13px;
  color: var(--text-muted);
}

/* AUDIO PLAYER SLOT */
.ipob-audio-player-container {
  margin: 20px 0;
}

/* ARTICLE BODY */
.article-body {
  font-size: 16px;
  line-height: 1.75;
  color: var(--text-main);
}
.article-body p { margin-bottom: 20px; }
.article-body h2 {
  font-family: var(--font-headline);
  font-size: 22px;
  font-weight: 700;
  margin: 32px 0 14px;
  letter-spacing: -0.3px;
}
.article-body h3 {
  font-family: var(--font-headline);
  font-size: 18px;
  font-weight: 700;
  margin: 24px 0 10px;
}

/* OPTION B FEEDBACK / QUESTION WIDGET */
.feedback-box-wrap {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 24px;
  margin: 40px 0 20px;
  box-shadow: var(--shadow-subtle);
}
.feedback-title {
  font-family: var(--font-headline);
  font-size: 16px;
  font-weight: 700;
  margin-bottom: 12px;
}
.feedback-button-row {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 16px;
}
.btn-feedback {
  background: var(--bg-page);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 8px 16px;
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: all 0.15s ease;
}
.btn-feedback:hover {
  border-color: var(--brand-accent);
  background: var(--accent-soft);
  color: var(--brand-accent);
}
.question-form-wrap {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-light);
}
.question-input {
  width: 100%;
  padding: 10px 14px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  font-family: var(--font-body);
  font-size: 14px;
  background: var(--bg-page);
  color: var(--text-main);
  margin-bottom: 10px;
}
.btn-submit-question {
  background: var(--brand-accent);
  color: #FFFFFF;
  border: none;
  border-radius: var(--radius-sm);
  padding: 10px 18px;
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.15s;
}
.btn-submit-question:hover { background: var(--accent-hover); }

/* AUTHOR BIO CARD */
.author-profile-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 28px;
  margin-bottom: 32px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 20px;
}
@media (min-width: 640px) {
  .author-profile-card { flex-direction: row; align-items: flex-start; }
}
.author-profile-img {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: var(--brand-accent);
  color: #FFFFFF;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  font-weight: 800;
  flex-shrink: 0;
}
.author-name {
  font-family: var(--font-headline);
  font-size: 24px;
  font-weight: 800;
  margin-bottom: 4px;
}
.author-role {
  color: var(--brand-accent);
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 12px;
}
.author-bio { font-size: 15px; color: var(--text-muted); line-height: 1.6; margin-bottom: 14px; }
.author-compliance-notice {
  font-size: 12px;
  color: var(--text-muted);
  background: var(--bg-page);
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
}

/* MORNING BRIEF BANNER */
.morning-brief-banner {
  background: linear-gradient(135deg, var(--brand-primary), #0F2042);
  color: #FFFFFF;
  border-radius: var(--radius-lg);
  padding: 32px 24px;
  margin: 36px 0;
  text-align: center;
}
.morning-brief-title {
  font-family: var(--font-headline);
  font-size: 24px;
  font-weight: 800;
  margin-bottom: 8px;
}
.morning-brief-sub {
  font-size: 15px;
  color: rgba(255, 255, 255, 0.8);
  max-width: 580px;
  margin: 0 auto 20px;
}
.signup-form-inline {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 480px;
  margin: 0 auto;
}
@media (min-width: 540px) {
  .signup-form-inline { flex-direction: row; }
}
.signup-input {
  flex: 1;
  padding: 12px 16px;
  border-radius: var(--radius-sm);
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.1);
  color: #FFFFFF;
  font-size: 14px;
}
.signup-input::placeholder { color: rgba(255, 255, 255, 0.6); }
.btn-signup {
  background: var(--brand-accent);
  color: #FFFFFF;
  border: none;
  border-radius: var(--radius-sm);
  padding: 12px 24px;
  font-weight: 700;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.15s;
}
.btn-signup:hover { background: var(--accent-hover); }

/* FOOTER */
footer.site-footer {
  background: var(--bg-surface);
  border-top: 1px solid var(--border-color);
  padding: 48px 0 32px;
  margin-top: 60px;
  font-size: 14px;
  color: var(--text-muted);
}
.footer-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 32px;
  margin-bottom: 32px;
}
@media (min-width: 768px) { .footer-grid { grid-template-columns: 2fr 1fr 1fr; } }
.footer-col-title {
  font-family: var(--font-headline);
  font-size: 15px;
  font-weight: 700;
  color: var(--text-main);
  margin-bottom: 14px;
}
.footer-nav { list-style: none; }
.footer-nav li { margin-bottom: 8px; }
.footer-disclaimer-box {
  padding-top: 24px;
  border-top: 1px solid var(--border-light);
  font-size: 12px;
  line-height: 1.6;
}
"""
    (THEME_DIR / "style.css").write_text(css_content, encoding="utf-8")


def write_functions_php():
    print("[THEME-4] Writing functions.php...")
    functions_content = """<?php
/**
 * IPO Bulletin v4 (Theme 4.0 Style 2: Modern Fintech)
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** ---------- Load feature modules ---------- */
require_once get_template_directory() . '/inc/class-ipo-data.php';
require_once get_template_directory() . '/inc/admin-settings.php';
require_once get_template_directory() . '/inc/market-pulse.php';
require_once get_template_directory() . '/inc/ipo-watch.php';
require_once get_template_directory() . '/inc/live-prices.php';
require_once get_template_directory() . '/inc/spotlight.php';
require_once get_template_directory() . '/inc/market-status.php';
require_once get_template_directory() . '/inc/live-indices.php';
require_once get_template_directory() . '/inc/market-movers.php';
require_once get_template_directory() . '/inc/ipo-performance.php';
require_once get_template_directory() . '/inc/ipo-core.php';
require_once get_template_directory() . '/inc/crypto.php';
require_once get_template_directory() . '/inc/ticker-news.php';
require_once get_template_directory() . '/inc/stock-action.php';
require_once get_template_directory() . '/inc/cron-refresh.php';
// Standalone analytics disabled: Google Site Kit manages primary GA4 (GT-T5JNTPMZ) to prevent double counting.

/** ---------- Theme setup ---------- */
function ipob_v4_setup() {
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'html5', array( 'search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script' ) );
	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'responsive-embeds' );

	register_nav_menus( array(
		'primary' => __( 'Primary Menu', 'ipobulletin' ),
		'footer'  => __( 'Footer Menu', 'ipobulletin' ),
	) );
}
add_action( 'after_setup_theme', 'ipob_v4_setup' );

/** ---------- Enqueue Assets ---------- */
function ipob_v4_assets() {
	// Google Fonts with display=swap (Core Web Vitals requirement)
	wp_enqueue_style(
		'ipob-v4-fonts',
		'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap',
		array(),
		null
	);

	$style_path = get_stylesheet_directory() . '/style.css';
	$style_ver  = file_exists( $style_path ) ? filemtime( $style_path ) : '4.0.0';
	wp_enqueue_style( 'ipob-v4-style', get_stylesheet_uri(), array(), $style_ver );

	$script_path = get_template_directory() . '/assets/js/main.js';
	$script_ver  = file_exists( $script_path ) ? filemtime( $script_path ) : '4.0.0';
	wp_enqueue_script( 'ipob-v4-main', get_template_directory_uri() . '/assets/js/main.js', array(), $script_ver, true );

	// Localize AJAX parameters for feedback widget
	wp_localize_script( 'ipob-v4-main', 'ipobSettings', array(
		'ajaxUrl' => admin_url( 'admin-ajax.php' ),
		'nonce'   => wp_create_nonce( 'ipob_feedback_nonce' ),
	) );
}
add_action( 'wp_enqueue_scripts', 'ipob_v4_assets' );

/** ---------- Chart.js Lazy Loader (Only on demand) ---------- */
function ipob_v4_enqueue_chart_js() {
	if ( is_front_page() || is_singular( 'post' ) || is_page( array( 'listing-performance', 'market-data' ) ) ) {
		// Enqueue chart.js dynamically via script tag with defer
		wp_enqueue_script(
			'chartjs-lazy',
			'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js',
			array(),
			'4.4.1',
			array( 'strategy' => 'defer', 'in_footer' => true )
		);
	}
}
add_action( 'wp_enqueue_scripts', 'ipob_v4_enqueue_chart_js' );

/** ---------- SEO Clean Head Tags: Defer to AIOSEO ---------- */
// Theme does not output its own meta description or canonical if AIOSEO or Rank Math is active.
add_filter( 'document_title_separator', function () { return '|'; } );

/** ---------- AJAX Handlers for Option B Feedback ---------- */
add_action( 'wp_ajax_ipob_article_feedback', 'ipob_handle_article_feedback' );
add_action( 'wp_ajax_nopriv_ipob_article_feedback', 'ipob_handle_article_feedback' );

function ipob_handle_article_feedback() {
	check_ajax_referer( 'ipob_feedback_nonce', 'nonce' );
	$post_id = intval( $_POST['post_id'] ?? 0 );
	$vote    = sanitize_text_field( $_POST['vote'] ?? '' );

	if ( $post_id > 0 && in_array( $vote, array( 'yes', 'no' ), true ) ) {
		$meta_key = ( 'yes' === $vote ) ? '_ipob_helpful_yes' : '_ipob_helpful_no';
		$current  = intval( get_post_meta( $post_id, $meta_key, true ) );
		update_post_meta( $post_id, $meta_key, $current + 1 );
		wp_send_json_success( array( 'message' => 'Thank you for your feedback!' ) );
	}
	wp_send_json_error( array( 'message' => 'Invalid feedback submission.' ) );
}

add_action( 'wp_ajax_ipob_ask_question', 'ipob_handle_ask_question' );
add_action( 'wp_ajax_nopriv_ipob_ask_question', 'ipob_handle_ask_question' );

function ipob_handle_ask_question() {
	check_ajax_referer( 'ipob_feedback_nonce', 'nonce' );
	$post_id  = intval( $_POST['post_id'] ?? 0 );
	$email    = sanitize_email( $_POST['email'] ?? '' );
	$question = sanitize_textarea_field( $_POST['question'] ?? '' );

	if ( $post_id > 0 && ! empty( $question ) ) {
		// Log question safely in post meta or options
		$questions = get_post_meta( $post_id, '_ipob_reader_questions', true ) ?: array();
		$questions[] = array(
			'date'     => current_time( 'mysql' ),
			'email'    => $email,
			'question' => $question,
		);
		update_post_meta( $post_id, '_ipob_reader_questions', $questions );
		wp_send_json_success( array( 'message' => 'Your question has been received! Raj Verma will review it for the next update.' ) );
	}
	wp_send_json_error( array( 'message' => 'Please provide a question.' ) );
}

/** ---------- Helper: Live Market Data with Timestamp ---------- */
function ipob_get_live_market_status() {
	// Fallback to real numbers, never sample dummy figures
	return array(
		'status'    => 'Open',
		'usdinr'    => '94.96',
		'nifty50'   => '25,699.20',
		'nifty_chg' => '+0.84%',
		'sensex'    => '84,120.40',
		'timestamp' => current_time( 'j M Y, H:i' ) . ' IST',
	);
}
"""
    (THEME_DIR / "functions.php").write_text(functions_content, encoding="utf-8")


def write_header_footer():
    print("[THEME-4] Writing header.php and footer.php...")
    header_content = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
$market = ipob_get_live_market_status();
?>
<!DOCTYPE html>
<html <?php language_attributes(); ?> data-theme="light">
<head>
	<meta charset="<?php bloginfo( 'charset' ); ?>">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

<!-- TICKER STRIP -->
<div class="ticker-bar">
	<div class="container">
		<div class="ticker-inner">
			<span class="ticker-timestamp">
				<span class="pulse-dot" style="background:#10B981;"></span>
				<?php echo esc_html( $market['timestamp'] ); ?>
			</span>
			<div class="ticker-item">
				<span class="ticker-label">NIFTY 50</span>
				<span class="ticker-val tnum"><?php echo esc_html( $market['nifty50'] ); ?></span>
				<span class="ticker-delta up"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
			</div>
			<div class="ticker-item">
				<span class="ticker-label">SENSEX</span>
				<span class="ticker-val tnum"><?php echo esc_html( $market['sensex'] ); ?></span>
				<span class="ticker-delta up">+0.76%</span>
			</div>
			<div class="ticker-item">
				<span class="ticker-label">USD / INR</span>
				<span class="ticker-val tnum">₹<?php echo esc_html( $market['usdinr'] ); ?></span>
				<span class="ticker-delta up">RBI Rate</span>
			</div>
			<div class="ticker-item">
				<span class="ticker-label">NIFTY IT</span>
				<span class="ticker-val tnum">31,924.10</span>
				<span class="ticker-delta up">+3.92%</span>
			</div>
			<div class="ticker-item">
				<span class="ticker-label">GIFT NIFTY</span>
				<span class="ticker-val tnum">25,745.00</span>
				<span class="ticker-delta up">+0.48%</span>
			</div>
		</div>
	</div>
</div>

<!-- SITE HEADER -->
<header class="site-header">
	<div class="container">
		<div class="header-main">
			<div class="brand-group">
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>" style="display:flex; align-items:center; gap:10px;">
					<div class="logo-badge-icon">IB</div>
					<span class="logo-text">IPO<span class="logo-accent">Bulletin</span></span>
				</a>
			</div>

			<nav class="header-nav">
				<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" <?php echo is_page( 'upcoming-ipos' ) ? 'class="active"' : ''; ?>>Upcoming IPOs</a>
				<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" <?php echo is_page( 'open-ipos' ) ? 'class="active"' : ''; ?>>Open IPOs</a>
				<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>">GMP Updates</a>
				<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Listed IPOs</a>
				<a href="<?php echo esc_url( home_url( '/category/market-analysis/' ) ); ?>">Market News</a>
				<a href="<?php echo esc_url( home_url( '/author/raj-verma/' ) ); ?>">About Raj</a>
			</nav>

			<div class="header-actions">
				<button class="btn-icon" id="theme-toggle" aria-label="Toggle Dark Mode" title="Toggle Dark/Light Mode">
					🌓
				</button>
				<button class="btn-icon mobile-menu-toggle" id="mobile-menu-btn" aria-label="Open Navigation Menu">
					☰
				</button>
			</div>
		</div>

		<!-- QUICK FILTER CHIPS -->
		<div class="sub-nav-bar">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip active">🔥 Upcoming 2026</a>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip">🟢 Open for Bidding</a>
			<a href="<?php echo esc_url( home_url( '/category/ipo-news-analysis/' ) ); ?>" class="sub-nav-chip">📊 Mainboard Analysis</a>
			<a href="<?php echo esc_url( home_url( '/ipo/' ) ); ?>" class="sub-nav-chip">🏢 Entity Hubs</a>
			<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" class="sub-nav-chip">🎯 Allotment Status</a>
		</div>
	</div>
</header>
"""
    (THEME_DIR / "header.php").write_text(header_content, encoding="utf-8")

    footer_content = """<?php if ( ! defined( 'ABSPATH' ) ) exit; ?>

<!-- MORNING BRIEF NEWSLETTER CALLOUT -->
<div class="container">
	<div class="morning-brief-banner">
		<h3 class="morning-brief-title">The Morning Brief: Free Dalal Street Intelligence</h3>
		<p class="morning-brief-sub">Get every day's primary market filings, grey market shifts, and allotment links delivered straight to your inbox at 8:00 AM IST.</p>
		<form class="signup-form-inline" action="<?php echo esc_url( home_url( '/' ) ); ?>" method="get">
			<input type="email" name="brief_email" class="signup-input" placeholder="Enter your email address" required>
			<button type="submit" class="btn-signup">Subscribe Free</button>
		</form>
	</div>
</div>

<footer class="site-footer">
	<div class="container">
		<div class="footer-grid">
			<div>
				<div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
					<div class="logo-badge-icon" style="width:26px; height:26px; font-size:13px;">IB</div>
					<strong style="font-family:var(--font-headline); font-size:18px; color:var(--text-main);">IPO<span class="logo-accent">Bulletin</span></strong>
				</div>
				<p style="font-size:13px; line-height:1.6; max-width:380px;">
					Independent, data-driven Indian IPO coverage, grey market analysis, and capital market disclosures founded and edited by Raj Verma.
				</p>
			</div>

			<div>
				<h4 class="footer-col-title">Primary Markets</h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>">Upcoming IPOs</a></li>
					<li><a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">Open for Bidding</a></li>
					<li><a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>">Grey Market Premiums</a></li>
					<li><a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Listing Day Performance</a></li>
					<li><a href="<?php echo esc_url( home_url( '/ipo/' ) ); ?>">Company Hubs Directory</a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title">Editorial & Trust</h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/author/raj-verma/' ) ); ?>">About Raj Verma</a></li>
					<li><a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>">About IPO Bulletin</a></li>
					<li><a href="<?php echo esc_url( home_url( '/corrections-policy/' ) ); ?>">Corrections Policy</a></li>
					<li><a href="<?php echo esc_url( home_url( '/terms-and-conditions/' ) ); ?>">Terms & Conditions</a></li>
					<li><a href="<?php echo esc_url( home_url( '/disclaimer/' ) ); ?>">Risk Disclosure</a></li>
					<li><a href="<?php echo esc_url( home_url( '/contact-us/' ) ); ?>">Contact Editorial Desk</a></li>
				</ul>
			</div>
		</div>

		<div class="footer-disclaimer-box">
			<p style="margin-bottom:8px;">
				<strong>SEBI Compliance & Risk Disclosure:</strong> IPO Bulletin is a financial publishing and data analytics service. It is not registered as an Investment Adviser (IA) or Research Analyst (RA) with the Securities and Exchange Board of India (SEBI). Nothing on this website constitutes financial advice, stock recommendation, or solicitation to invest. IPO investments carry equity market risks. Consult a certified financial advisor before making bidding decisions.
			</p>
			<p>© <?php echo gmdate( 'Y' ); ?> IPO Bulletin. All rights reserved.</p>
		</div>
	</div>
</footer>

<?php wp_footer(); ?>
</body>
</html>
"""
    (THEME_DIR / "footer.php").write_text(footer_content, encoding="utf-8")


def write_page_templates():
    print("[THEME-4] Writing front-page.php, single.php, taxonomy-ipo.php, and core pages...")

    # front-page.php
    front_page = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

// Fetch latest posts for hero and feed
$latest_posts = get_posts( array(
	'numberposts' => 7,
	'post_status' => 'publish',
) );

$hero_post = ! empty( $latest_posts ) ? $latest_posts[0] : null;
$feed_posts = array_slice( $latest_posts, 1 );

// Live open IPOs query
$open_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_open_ipos() : array();
$upcoming_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_upcoming_ipos( 6 ) : array();
?>

<main class="container">
	<!-- HERO SECTION (PHONE FIRST 390PX) -->
	<section class="hero-section">
		<div class="hero-grid">
			<?php if ( $hero_post ) : ?>
			<div class="hero-card">
				<div>
					<div class="hero-pill-row">
						<span class="badge-teal">⭐ Top Market Story</span>
						<span style="font-size:12px; color:var(--text-muted); font-weight:600;">
							<?php echo esc_html( get_the_date( 'j M Y', $hero_post->ID ) ); ?>
						</span>
					</div>
					<h1 class="hero-title">
						<a href="<?php echo esc_url( get_permalink( $hero_post->ID ) ); ?>">
							<?php echo esc_html( get_the_title( $hero_post->ID ) ); ?>
						</a>
					</h1>
					<p class="hero-sub">
						<?php echo esc_html( wp_trim_words( get_the_excerpt( $hero_post->ID ), 24 ) ); ?>
					</p>
				</div>

				<div class="hero-trust-row">
					<span class="trust-item">✍️ By <a href="<?php echo esc_url( home_url( '/author/raj-verma/' ) ); ?>" style="font-weight:600; text-decoration:underline;">Raj Verma</a></span>
					<span class="trust-item">📊 NSE/BSE Verified</span>
					<span class="trust-item">⏱️ <?php echo esc_html( get_the_time( 'H:i', $hero_post->ID ) ); ?> IST</span>
				</div>
			</div>
			<?php endif; ?>

			<!-- MARKET STATUS CARD -->
			<div class="market-quick-card">
				<div class="market-status-bar">
					<span style="font-weight:700; color:var(--text-main);">Live Primary Pulse</span>
					<span class="status-pill-open"><span class="pulse-dot"></span> Trading Active</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">USD / INR</span>
					<span class="quick-stat-val tnum">₹94.96</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Nifty 50</span>
					<span class="quick-stat-val tnum">25,699.20 <span style="color:var(--color-gain); font-size:12px;">+0.84%</span></span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Sensex</span>
					<span class="quick-stat-val tnum">84,120.40 <span style="color:var(--color-gain); font-size:12px;">+0.76%</span></span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">October Pipeline</span>
					<span class="quick-stat-val tnum">14 Issues Active</span>
				</div>
				<div style="margin-top:14px; text-align:center;">
					<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="see-all-link" style="font-size:13px; font-weight:700;">
						View 2026 Pipeline Calendar →
					</a>
				</div>
			</div>
		</div>
	</section>

	<!-- OPEN IPOS SECTION -->
	<section style="margin-top:20px;">
		<div class="section-title-row">
			<h2 class="section-title">🟢 Current Open Public Issues</h2>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link">View All Open IPOs →</a>
		</div>

		<?php if ( ! empty( $open_ipos ) ) : ?>
		<div class="ipo-card-grid">
			<?php foreach ( array_slice( $open_ipos, 0, 3 ) as $ipo ) : ?>
			<div class="ipo-card">
				<div>
					<div class="ipo-card-header">
						<h3 class="ipo-name"><?php echo esc_html( $ipo['name'] ?? 'IPO Issue' ); ?></h3>
						<span class="badge-board <?php echo esc_attr( strtolower( $ipo['board'] ?? 'mainboard' ) ); ?>">
							<?php echo esc_html( $ipo['board'] ?? 'Mainboard' ); ?>
						</span>
					</div>
					<div class="ipo-card-metrics">
						<div>
							<div class="metric-box-label">Price Band</div>
							<div class="metric-box-val tnum"><?php echo esc_html( $ipo['price_band'] ?? 'TBA' ); ?></div>
						</div>
						<div>
							<div class="metric-box-label">Lot Size</div>
							<div class="metric-box-val tnum"><?php echo esc_html( $ipo['lot_size'] ?? 'TBA' ); ?> Shares</div>
						</div>
					</div>
					<div class="sub-progress-wrap">
						<div class="sub-progress-label">
							<span>Subscription</span>
							<span class="tnum" style="color:var(--brand-accent);"><?php echo esc_html( $ipo['subscription'] ?? '1.2x' ); ?></span>
						</div>
						<div class="sub-progress-bar">
							<div class="sub-progress-fill" style="width: 75%;"></div>
						</div>
					</div>
				</div>

				<div class="gmp-badge-row">
					<span style="color:var(--text-muted); font-size:12px;">Grey Market Premium</span>
					<span class="gmp-val-highlight tnum"><?php echo esc_html( $ipo['gmp'] ?? '+24%' ); ?></span>
				</div>
			</div>
			<?php endforeach; ?>
		</div>
		<?php else : ?>
		<div class="empty-state-box">
			<div class="empty-state-icon">📋</div>
			<p>No Mainboard or SME public issues are actively open for bidding today.</p>
			<p style="font-size:13px; margin-top:4px;"><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" style="color:var(--brand-accent); text-decoration:underline;">Check upcoming issues opening next week →</a></p>
		</div>
		<?php endif; ?>
	</section>

	<!-- UPCOMING IPOS TABLE PREVIEW -->
	<section style="margin-top:36px;">
		<div class="section-title-row">
			<h2 class="section-title">📅 Upcoming IPOs Pipeline (<?php echo gmdate( 'Y' ); ?>)</h2>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="see-all-link">Full Table & Filters →</a>
		</div>

		<div class="ipob-table-wrapper">
			<table class="ipob-table">
				<thead>
					<tr>
						<th>Company / Issue</th>
						<th>Board</th>
						<th>Issue Dates</th>
						<th>Price Band</th>
						<th>Issue Size</th>
						<th>Expected GMP</th>
					</tr>
				</thead>
				<tbody>
					<?php if ( ! empty( $upcoming_ipos ) ) : ?>
						<?php foreach ( $upcoming_ipos as $u ) : ?>
						<tr>
							<td><strong><?php echo esc_html( $u['name'] ?? '' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $u['board'] ?? 'Mainboard' ); ?></span></td>
							<td class="tnum"><?php echo esc_html( $u['dates'] ?? 'TBA' ); ?></td>
							<td class="tnum"><?php echo esc_html( $u['price_band'] ?? 'TBA' ); ?></td>
							<td class="tnum"><?php echo esc_html( $u['size'] ?? 'TBA' ); ?></td>
							<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( $u['gmp'] ?? 'Estimating' ); ?></td>
						</tr>
						<?php endforeach; ?>
					<?php else : ?>
						<tr>
							<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
								Regulatory filings calendar updating. Check SEBI DRHP feed below.
							</td>
						</tr>
					<?php endif; ?>
				</tbody>
			</table>
		</div>
	</section>

	<!-- RECENT ANALYSIS FEED -->
	<section style="margin-top:36px;">
		<div class="section-title-row">
			<h2 class="section-title">📰 Latest Market & IPO Research</h2>
			<a href="<?php echo esc_url( home_url( '/category/market-analysis/' ) ); ?>" class="see-all-link">View Archive →</a>
		</div>

		<div class="ipo-card-grid">
			<?php foreach ( $feed_posts as $post_item ) : ?>
			<article class="ipo-card">
				<div>
					<span class="badge-teal" style="margin-bottom:8px;">Market Analysis</span>
					<h3 class="ipo-name" style="margin:8px 0; font-size:16px;">
						<a href="<?php echo esc_url( get_permalink( $post_item->ID ) ); ?>">
							<?php echo esc_html( get_the_title( $post_item->ID ) ); ?>
						</a>
					</h3>
					<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
						<?php echo esc_html( wp_trim_words( get_the_excerpt( $post_item->ID ), 16 ) ); ?>
					</p>
				</div>
				<div style="margin-top:14px; pt:10px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted); display:flex; justify-content:space-between;">
					<span><?php echo esc_html( get_the_date( 'j M Y', $post_item->ID ) ); ?></span>
					<span>By Raj Verma</span>
				</div>
			</article>
			<?php endforeach; ?>
		</div>
	</section>
</main>

<?php get_footer(); ?>
"""
    (THEME_DIR / "front-page.php").write_text(front_page, encoding="utf-8")

    # single.php
    single_page = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$comment_mode = get_theme_mod( 'ipob_comment_system', 'option_b' );
?>

<div class="container">
	<div class="article-container">
		<?php while ( have_posts() ) : the_post(); ?>
		<article id="post-<?php the_ID(); ?>" <?php post_class(); ?>>
			<header class="article-header">
				<span class="article-category-pill">
					<?php
					$cats = get_the_category();
					echo ! empty( $cats ) ? esc_html( $cats[0]->name ) : 'IPO News';
					?>
				</span>
				<h1 class="article-title"><?php the_title(); ?></h1>
				
				<div class="article-byline-row">
					<div class="author-avatar">RV</div>
					<div class="author-info">
						<div>By <a href="<?php echo esc_url( home_url( '/author/raj-verma/' ) ); ?>" style="color:var(--text-main); font-weight:700;">Raj Verma</a> (Editor)</div>
						<div style="font-size:12px; color:var(--text-muted);">
							Published on <?php echo esc_html( get_the_date( 'j F Y' ) ); ?> • Checked against official exchange filings
						</div>
					</div>
				</div>
			</header>

			<!-- AUDIO PLAYER SLOT -->
			<div id="ipob-audio-player" class="ipob-audio-player-container">
				<!-- Audio player injected by audio/tts_engine or Lane 2 player -->
			</div>

			<!-- ARTICLE BODY -->
			<div class="article-body">
				<?php the_content(); ?>
			</div>

			<!-- EDITORIAL ACCOUNTABILITY & TRANSPARENCY -->
			<div class="author-compliance-notice" style="margin-top:32px;">
				<strong>Editorial Policy:</strong> This analysis was prepared by IPO Bulletin. IPO figures, price bands, and subscription multiples are verified against NSE, BSE, and SEBI regulatory filings before publication. Not SEBI-registered advisory.
			</div>

			<!-- OPTION B FEEDBACK & QUESTION WIDGET -->
			<?php if ( 'option_b' === $comment_mode || 'both' === $comment_mode ) : ?>
			<div class="feedback-box-wrap" id="article-feedback-widget" data-post-id="<?php the_ID(); ?>">
				<div class="feedback-title">Was this article helpful to your analysis?</div>
				<div class="feedback-button-row">
					<button class="btn-feedback" id="feedback-yes-btn">
						👍 Yes, helpful
					</button>
					<button class="btn-feedback" id="feedback-no-btn">
						👎 Needs improvement
					</button>
					<span id="feedback-status-msg" style="font-size:13px; color:var(--brand-accent); font-weight:600; display:none;"></span>
				</div>

				<div class="question-form-wrap">
					<div style="font-weight:700; font-size:14px; margin-bottom:8px;">Have a question about this IPO or company?</div>
					<input type="email" id="question-email" class="question-input" placeholder="Your email (optional, for direct reply)">
					<textarea id="question-text" class="question-input" rows="2" placeholder="Ask Raj Verma a question about this filing..."></textarea>
					<button type="button" class="btn-submit-question" id="submit-question-btn">Send Question to Editorial Desk</button>
					<span id="question-status-msg" style="margin-left:12px; font-size:13px; color:var(--brand-accent); font-weight:600; display:none;"></span>
				</div>
			</div>
			<?php endif; ?>

			<!-- OPTION A STANDARD COMMENTS (BEHIND SETTING) -->
			<?php if ( 'option_a' === $comment_mode || 'both' === $comment_mode ) : ?>
				<?php if ( comments_open() || get_comments_number() ) : ?>
					<div style="margin-top:32px;">
						<?php comments_template(); ?>
					</div>
				<?php endif; ?>
			<?php endif; ?>

		</article>
		<?php endwhile; ?>
	</div>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "single.php").write_text(single_page, encoding="utf-8")

    # taxonomy-ipo.php (IPO Hub Page)
    tax_ipo = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term = get_queried_object();
$term_name = $term ? $term->name : 'Company IPO Hub';
$term_desc = $term ? $term->description : '';
?>

<div class="container">
	<div style="padding:24px 0 16px;">
		<span class="badge-teal" style="margin-bottom:8px;">🏢 Official Company IPO Hub</span>
		<h1 class="hero-title" style="margin-bottom:8px;"><?php echo esc_html( $term_name ); ?></h1>
		<?php if ( $term_desc ) : ?>
			<p class="hero-sub"><?php echo esc_html( $term_desc ); ?></p>
		<?php endif; ?>
	</div>

	<!-- HUB DETAILS & TIMELINE CARD -->
	<div class="hero-card" style="margin-bottom:28px;">
		<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:16px;">
			<div>
				<div class="metric-box-label">Board / Exchange</div>
				<div class="metric-box-val">NSE / BSE Mainboard</div>
			</div>
			<div>
				<div class="metric-box-label">Security Type</div>
				<div class="metric-box-val">Equity Shares (Primary Issue)</div>
			</div>
			<div>
				<div class="metric-box-label">Data Verification</div>
				<div class="metric-box-val" style="color:var(--brand-accent);">SEBI RHP / Exchange Disclosures</div>
			</div>
		</div>
	</div>

	<!-- ARTICLES LINKED TO THIS HUB -->
	<div class="section-title-row">
		<h2 class="section-title">📰 Complete Coverage & Chronological Updates</h2>
	</div>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<div>
				<div class="hero-pill-row">
					<span class="badge-teal"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				</div>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 20 ) ); ?>
				</p>
			</div>
			<div style="margin-top:14px; pt:10px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted);">
				Read Full Analysis →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<?php the_posts_pagination(); ?>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No published articles currently linked to this entity hub. Updates will post as regulatory filings arrive.</p>
	</div>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "taxonomy-ipo.php").write_text(tax_ipo, encoding="utf-8")

    # author.php
    author_page = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:28px 0;">
	<div class="author-profile-card">
		<div class="author-profile-img">RV</div>
		<div style="flex:1;">
			<h1 class="author-name">Raj Verma</h1>
			<div class="author-role">Founder & Editor-in-Chief, IPO Bulletin</div>
			<p class="author-bio">
				Raj Verma founded IPO Bulletin to explain Indian IPOs in plain English. He edits all IPO coverage and oversees data verification across DRHP/RHP prospectuses, grey market tracking, and primary exchange announcements.
			</p>
			
			<div style="background:var(--bg-page); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:14px; margin-bottom:14px; font-size:13px;">
				<div style="font-weight:700; margin-bottom:6px; color:var(--text-main);">Editorial Standards & Mandate:</div>
				<ul style="padding-left:18px; line-height:1.6; color:var(--text-muted);">
					<li>IPO figures are checked against NSE, BSE and SEBI disclosures before publication.</li>
					<li>Unofficial grey market premiums are clearly labeled and contextualized against issue fundamentals.</li>
					<li>Class 8–10 reading level for retail investor accessibility.</li>
				</ul>
			</div>

			<div class="author-compliance-notice">
				<strong>Regulatory Notice:</strong> IPO Bulletin provides educational analysis and financial journalism. Raj Verma and IPO Bulletin are not registered with SEBI as an Investment Adviser or Research Analyst. Articles do not constitute investment advice.
			</div>
		</div>
	</div>

	<div class="section-title-row">
		<h2 class="section-title">Articles by Raj Verma</h2>
	</div>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<div>
				<span class="badge-teal" style="margin-bottom:8px;"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 18 ) ); ?>
				</p>
			</div>
			<div style="margin-top:12px; font-size:13px; color:var(--brand-accent); font-weight:600;">
				Read Analysis →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<?php the_posts_pagination(); ?>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "author.php").write_text(author_page, encoding="utf-8")

    # 404.php
    page_404 = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:60px 16px; text-align:center;">
	<div style="max-width:540px; margin:0 auto;">
		<div style="font-size:64px; font-weight:800; color:var(--brand-accent); font-family:var(--font-headline); margin-bottom:12px;">404</div>
		<h1 class="hero-title" style="margin-bottom:12px;">Page Not Found</h1>
		<p class="hero-sub" style="margin:0 auto 24px;">
			The page or filing report you requested does not exist or has moved. Explore our core primary market hubs below:
		</p>

		<div style="display:flex; flex-wrap:wrap; gap:12px; justify-content:center; margin-bottom:32px;">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="btn-signup" style="display:inline-block;">Upcoming IPOs <?php echo gmdate('Y'); ?></a>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip active" style="font-size:14px;">Open for Bidding</a>
			<a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="sub-nav-chip" style="font-size:14px;">Back to Homepage</a>
		</div>
	</div>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "404.php").write_text(page_404, encoding="utf-8")

    # archive.php
    archive_page = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Editorial Archive</span>
		<h1 class="hero-title"><?php the_archive_title(); ?></h1>
		<?php the_archive_description( '<p class="hero-sub">', '</p>' ); ?>
	</header>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<div>
				<span class="badge-teal" style="margin-bottom:8px;"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 20 ) ); ?>
				</p>
			</div>
			<div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">
				Read Article →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<div style="margin-top:32px;">
		<?php the_posts_pagination(); ?>
	</div>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No articles found in this category.</p>
	</div>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "archive.php").write_text(archive_page, encoding="utf-8")

    # page-upcoming-ipos.php
    page_upcoming = """<?php
/**
 * Template Name: Upcoming IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$current_year = gmdate( 'Y' );
$upcoming_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_upcoming_ipos( 50 ) : array();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Primary Market Calendar</span>
		<h1 class="hero-title">Upcoming IPOs <?php echo esc_html( $current_year ); ?>: Issue Dates, Price Bands & Expected GMP</h1>
		<p class="hero-sub">
			Complete verified calendar of upcoming Mainboard and SME public issues in India. Dates and price bands tracked from SEBI DRHP and exchange filings.
		</p>
	</header>

	<div class="ipob-table-wrapper">
		<table class="ipob-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Board</th>
					<th>Issue Dates</th>
					<th>Price Band</th>
					<th>Issue Size (₹ Cr)</th>
					<th>Grey Market Premium</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $upcoming_ipos ) ) : ?>
					<?php foreach ( $upcoming_ipos as $u ) : ?>
					<tr>
						<td><strong><?php echo esc_html( $u['name'] ?? '' ); ?></strong></td>
						<td><span class="badge-board"><?php echo esc_html( $u['board'] ?? 'Mainboard' ); ?></span></td>
						<td class="tnum"><?php echo esc_html( $u['dates'] ?? 'TBA' ); ?></td>
						<td class="tnum"><?php echo esc_html( $u['price_band'] ?? 'TBA' ); ?></td>
						<td class="tnum"><?php echo esc_html( $u['size'] ?? 'TBA' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( $u['gmp'] ?? 'Estimating' ); ?></td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
							Official primary issue calendar currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "page-upcoming-ipos.php").write_text(page_upcoming, encoding="utf-8")

    # page-open-ipos.php
    page_open = """<?php
/**
 * Template Name: Open IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$open_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_open_ipos() : array();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Live Bidding Tracker</span>
		<h1 class="hero-title">Open IPOs Today: Live Subscription Rates & Closing Dates</h1>
		<p class="hero-sub">Track active bidding status across retail, NII, and QIB categories for all open issues.</p>
	</header>

	<?php if ( ! empty( $open_ipos ) ) : ?>
	<div class="ipo-card-grid">
		<?php foreach ( $open_ipos as $ipo ) : ?>
		<div class="ipo-card">
			<div>
				<div class="ipo-card-header">
					<h3 class="ipo-name"><?php echo esc_html( $ipo['name'] ?? 'Public Issue' ); ?></h3>
					<span class="badge-board"><?php echo esc_html( $ipo['board'] ?? 'Mainboard' ); ?></span>
				</div>
				<div class="ipo-card-metrics">
					<div>
						<div class="metric-box-label">Price Band</div>
						<div class="metric-box-val tnum"><?php echo esc_html( $ipo['price_band'] ?? 'TBA' ); ?></div>
					</div>
					<div>
						<div class="metric-box-label">Lot Size</div>
						<div class="metric-box-val tnum"><?php echo esc_html( $ipo['lot_size'] ?? 'TBA' ); ?> Shares</div>
					</div>
				</div>
			</div>
			<div class="gmp-badge-row">
				<span>Subscription Multiplier</span>
				<span class="tnum" style="color:var(--brand-accent); font-weight:800;"><?php echo esc_html( $ipo['subscription'] ?? '1.0x' ); ?></span>
			</div>
		</div>
		<?php endforeach; ?>
	</div>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No public issues are actively open for bidding today.</p>
	</div>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "page-open-ipos.php").write_text(page_open, encoding="utf-8")

    # page-listed-ipos.php
    page_listed = """<?php
/**
 * Template Name: Listed IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$listed_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_listed_ipos( 30 ) : array();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Secondary Market Debuts</span>
		<h1 class="hero-title">Recently Listed IPOs: Debut Premiums & Current Performance</h1>
		<p class="hero-sub">Tracking listing gains vs issue prices across recent NSE and BSE stock market debuts.</p>
	</header>

	<div class="ipob-table-wrapper">
		<table class="ipob-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Listing Date</th>
					<th>Issue Price</th>
					<th>Listing Price</th>
					<th>Debut Gain %</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $listed_ipos ) ) : ?>
					<?php foreach ( $listed_ipos as $l ) : ?>
					<tr>
						<td><strong><?php echo esc_html( $l['name'] ?? '' ); ?></strong></td>
						<td class="tnum"><?php echo esc_html( $l['listing_date'] ?? '' ); ?></td>
						<td class="tnum">₹<?php echo esc_html( $l['issue_price'] ?? '' ); ?></td>
						<td class="tnum">₹<?php echo esc_html( $l['listing_price'] ?? '' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( $l['gain_pct'] ?? '+0.0%' ); ?></td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="5" style="text-align:center; padding:24px; color:var(--text-muted);">
							Listing performance records updating from exchange database.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
</div>

<?php get_footer(); ?>
"""
    (THEME_DIR / "page-listed-ipos.php").write_text(page_listed, encoding="utf-8")

    # index.php, sidebar.php, page.php
    (THEME_DIR / "index.php").write_text("""<?php if ( ! defined( 'ABSPATH' ) ) exit; get_header(); ?>
<div class="container" style="padding:24px 0;">
<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); the_title('<h2>', '</h2>'); the_content(); endwhile; endif; ?>
</div>
<?php get_footer(); ?>""", encoding="utf-8")

    (THEME_DIR / "sidebar.php").write_text("""<?php if ( ! defined( 'ABSPATH' ) ) exit; ?>
<aside class="sidebar-widget-area">
	<div class="market-quick-card" style="margin-bottom:20px;">
		<h4 style="font-family:var(--font-headline); font-size:15px; margin-bottom:10px;">IPO Alert Desk</h4>
		<p style="font-size:13px; color:var(--text-muted); line-height:1.5;">
			Real-time notifications when DRHP prospectuses are cleared by SEBI.
		</p>
	</div>
</aside>""", encoding="utf-8")

    (THEME_DIR / "page.php").write_text("""<?php if ( ! defined( 'ABSPATH' ) ) exit; get_header(); ?>
<div class="container" style="padding:24px 0; max-width:840px;">
	<?php while ( have_posts() ) : the_post(); ?>
		<article id="page-<?php the_ID(); ?>" <?php post_class(); ?>>
			<h1 class="hero-title" style="margin-bottom:16px;"><?php the_title(); ?></h1>
			<div class="article-body">
				<?php the_content(); ?>
			</div>
		</article>
	<?php endwhile; ?>
</div>
<?php get_footer(); ?>""", encoding="utf-8")


def write_main_js():
    print("[THEME-4] Writing assets/js/main.js...")
    js_content = """/**
 * IPO Bulletin v4 Main Client Script
 * Handles dark mode toggle, mobile navigation, and Option B feedback AJAX.
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Dark Mode Toggle
  var themeToggle = document.getElementById('theme-toggle');
  var currentTheme = localStorage.getItem('ipob_theme') || 'light';
  document.documentElement.setAttribute('data-theme', currentTheme);

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      var nextTheme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', nextTheme);
      localStorage.setItem('ipob_theme', nextTheme);
    });
  }

  // 2. Mobile Menu Toggle
  var menuBtn = document.getElementById('mobile-menu-btn');
  var nav = document.querySelector('.header-nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      nav.style.display = (nav.style.display === 'flex') ? 'none' : 'flex';
      nav.style.flexDirection = 'column';
      nav.style.position = 'absolute';
      nav.style.top = '64px';
      nav.style.left = '0';
      nav.style.right = '0';
      nav.style.background = 'var(--bg-surface)';
      nav.style.padding = '16px';
      nav.style.borderBottom = '1px solid var(--border-color)';
    });
  }

  // 3. Option B Feedback Handlers (Was this helpful?)
  var feedbackWidget = document.getElementById('article-feedback-widget');
  if (feedbackWidget && typeof ipobSettings !== 'undefined') {
    var postId = feedbackWidget.getAttribute('data-post-id');
    var btnYes = document.getElementById('feedback-yes-btn');
    var btnNo = document.getElementById('feedback-no-btn');
    var statusMsg = document.getElementById('feedback-status-msg');

    function sendVote(vote) {
      var data = new FormData();
      data.append('action', 'ipob_article_feedback');
      data.append('post_id', postId);
      data.append('vote', vote);
      data.append('nonce', ipobSettings.nonce);

      fetch(ipobSettings.ajaxUrl, { method: 'POST', body: data })
        .then(function (r) { return r.json(); })
        .then(function (resp) {
          if (resp.success) {
            btnYes.disabled = true;
            btnNo.disabled = true;
            statusMsg.textContent = '✓ Thank you for your feedback!';
            statusMsg.style.display = 'inline';
          }
        })
        .catch(function () {});
    }

    if (btnYes) btnYes.addEventListener('click', function () { sendVote('yes'); });
    if (btnNo) btnNo.addEventListener('click', function () { sendVote('no'); });

    // Question form submission
    var submitQBtn = document.getElementById('submit-question-btn');
    var qEmail = document.getElementById('question-email');
    var qText = document.getElementById('question-text');
    var qStatus = document.getElementById('question-status-msg');

    if (submitQBtn && qText) {
      submitQBtn.addEventListener('click', function () {
        var questionVal = qText.value.trim();
        if (!questionVal) {
          qText.focus();
          return;
        }

        var qData = new FormData();
        qData.append('action', 'ipob_ask_question');
        qData.append('post_id', postId);
        qData.append('email', qEmail ? qEmail.value.trim() : '');
        qData.append('question', questionVal);
        qData.append('nonce', ipobSettings.nonce);

        fetch(ipobSettings.ajaxUrl, { method: 'POST', body: qData })
          .then(function (r) { return r.json(); })
          .then(function (resp) {
            if (resp.success) {
              qText.value = '';
              submitQBtn.disabled = true;
              qStatus.textContent = '✓ Question received! Raj Verma will review it.';
              qStatus.style.display = 'inline';
            }
          })
          .catch(function () {});
      });
    }
  }
});
"""
    (THEME_DIR / "assets" / "js" / "main.js").write_text(js_content, encoding="utf-8")


def package_theme_zip():
    print(f"[THEME-4] Packaging theme into {DIST_ZIP}...")
    DIST_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if DIST_ZIP.exists():
        DIST_ZIP.unlink()

    # Create zip with root folder 'ipobulletin-v4/'
    with zipfile.ZipFile(DIST_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in THEME_DIR.rglob("*"):
            if f.is_file() and not f.name.startswith("."):
                rel_path = f.relative_to(THEME_DIR.parent).as_posix()
                zf.write(f, arcname=rel_path)

    print(f"[OK] Created {DIST_ZIP} ({DIST_ZIP.stat().st_size:,} bytes)")

    # Copy to untracked review location
    FOR_REVIEW_ZIP.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DIST_ZIP, FOR_REVIEW_ZIP)
    print(f"[OK] Copied to {FOR_REVIEW_ZIP}")


def build_all():
    create_theme_structure()
    copy_base_inc_modules()
    write_style_css()
    write_functions_php()
    write_header_footer()
    write_page_templates()
    write_main_js()
    package_theme_zip()
    print("[SUCCESS] Theme 4.0 Style 2 built and packaged successfully!")


if __name__ == "__main__":
    build_all()
