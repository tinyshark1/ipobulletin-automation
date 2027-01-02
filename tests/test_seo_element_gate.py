"""Unit tests for the SEO Element Length & Plain-English Gate (`quality/seo_element_gate.py`)."""

import pytest
from quality.seo_element_gate import (
    build_clean_slug,
    validate_seo_slug,
    validate_title_seo,
    repair_title_seo,
    validate_meta_description,
    repair_meta_description,
    validate_image_alt,
    audit_readability,
)
from quality.prepublish_gate import review_article


def test_build_clean_slug_rules():
    # Removes stop words, currency symbols, and keeps 3-5 words
    title = "HDFC Life Q2 Results: Net Profit Up 14%, VNB Grows 12% & Margin Expansion on BSE"
    slug = build_clean_slug(title)
    assert "₹" not in slug
    assert "$" not in slug
    assert "on" not in slug.split("-")
    assert "and" not in slug.split("-")
    words = slug.split("-")
    assert 3 <= len(words) <= 6
    assert len(slug) <= 55

    # Currency test
    title_curr = "Tata Tech IPO: Price Band ₹475–₹500 per Share & ₹3,042 Cr Issue Size"
    slug_curr = build_clean_slug(title_curr)
    assert "₹" not in slug_curr
    assert len(slug_curr) <= 55
    assert "tata-tech-ipo" in slug_curr


def test_validate_seo_slug():
    ok, errs = validate_seo_slug("tata-tech-ipo-price-band")
    assert ok is True
    assert errs == []

    # Too short
    ok_short, errs_short = validate_seo_slug("short")
    assert ok_short is False
    assert any("too short" in e for e in errs_short)

    # Contains currency
    ok_sym, errs_sym = validate_seo_slug("tata-ipo-price-₹500")
    assert ok_sym is False
    assert any("currency" in e for e in errs_sym)


def test_validate_title_seo_and_jargon_repair():
    jargon_title = "Swiggy IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals"
    ok, issues = validate_title_seo(jargon_title)
    assert ok is False
    assert any("jargon" in i for i in issues)

    repaired = repair_title_seo(jargon_title)
    assert "Price Band, Valuation & GMP" in repaired
    assert "Valuation Analysis, Sector Peer Benchmarks" not in repaired
    assert len(repaired) <= 65

    # Test clean title
    clean_title = "Swiggy IPO: Price Band ₹371–₹390, Dates & GMP"
    ok_clean, issues_clean = validate_title_seo(clean_title)
    assert ok_clean is True
    assert issues_clean == []


def test_meta_description_repair_and_validation():
    # Long meta description: trimmed at word boundary <= 160 chars
    long_desc = "Track live IPO GMP today, upcoming Mainboard and SME IPO calendar 2026, QIB/NII/Retail subscription status, Link Intime and KFintech allotment check, and NSE/BSE listing gains on IPO Bulletin with detailed financial ratios and analytics."
    assert len(long_desc) > 165
    repaired = repair_meta_description(long_desc)
    assert 140 <= len(repaired) <= 160
    assert repaired.endswith((".", "!", "?"))

    # Short meta description: must NOT pad (stays as written)
    short_desc = "Swiggy IPO opens today on BSE and NSE."
    repaired_short = repair_meta_description(short_desc)
    assert repaired_short == short_desc

    # Empty meta description: stays as written
    assert repair_meta_description("") == ""

    # Validation check on trimmed description
    ok, _ = validate_meta_description(repaired)
    assert ok is True

    # Short description: reported for the audit but NOT blocking (we never pad it,
    # so a short honest description must not stop a post from publishing).
    ok_short, issues_short = validate_meta_description(short_desc)
    assert ok_short is True
    assert any("short" in i and "never padded" in i for i in issues_short)


def test_image_alt_text():
    alt = "Tata Motors Commercial Vehicle Production Plant in Pune Maharashtra Assembly Line"
    ok, errs = validate_image_alt(alt, entity="Tata Motors")
    assert ok is True
    assert errs == []

    # Exceeds 125 chars
    long_alt = "A" * 130
    ok_long, errs_long = validate_image_alt(long_alt)
    assert ok_long is False
    assert any("exceeds 125" in e for e in errs_long)


def test_audit_readability():
    text = "The company reported strong quarterly revenue. Operating profits improved by 14 percent. Institutional buyers subscribed heavily."
    stats = audit_readability(text)
    assert "flesch_score" in stats
    assert "avg_sentence_words" in stats
    assert stats["avg_sentence_words"] <= 20.0


def test_prepublish_gate_seo_integration():
    article_html = """
    <p style="text-align: left;"><strong>MUMBAI / NEW DELHI, OCTOBER 16, 2026</strong> — Swiggy Limited has filed its Red Herring Prospectus (RHP) with SEBI for its upcoming Initial Public Offering (IPO).</p>
    <table><tr><th>Milestone</th><th>Date</th></tr><tr><td>Bidding Opens</td><td>November 06, 2026</td></tr></table>
    <table><tr><th>Metric</th><th>Value</th></tr><tr><td>Price Band</td><td>₹371 – ₹390</td></tr><tr><td>Lot Size</td><td>38 Shares</td></tr></table>
    <p>According to SEBI filings and data sourced from NSE India, retail applicants require a minimum lot size of 38 shares.</p>
    <p>Grey Market Premium (GMP) data is aggregated across Chittorgarh and IPOWatch trackers.</p>
    <div class="ipo-regulatory-disclaimer"><p>SEBI Compliance & Statutory Disclaimer: Informational only.</p></div>
    """
    jargon_title = "Swiggy IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals"
    gate = review_article(
        title=jargon_title,
        content_html=article_html,
        category="IPO News & Analysis",
        item={"published": "2026-10-16T08:00:00+05:30", "source": "BSE"},
        dossier={"entity": "Swiggy Limited"}
    )
    # The title should be auto-repaired to plain-English
    assert "Price Band, Valuation & GMP" in gate.title
    assert any("simplified title SEO/jargon" in f for f in gate.fixes)


def test_ipob_hubs_core_page_seo_lengths():
    """Verify all core hub page SEO titles, descriptions, and H1s conform to display limits."""
    from pathlib import Path
    import re

    seo_php = Path(__file__).resolve().parent.parent / "wp-plugin" / "ipob-hubs" / "includes" / "seo.php"
    content = seo_php.read_text(encoding="utf-8")

    # 1. Isolate ipob_hubs_core_page_seo function content
    start = content.find("function ipob_hubs_core_page_seo()")
    end = content.find("function ipob_hubs_archive_view()", start)
    core_content = content[start:end]

    # Check title lengths in core map
    matches = re.findall(r"'title'\s*=>\s*(?:\"([^\"]+)\"|'([^']+)')", core_content)
    titles = [m[0] or m[1] for m in matches]
    assert len(titles) >= 10
    for t in titles:
        # replace dynamic {$year} with 2026 for length checking
        t_clean = t.replace("{$year}", "2026")
        assert 45 <= len(t_clean) <= 62, f"Title length {len(t_clean)} out of target 50-60 chars: '{t_clean}'"

    # Check description lengths in core map
    desc_matches = re.findall(r"'description'\s*=>\s*(?:\"([^\"]+)\"|'([^']+)')", core_content)
    descs = [m[0] or m[1] for m in desc_matches]
    assert len(descs) >= 10
    for d in descs:
        d_clean = d.replace("{$year}", "2026")
        assert 135 <= len(d_clean) <= 165, f"Description length {len(d_clean)} out of target 140-160 chars: '{d_clean}'"

    # 3. Check H1 upgrade lengths (must be <= 65 chars)
    h1_replacements = re.findall(r"<h1>(.*?)</h1>", content)
    assert len(h1_replacements) >= 8
    for h in h1_replacements:
        # ignore HTML entities in length
        h_clean = h.replace("&amp;", "&")
        assert len(h_clean) <= 65, f"H1 length {len(h_clean)} exceeds 65 chars: '{h_clean}'"


def test_ipo_calendar_updater_utility_page_titles():
    """Verify that automated utility tracker push titles conform to concise SEO standards (<= 50 chars)."""
    from pathlib import Path
    import re

    updater_py = Path(__file__).resolve().parent.parent / "research" / "ipo_calendar_updater.py"
    content = updater_py.read_text(encoding="utf-8")

    # Extract all push_page_update calls in update_all_utility_trackers
    start = content.find("def update_all_utility_trackers():")
    end = content.find("if not os.getenv(\"PYTEST_CURRENT_TEST\"):")
    block = content[start:end]

    titles = re.findall(r'push_page_update\(\s*[A-Z_]+,\s*(?:f?"([^"]+)"|\'([^\']+)\')', block)
    parsed_titles = [t[0] or t[1] for t in titles]
    assert len(parsed_titles) >= 8, f"Found only {len(parsed_titles)} push titles in block"
    for title in parsed_titles:
        clean = title.replace("{yr}", "2026")
        assert len(clean) <= 50, f"Utility page push title too long ({len(clean)} chars): '{clean}'"


def test_build_focus_keyword_and_wp_payload(monkeypatch):
    """Verify focus keyword generation and AIOSEO REST payload wiring in publish_post."""
    import json
    from unittest.mock import MagicMock
    from quality.seo_element_gate import build_focus_keyword
    from publisher import wp_client

    assert build_focus_keyword("Hero Motors IPO GMP Today", entity="Hero Motors Limited", category="GMP Updates") == "Hero Motors IPO GMP"
    assert build_focus_keyword("Apex Solar Allotment Status", entity="Apex Solar Pvt. Ltd.", category="IPO News") == "Apex Solar IPO allotment"
    assert build_focus_keyword("SEBI F&O Expiry Overhaul: CAS Shift Explained", entity="", category="Market Analysis") == "SEBI F&O Expiry Overhaul"

    captured = {}

    class DummyResp:
        def __init__(self, body):
            self._body = body

        def read(self):
            return json.dumps(self._body).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(wp_client, "get_or_create_category", lambda name: 7)

    def fake_urlopen(req, timeout=30):
        captured["payload"] = json.loads(req.data.decode("utf-8"))
        return DummyResp({"id": 999, "link": "https://ipobulletin.com/news/test/"})

    monkeypatch.setattr(wp_client.urllib.request, "urlopen", fake_urlopen)
    res = wp_client.publish_post(
        title="Hero Motors IPO GMP Today",
        content_html="<p>Test</p>",
        category_name="GMP Updates",
        tags=[],
        excerpt="Hero Motors IPO GMP today and price band details.",
        status="draft",
        focus_keyword="Hero Motors IPO GMP",
    )
    assert res and res["id"] == 999
    assert captured["payload"]["aioseo_meta_data"]["keyphrases"]["focus"]["keyphrase"] == "Hero Motors IPO GMP"



