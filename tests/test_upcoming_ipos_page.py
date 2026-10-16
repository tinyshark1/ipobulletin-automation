import datetime as dt
import re
import pytest

import research.live_tracker_data as LT
import research.ipo_calendar_updater as U
from quality.publish_rules import validate_title, repair_title
from quality.prepublish_gate import review_article

IST = LT.IST
NOW = dt.datetime(2026, 10, 15, 12, 0, tzinfo=IST)


def test_build_upcoming_ipos_html_renders_four_ordered_sections():
    open_ipos = [
        {
            "companyName": "HD Fire Protect Limited",
            "symbol": "HDFIRE",
            "series": "EQ",
            "priceBand": {"min": 258, "max": 271},
            "issueStartDate": "2026-10-13",
            "issueEndDate": "2026-10-15",
            "subscription": {"timesSubscribed": 11.01},
        }
    ]
    upcoming_ipos = [
        {
            "companyName": "Tonbo Imaging India Limited",
            "symbol": "TONBO",
            "series": "EQ",
            "priceBand": {"min": 665, "max": 700},
            "issueStartDate": "2026-10-15",
            "issueEndDate": "2026-10-19",
        }
    ]
    pipeline_ipos = [
        {
            "companyName": "Paramotor Digital Limited",
            "series": "SME",
            "exchange": "BSE SME",
        }
    ]
    listed_ipos = [
        {
            "companyName": "Nityas Gems and Jewellery Limited",
            "symbol": "NITYAS",
            "issuePrice": 75.0,
            "listingDate": "2026-10-08",
            "subscription": {"timesSubscribed": 2.52},
        }
    ]
    gmp_table = {
        "rows": [
            {"name": "Tonbo Imaging India Limited", "gmp": 498.0},
        ]
    }

    html = U.build_upcoming_ipos_html(open_ipos, upcoming_ipos, pipeline_ipos, listed_ipos, gmp_table=gmp_table, now=NOW)

    # 1. Container and CSS checks
    assert "ipob-upcoming-ipos-container" in html
    assert "ipob-tracker-responsive-css" in html
    assert "table-responsive-wrapper" in html

    # 2. Section order: Open now -> Opening soon -> Pipeline -> Recently listed
    sec1_idx = html.find("1. Currently Open for Subscription")
    sec2_idx = html.find("2. Opening Soon — Confirmed Upcoming IPO Dates")
    sec3_idx = html.find("3. SEBI-Approved &amp; DRHP Filings Pipeline")
    sec4_idx = html.find("4. Recently Listed Issues")

    assert sec1_idx != -1, "Section 1 missing"
    assert sec2_idx != -1, "Section 2 missing"
    assert sec3_idx != -1, "Section 3 missing"
    assert sec4_idx != -1, "Section 4 missing"
    assert sec1_idx < sec2_idx < sec3_idx < sec4_idx, "Sections must appear in strictly defined order"

    # 3. Data presence
    assert "HD Fire Protect Limited" in html
    assert "Tonbo Imaging India Limited" in html
    assert "Paramotor Digital Limited" in html
    assert "Nityas Gems and Jewellery Limited" in html
    assert "₹498" in html
    assert "₹258 - ₹271" in html
    assert "SEBI Statutory Disclaimer" in html
    assert "Data as of" in html


def test_build_upcoming_ipos_html_never_empty():
    """Confirms that when datasets are empty, informative fallback notices are rendered
    so the page is never a blank screen or div.watch-empty gap."""
    html = U.build_upcoming_ipos_html([], [], [], [], now=NOW)
    assert "No IPOs have an active bidding window today" in html
    assert "No dated exchange bidding windows are confirmed right now" in html
    assert "Pipeline data is refreshing" in html
    assert "SEBI Statutory Disclaimer" in html
    assert html.count("<h2 class=\"ipob-sec-heading\">") == 4


def test_title_validation_allows_tba_and_tbd():
    """Legit IPO titles can say 'Dates TBA' when dates are not yet announced."""
    ok1, reasons1 = validate_title("Reliance Retail IPO: Dates TBA, ₹100,000 Cr Valuation Expected")
    assert ok1, f"Expected 'Dates TBA' to be valid, got: {reasons1}"

    ok2, reasons2 = validate_title("Swiggy IPO Price Band TBA: What DRHP Discloses")
    assert ok2, f"Expected 'Price Band TBA' to be valid, got: {reasons2}"

    # True placeholder variables are still blocked
    ok3, reasons3 = validate_title("Upcoming IPO: [Company Name] Files DRHP")
    assert not ok3
    assert any("placeholder" in r for r in reasons3)

    ok4, reasons4 = validate_title("Jio Platforms IPO: Price Band {{price_band}}")
    assert not ok4
    assert any("placeholder" in r for r in reasons4)


def test_repair_title_and_prepublish_gate():
    # 1. Dangling currency repair
    bad_t1 = "Paras Healthcare IPO: ₹1, Issue Size, Dates & DRHP Details"
    repaired1 = repair_title(bad_t1, category="IPO News & Analysis", entity="Paras Healthcare")
    assert repaired1 == "Paras Healthcare IPO: Issue Size, Dates & DRHP Details"
    ok1, _ = validate_title(repaired1, category="IPO News & Analysis", entity="Paras Healthcare")
    assert ok1

    # 2. Dangling end delimiter repair
    bad_t2 = "Jio Platforms IPO: Price Band ₹1,065–₹1,119, ₹30,213 Cr —"
    repaired2 = repair_title(bad_t2, category="IPO News & Analysis", entity="Jio Platforms")
    assert repaired2 == "Jio Platforms IPO: Price Band ₹1,065–₹1,119, ₹30,213 Cr"
    ok2, _ = validate_title(repaired2, category="IPO News & Analysis", entity="Jio Platforms")
    assert ok2

    # 3. Generic suffix on educational post repair
    bad_t3 = "ASBA Process: How Banks Block IPO Funds, Issue Size, Dates & DRHP Details"
    repaired3 = repair_title(bad_t3, category="IPO Guides", entity="ASBA Process")
    assert repaired3 == "ASBA Process: How Banks Block IPO Funds"
    ok3, _ = validate_title(repaired3, category="IPO Guides", entity="ASBA Process")
    assert ok3

    # 4. Prepublish gate auto-repairs fixable title without dropping the post to draft or reject
    sample_article = (
        "<p>Paras Healthcare has filed DRHP with SEBI for a public listing in 2026. "
        "The issue comprises fresh issue of shares and an offer for sale. "
        "Investors should note this is for educational purposes and not financial advice. "
        "Regulatory disclosures were submitted to exchange authorities.</p>"
        + "<p>More detailed text about the hospital operations, beds capacity, doctors, and financial revenue growth across NCR and Haryana facilities over the past three fiscal years with EBITDA margins.</p>" * 5
    )
    res = review_article(
        bad_t1,
        sample_article,
        item={"company": "Paras Healthcare", "source": "BSE"},
        dossier={"entity": "Paras Healthcare"},
        category="IPO News & Analysis",
        now=NOW,
    )
    assert not any("invalid title format" in b for b in res.blocks)
    assert any("auto-repaired title format" in f for f in res.fixes)
    assert res.title == "Paras Healthcare IPO: Issue Size, Dates & DRHP Details"
