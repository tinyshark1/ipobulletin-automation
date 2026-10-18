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

def test_indian_fy_quarter_validation_four_cases():
    # Case a: Indian company in Oct with bare "Q3 results" -> rewrites to Q2
    ok_a, msg_a, fixed_a = validate_indian_fy_quarter(
        10, "Nifty IT rallied on strong Q3 results from tech majors.",
        story_type=STORY_MARKET_MOVE, entity="TCS"
    )
    assert not ok_a
    assert "Q2 results" in fixed_a
    assert "Q3 results" not in fixed_a

    # Case b: "Q3 FY26" -> NEVER touched
    ok_b, msg_b, fixed_b = validate_indian_fy_quarter(
        10, "Management provided guidance for Q3 FY26 performance.",
        story_type=STORY_IPO, entity="Hexaware Technologies"
    )
    assert ok_b
    assert "Q3 FY26" in fixed_b

    # Case c: "Q3 2026" -> NEVER touched
    ok_c, msg_c, fixed_c = validate_indian_fy_quarter(
        10, "Target timeline for expansion is Q3 2026 earnings.",
        story_type=STORY_IPO, entity="Swiggy"
    )
    assert ok_c
    assert "Q3 2026" in fixed_c

    # Case d: Global/US story (e.g. Tesla, Anthropic, Wall Street) -> NEVER touched
    ok_d1, msg_d1, fixed_d1 = validate_indian_fy_quarter(
        10, "Tesla reports Q3 results as deliveries hit quarterly record.",
        story_type="global_ipo", entity="Tesla"
    )
    assert ok_d1
    assert "Q3 results" in fixed_d1

    ok_d2, msg_d2, fixed_d2 = validate_indian_fy_quarter(
        10, "Anthropic expands infrastructure ahead of Q3 earnings reports.",
        story_type=STORY_IPO, entity="Anthropic"
    )
    assert ok_d2
    assert "Q3 earnings" in fixed_d2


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
    # Honest labels: only what actually executed
    assert "writing-engine-v2-editor-pass" in res["skills_executed"]
    assert "fintech-editorial-writer-v2" not in res["skills_executed"]
    assert "ipo-fact-checker" not in res["skills_executed"]
    assert "thumbnail-art-director" not in res["skills_executed"]
    assert "seo-growth-auditor" not in res["skills_executed"]
    assert res["overall_score"] > 0


def test_title_quarter_handling():
    # Indian company bare Q3 in headline -> rewrites to Q2
    res_in = score_and_edit_article(
        title="TCS Q3 Results: Profit Up 5% on Cloud Demand",
        content_html="<p>TCS announced solid numbers.</p>",
        story_type=STORY_IPO,
        entity="TCS",
        publish_month=10
    )
    assert "Q2 Results" in res_in["title"]
    assert "indian-fy-quarter-validator" in res_in["skills_executed"]

    # Global company in headline -> NOT touched
    res_us = score_and_edit_article(
        title="Tesla Q3 Results: Deliveries Top Wall Street Forecasts",
        content_html="<p>Tesla announced solid numbers.</p>",
        story_type=STORY_IPO,
        entity="Tesla",
        publish_month=10
    )
    assert "Tesla Q3 Results" in res_us["title"]

    # Explicit FY26 in headline -> NOT touched
    res_fy = score_and_edit_article(
        title="TCS Q3 FY26 Results Preview: What to Expect",
        content_html="<p>TCS preview numbers.</p>",
        story_type=STORY_IPO,
        entity="TCS",
        publish_month=10
    )
    assert "Q3 FY26 Results" in res_fy["title"]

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


def test_v2_1_proof_samples_exist():
    base = Path(__file__).resolve().parent.parent / "h-a-exchange" / "antigravity-notes" / "samples-v2.1"
    for fname in ["post_1_nifty_it_surge.html", "post_2_sathya_agencies.html", "post_3_anchor_investors.html", "index.html"]:
        p = base / fname
        assert p.exists(), f"Sample v2.1 {fname} must exist"
        assert p.stat().st_size > 1000, f"Sample v2.1 {fname} must not be empty"


def test_check_listed_company_not_upcoming():
    from content.writing_engine_v2 import check_listed_company_not_upcoming
    
    # False claim: Hexaware is already listed
    text = "<p>Investors are awaiting Hexaware Technologies' upcoming IPO next month.</p>"
    ok, issues, fixed = check_listed_company_not_upcoming(text)
    assert not ok
    assert len(issues) >= 1
    assert "Hexaware" in issues[0]
    assert "already listed" in fixed

    # Legitimate unlisted company -> passes
    ok2, issues2, fixed2 = check_listed_company_not_upcoming("<p>Investors are tracking Sathya Agencies' upcoming IPO.</p>")
    assert ok2
    assert len(issues2) == 0


def test_number_and_entity_lock():
    from content.writing_engine_v2 import enforce_number_and_entity_lock

    dossier = {"31,924.10", "11.7%", "84.06", "17 October 2026", "1,204.30"}
    
    # Grounded text passes
    grounded_text = "Nifty IT closed at 31,924.10, surging 11.7% on 17 October 2026."
    ok, unmatched, _ = enforce_number_and_entity_lock(grounded_text, dossier)
    assert ok
    assert len(unmatched) == 0

    # Fabricated numbers fail when > 2 unmatched
    ungrounded_text = "Nifty IT hit 41,250 points, rising 18.5%, with 8,400 crore inflows and 24x multiple."
    ok_bad, unmatched_bad, _ = enforce_number_and_entity_lock(ungrounded_text, dossier)
    assert not ok_bad
    assert len(unmatched_bad) > 2


def test_validate_tables_grounded():
    from content.writing_engine_v2 import validate_tables_grounded

    valid_table = """
    <table>
      <tr><th>Metric</th><th>Value</th></tr>
      <tr><td>Nifty IT</td><td>31,924.10</td></tr>
    </table>
    <p>Source: National Stock Exchange (NSE) Market Feed as of October 17, 2026</p>
    """
    ok, issues = validate_tables_grounded(valid_table)
    assert ok

    invalid_table = """
    <table>
      <tr><th>Company</th><th>P/E</th></tr>
      <tr><td>Fake Corp</td><td>25x</td></tr>
    </table>
    """
    ok_bad, issues_bad = validate_tables_grounded(invalid_table)
    assert not ok_bad
    assert len(issues_bad) == 1


def test_v2_2_proof_samples_exist():
    base = Path(__file__).resolve().parent.parent / "h-a-exchange" / "antigravity-notes" / "samples-v2.2"
    for fname in ["post_1_nifty_it_surge.html", "post_2_sathya_agencies.html", "post_3_anchor_investors.html", "index.html"]:
        p = base / fname
        assert p.exists(), f"Sample v2.2 {fname} must exist"
        assert p.stat().st_size > 1000, f"Sample v2.2 {fname} must not be empty"


def test_validate_market_data_freshness():
    from content.writing_engine_v2 import validate_market_data_freshness
    from datetime import datetime, timedelta

    # 1. Fresh data with live USD/INR (₹94.96) -> passes
    fresh_data = {
        "cnx_it": {"value": 31924.10, "timestamp": datetime.now().isoformat()},
        "usd_inr": {"rate": 94.96, "timestamp": datetime.now().isoformat()}
    }
    ok, issues = validate_market_data_freshness(fresh_data)
    assert ok
    assert len(issues) == 0

    # 2. Stale USD/INR rate (84.06) -> fails
    stale_usd = {
        "usd_inr": {"rate": 84.06, "timestamp": datetime.now().isoformat()}
    }
    ok_usd, issues_usd = validate_market_data_freshness(stale_usd)
    assert not ok_usd
    assert any("Stale or invalid USD/INR rate" in i for i in issues_usd)

    # 3. Old timestamp (>24h) -> fails
    old_data = {
        "cnx_it": {"value": 31924.10, "timestamp": (datetime.now() - timedelta(hours=36)).isoformat()}
    }
    ok_old, issues_old = validate_market_data_freshness(old_data)
    assert not ok_old
    assert any("stale" in i for i in issues_old)


def test_clean_index_point_units():
    from content.writing_engine_v2 import clean_index_point_units

    text = "Nifty IT 52-week range ₹25,699.10 – ₹40,301.40 was tested."
    cleaned = clean_index_point_units(text)
    assert "₹" not in cleaned
    assert "points" in cleaned


def test_validate_date_and_relative_terms():
    from content.writing_engine_v2 import validate_date_and_relative_terms

    text = "Earlier this year, large IT listings like Hexaware Technologies demonstrated strong appetite."
    ok, issues, fixed = validate_date_and_relative_terms(text, current_year=2026)
    assert not ok
    assert any("Hexaware listed in Feb 2025" in i for i in issues)
    assert "In February 2025" in fixed
    assert "Earlier this year" not in fixed


def test_trading_calendar_guard():
    from datetime import datetime, date
    from zoneinfo import ZoneInfo
    from content.trading_calendar import is_trading_day, get_last_trading_date, get_dateline_trading_phrase, IST
    from content.writing_engine_v2 import sanitize_trading_day_mentions

    # 1. Weekends: Saturday and Sunday
    sunday = datetime(2026, 10, 18, 12, 0, tzinfo=IST)
    saturday = datetime(2026, 10, 17, 12, 0, tzinfo=IST)
    friday_midday = datetime(2026, 10, 16, 12, 0, tzinfo=IST)
    assert not is_trading_day(sunday)
    assert not is_trading_day(saturday)
    assert is_trading_day(friday_midday)

    assert get_last_trading_date(sunday) == date(2026, 10, 16)
    assert get_last_trading_date(saturday) == date(2026, 10, 16)

    # 2. Dateline phrase on Sunday -> "As of Friday, October 16, 2026"
    assert get_dateline_trading_phrase(sunday) == "As of Friday, October 16, 2026"

    # 3. Time of day on Monday:
    monday_morning = datetime(2026, 10, 19, 7, 7, tzinfo=IST)
    monday_open = datetime(2026, 10, 19, 9, 14, tzinfo=IST)
    monday_midday = datetime(2026, 10, 19, 11, 30, tzinfo=IST)
    monday_close = datetime(2026, 10, 19, 15, 45, tzinfo=IST)

    assert is_trading_day(monday_morning)
    assert get_dateline_trading_phrase(monday_morning) == "Ahead of Monday's session"
    assert get_dateline_trading_phrase(monday_open) == "Ahead of Monday's session"
    assert get_dateline_trading_phrase(monday_midday) == "During trading on Monday"
    assert get_dateline_trading_phrase(monday_close) == "At Monday's close"

    # 4. Exchange Holiday: Dussehra (Tuesday, 20 Oct 2026)
    dussehra = datetime(2026, 10, 20, 10, 0, tzinfo=IST)
    assert not is_trading_day(dussehra)
    assert get_last_trading_date(dussehra) == date(2026, 10, 19)  # Monday 19 Oct
    assert get_dateline_trading_phrase(dussehra) == "As of Monday, October 19, 2026"

    # 5. Good Friday (Friday, 3 Apr 2026) -> Previous trading date is Thursday 2 Apr 2026
    good_friday = datetime(2026, 4, 3, 10, 0, tzinfo=IST)
    assert not is_trading_day(good_friday)
    assert get_last_trading_date(good_friday) == date(2026, 4, 2)
    assert get_dateline_trading_phrase(good_friday) == "As of Thursday, April 02, 2026"

    # 6. Sanitizer rewriting "During trading on Sunday"
    raw_html = "<p><strong>MUMBAI</strong> — During trading on Sunday, market participants monitored fresh filings.</p>"
    cleaned, issues = sanitize_trading_day_mentions(raw_html, dt=sunday)
    assert "During trading on Sunday" not in cleaned
    assert "As of Friday, October 16, 2026" in cleaned
    assert len(issues) > 0

    # 7. Sanitizer rewriting "During trading on Monday" before market open (07:07 slot)
    raw_mon_pre = "<p><strong>MUMBAI</strong> — During trading on Monday, primary market sentiment remained focused on filings.</p>"
    cleaned_m, issues_m = sanitize_trading_day_mentions(raw_mon_pre, dt=monday_morning)
    assert "During trading on Monday" not in cleaned_m
    assert "Ahead of Monday's session" in cleaned_m
    assert len(issues_m) > 0

    # 8. Sanitizer rewriting "During trading on Tuesday" on Dussehra holiday
    raw_holiday = "<p><strong>MUMBAI</strong> — During trading on Tuesday, primary market sentiment remained stable.</p>"
    cleaned_h, issues_h = sanitize_trading_day_mentions(raw_holiday, dt=dussehra)
    assert "During trading on Tuesday" not in cleaned_h
    assert "As of Monday, October 19, 2026" in cleaned_h
    assert len(issues_h) > 0

    # 9. Regular trading hours: "During trading on Wednesday" remains untouched
    wednesday_midday = datetime(2026, 10, 21, 11, 0, tzinfo=IST)
    raw_wed = "<p><strong>MUMBAI</strong> — During trading on Wednesday, Nifty moved higher.</p>"
    cleaned_w, issues_w = sanitize_trading_day_mentions(raw_wed, dt=wednesday_midday)
    assert "During trading on Wednesday" in cleaned_w
    assert len(issues_w) == 0


def test_2027_trading_calendar_fallback(caplog):
    """Verifies that an unlisted year (2027) logs a warning and falls back to weekend-only logic without crashing."""
    import logging
    from datetime import datetime, date
    from zoneinfo import ZoneInfo
    from content.trading_calendar import is_trading_day, get_last_trading_date, IST

    sunday_2027 = datetime(2027, 3, 14, 12, 0, tzinfo=IST)
    monday_2027 = datetime(2027, 3, 15, 12, 0, tzinfo=IST)

    with caplog.at_level(logging.WARNING):
        # Sunday should be identified as non-trading day via weekend fallback
        assert not is_trading_day(sunday_2027)
        # Monday should be identified as trading day via weekend fallback
        assert is_trading_day(monday_2027)
        # Last trading date from Sunday is Friday 12 Mar 2027
        assert get_last_trading_date(sunday_2027) == date(2027, 3, 12)

    assert any("No official exchange holiday calendar registered for year 2027" in record.message for record in caplog.records)


def test_all_16_official_nse_2026_holidays():
    """Verifies all 16 official NSE trading holidays for 2026 per official exchange circular."""
    from datetime import date
    from content.trading_calendar import is_trading_holiday, NSE_TRADING_HOLIDAYS_BY_YEAR

    expected_16_holidays = [
        date(2026, 1, 15),   # Maharashtra Municipal / Local Elections
        date(2026, 1, 26),   # Republic Day
        date(2026, 3, 3),    # Holi
        date(2026, 3, 26),   # Ram Navami
        date(2026, 3, 31),   # Mahavir Jayanti
        date(2026, 4, 3),    # Good Friday
        date(2026, 4, 14),   # Dr. Baba Saheb Ambedkar Jayanti
        date(2026, 5, 1),    # Maharashtra Day
        date(2026, 5, 28),   # Bakri Id / Id-Ul-Zuha
        date(2026, 6, 26),   # Muharram
        date(2026, 9, 14),   # Ganesh Chaturthi
        date(2026, 10, 2),   # Mahatma Gandhi Jayanti
        date(2026, 10, 20),  # Dussehra
        date(2026, 11, 10),  # Diwali Balipratipada
        date(2026, 11, 24),  # Guru Nanak Jayanti
        date(2026, 12, 25),  # Christmas
    ]

    holidays_2026 = NSE_TRADING_HOLIDAYS_BY_YEAR[2026]
    assert len(holidays_2026) == 16, f"Expected 16 holidays, found {len(holidays_2026)}"

    for d in expected_16_holidays:
        is_hol, name = is_trading_holiday(d)
        assert is_hol, f"Expected {d} to be recognized as trading holiday"
        assert name is not None

    # Confirm non-holidays are NOT in the list
    non_holidays = [
        date(2026, 2, 16),  # Mahashivratri (not NSE holiday)
        date(2026, 3, 20),  # Id-ul-Fitr (not NSE holiday)
        date(2026, 5, 27),  # Wrong Bakri Id date (correct is 28 May)
        date(2026, 8, 25),  # Milad-un-Nabi (not NSE holiday)
        date(2026, 11, 8),  # Sunday / Muhurat only
    ]
    for d in non_holidays:
        is_hol, _ = is_trading_holiday(d)
        assert not is_hol, f"Expected {d} NOT to be a weekday exchange trading holiday"




