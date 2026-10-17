import pytest
from pathlib import Path
from content.writing_engine_v2 import (
    detect_story_type,
    validate_indian_fy_quarter,
    score_and_edit_article,
    STORY_IPO,
    STORY_MARKET_MOVE,
    STORY_EXPLAINER_GUIDE,
    STORY_LISTING_DAY,
)
from quality.publish_rules import check_off_mission_topic

def test_story_type_detection():
    assert detect_story_type("Nifty IT Surge 11.7%", {"category": "Market Analysis"}) == STORY_MARKET_MOVE
    assert detect_story_type("Anchor Investors in IPOs: Allocation Rules and Why They Matter", {"category": "IPO Guides"}) == STORY_EXPLAINER_GUIDE
    assert detect_story_type("HD Fire Protect Lists at 12% Premium on Debut", {"category": "Listing Day Reviews"}) == STORY_LISTING_DAY
    assert detect_story_type("Hexaware Technologies IPO: Price Band and Dates", {"category": "IPO News & Analysis"}) == STORY_IPO

def test_indian_fy_quarter_validation():
    # October is Q2 of Indian FY, NOT Q3!
    ok, msg, fixed = validate_indian_fy_quarter(10, "Nifty IT rallied on strong Q3 results from tech majors.")
    assert not ok
    assert "Q2" in fixed
    assert "Q3" not in fixed

    # October with Q2 results is valid
    ok2, msg2, fixed2 = validate_indian_fy_quarter(10, "TCS announced stellar Q2 results.")
    assert ok2
    assert "Q2" in fixed2

def test_score_and_edit_article_removes_banned_phrases():
    sample_html = """
    <p>The rally signals returning confidence among market participants as IT firms navigate choppy waters.</p>
    <table><tr><td>Lot Economics</td></tr></table>
    """
    res = score_and_edit_article(
        title="Nifty IT Weekly Surge",
        content_html=sample_html,
        story_type=STORY_MARKET_MOVE,
        publish_month=10
    )
    cleaned = res["content_html"]
    assert "returning confidence among market participants" not in cleaned
    assert "Lot Economics" not in cleaned
    assert len(res["skills_executed"]) == 4
    assert "fintech-editorial-writer-v2" in res["skills_executed"]
    assert "ipo-fact-checker" in res["skills_executed"]
    assert res["overall_score"] > 0

def test_off_mission_topic_guard():
    # Off-mission European equities should be blocked
    ok, reason = check_off_mission_topic("European Equities: Strong Earnings Offset Tech Selloff, STOXX 600 Gains")
    assert not ok
    assert "off-mission" in reason

    # Off-mission investor philosophy should be blocked
    ok2, reason2 = check_off_mission_topic("Nicholas Sleep: The Nomad Partnership Investment Philosophy")
    assert not ok2
    assert "off-mission" in reason2

    # Legitimate Indian IPO should pass
    ok3, _ = check_off_mission_topic("HDB Financial Services IPO: Price Band, Dates & Issue Size")
    assert ok3

def test_proof_samples_exist():
    base = Path(__file__).resolve().parent.parent / "h-a-exchange" / "antigravity-notes" / "samples-v2"
    for fname in ["post_1_nifty_it_surge.html", "post_2_sathya_agencies.html", "post_3_anchor_investors.html", "index.html"]:
        p = base / fname
        assert p.exists(), f"Sample {fname} must exist"
        assert p.stat().st_size > 1000, f"Sample {fname} must not be empty"
