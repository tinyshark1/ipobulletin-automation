import re
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
SEO_PHP = ROOT / "wp-plugin" / "ipob-hubs" / "includes" / "seo.php"
REDIRECTS_PHP = ROOT / "wp-plugin" / "ipob-hubs" / "includes" / "redirects.php"


def test_legacy_301_map_no_broken_targets():
    """Verify that IPOB_HUBS_LEGACY_301_MAP has no 404 targets like research-desk/."""
    content = REDIRECTS_PHP.read_text(encoding="utf-8")
    assert "research-desk/ather-energy" not in content, "Found broken target research-desk/ather-energy!"
    assert "research-desk/tata-capital" not in content, "Found broken target research-desk/tata-capital!"

    # Find the array block
    m = re.search(r"const\s+IPOB_HUBS_LEGACY_301_MAP\s*=\s*array\s*\((.*?)\);", content, re.DOTALL)
    assert m is not None, "Could not find IPOB_HUBS_LEGACY_301_MAP in redirects.php"

    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        em = re.search(r"'([^']+)'\s*=>\s*'([^']+)'", line)
        if em:
            source, target = em.group(1), em.group(2)
            assert not target.startswith("research-desk"), f"Target {target} for {source} uses broken research-desk base!"
            # Ather Energy and Tata Capital are listed companies and must point strictly to listed-ipos (Claude ORDERS_2026-10-21_2330 B1)
            if "ather-energy" in source:
                assert target == "listed-ipos", f"Ather Energy source {source} must redirect to listed-ipos, got {target}"
            if "tata-capital" in source:
                assert target == "listed-ipos", f"Tata Capital source {source} must redirect to listed-ipos, got {target}"
            if "gmp-update" in source:
                assert target == "gmp-updates", f"gmp-update source {source} must redirect to gmp-updates, got {target}"


def test_homepage_title_length_le_60():
    """Ensure homepage title in seo.php is strictly <= 60 characters (1.3.7 55-char title)."""
    content = SEO_PHP.read_text(encoding="utf-8")
    # Search document_title_parts front page return
    m = re.search(r"is_front_page\(\)\s*\)\s*\{\s*return\s*array\(\s*'title'\s*=>\s*'([^']+)'", content)
    assert m is not None, "Could not find front page title in seo.php"
    title = m.group(1)
    assert len(title) <= 60, f"Homepage title exceeds 60 characters: '{title}' ({len(title)} chars)"
    assert len(title) == 55, f"Expected 1.3.7 55-char title, got: '{title}' ({len(title)} chars)"
    assert title == "IPO GMP Today, Upcoming IPOs & Allotment | IPO Bulletin"


def test_upcoming_ipos_h1_dynamic_year():
    """Ensure Upcoming IPOs H1 uses dynamic year variable and does not hard-code 2026."""
    content = SEO_PHP.read_text(encoding="utf-8")
    assert "'#<h1>\\s*Upcoming IPOs.*?\\s*</h1>#is'               => '<h1>Upcoming IPOs 2026:" not in content, (
        "Upcoming IPOs H1 hard-codes '2026'! Must use dynamic year variable."
    )
    # Check that it uses dynamic year variable
    assert "Upcoming IPOs ' . $curr_year ." in content or "Upcoming IPOs ' . $year ." in content


def test_ads_txt_serving_registered():
    """Verify that ads.txt serving is ported to ipob-hubs with dynamic settings and no hardcoded pub IDs."""
    hubs_php = (ROOT / "wp-plugin" / "ipob-hubs" / "ipob-hubs.php").read_text(encoding="utf-8")
    assert "require_once IPOB_HUBS_DIR . 'includes/ads-txt.php';" in hubs_php, "ads-txt.php is not included in ipob-hubs.php!"

    ads_txt_php = (ROOT / "wp-plugin" / "ipob-hubs" / "includes" / "ads-txt.php").read_text(encoding="utf-8")
    assert "add_rewrite_rule( '^ads\\.txt$', 'index.php?ipob_ads_txt=1', 'top' );" in ads_txt_php
    assert "IPOB_HUBS_OPT_ADS_TXT = 'ipob_ads_txt_content';" in ads_txt_php
    assert "template_redirect" in ads_txt_php

    # Verify zero hardcoded publisher IDs (must be entered by user in settings, never hardcoded)
    m = re.findall(r"pub-\d+", ads_txt_php)
    assert len(m) == 0, f"Found hardcoded AdSense publisher IDs in ads-txt.php: {m}"
