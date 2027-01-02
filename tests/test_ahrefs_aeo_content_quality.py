"""Tests for Ahrefs AEO/SEO content quality upgrades (Phases 1-3)."""

from content.article_generator import SYSTEM_INSTRUCTION, sanitize_html_for_dark_mode
from content.date_grounding import ungrounded
from run_pipeline import score_topic_bid_priority


def test_sanitize_strips_inline_responsive_style_block():
    legacy = (
        "<style>\n/* IPO Bulletin Responsive Reading & Viewport Protection */\n"
        "html, body { overflow-x: hidden !important; }\n</style>\n"
        "<p><strong>MUMBAI, JANUARY 2, 2027</strong> — FarEye Technologies filed its DRHP.</p>"
    )
    out = sanitize_html_for_dark_mode(legacy)
    assert "IPO Bulletin Responsive Reading" not in out
    assert "<style>" not in out
    assert "ipob-editorial-byline-card" in out
    assert "IPO Bulletin Research Desk" in out
    assert "Editorial &amp; Data Methodology" in out


def test_system_instruction_enforces_aeo_rules():
    assert "45 and 60 characters" in SYSTEM_INSTRUCTION
    assert "EXECUTIVE ANSWER CAPSULE" in SYSTEM_INSTRUCTION
    assert "650 to 950 words" in SYSTEM_INSTRUCTION
    assert "Primary-source outbound citations" in SYSTEM_INSTRUCTION


def test_bid_priority_ranks_ipo_before_macro_wire():
    ipo_item = {"title": "FarEye Technologies IPO DRHP Filed", "category": "IPO News & Analysis", "summary": ""}
    gmp_item = {"title": "ABC Ltd GMP Today Jumps 25%", "category": "Market Analysis", "summary": ""}
    eq_item = {"title": "TCS Q3 Results: Net Profit Rises 8% on NSE", "category": "Market Analysis", "summary": ""}
    macro_item = {"title": "US Markets 2027 Outlook: Wall Street Forecasts", "category": "Market Analysis", "summary": ""}

    assert score_topic_bid_priority(ipo_item) == 0
    assert score_topic_bid_priority(gmp_item) == 0
    assert score_topic_bid_priority(eq_item) == 1
    assert score_topic_bid_priority(macro_item) == 2


def test_dateline_does_not_trigger_false_date_grounding_hold():
    html = (
        '<p><strong>MUMBAI / NEW DELHI, JANUARY 2, 2027</strong> — '
        'Startup IPO pipeline faces listing delays across domestic exchanges.</p>'
    )
    assert ungrounded(html, ["Startup IPO pipeline faces delays"]) == []

    bad_html = (
        '<p><strong>MUMBAI / NEW DELHI, JANUARY 2, 2027</strong> — '
        'The issue opens on January 5, 2027 for retail bidding.</p>'
    )
    assert ungrounded(bad_html, ["Startup IPO pipeline"]) == ["5 Jan"]
