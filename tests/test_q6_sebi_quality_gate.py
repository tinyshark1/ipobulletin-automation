import json
import os
import pytest
from pathlib import Path
from quality.sebi_quality_gate import verify_sebi_rules, get_sebi_quality_gate
from quality.publish_rules import check_sebi_rules
from quality.prepublish_gate import review_article

# 1. Rules JSON existence & schema integrity
def test_rules_sebi_json_structure():
    rules_path = Path('data/rules_sebi.json')
    assert rules_path.exists(), "data/rules_sebi.json must exist"
    with open(rules_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    assert 'rules' in data
    assert len(data['rules']) >= 8
    for r in data['rules']:
        assert 'rule_id' in r
        assert 'source' in r
        assert 'section' in r
        assert 'allowed_values' in r
        assert 'invalid_patterns' in r

# 2. Anchor lock-in tests
def test_anchor_lockin_compliant_passes():
    title = "Tata Capital IPO: Anchor Book Allotment Details"
    content = "<p>Under SEBI regulations, 50% of the anchor investor allocation is locked in for 30 days, while the remaining 50% portion is locked in for 90 days from the date of allotment.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True, f"Compliant anchor lock-in should pass, got error: {reason}"

def test_anchor_lockin_invalid_45_days_blocked():
    title = "Upcoming IPO: Anchor Investor Lock-in Update"
    content = "<p>Institutional investors should note the anchor lock-in of 45 days applies to all allotments.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-253-ANCHOR-LOCKIN" in reason

def test_anchor_lockin_invalid_180_days_blocked():
    title = "SME IPO Anchor Allocations"
    content = "<p>All anchor shares carry a 180 days anchor lock-in period before open market sale.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-253-ANCHOR-LOCKIN" in reason

def test_anchor_lockin_invalid_100_percent_30_days_blocked():
    title = "Anchor Lock-in Expiry Analysis"
    content = "<p>Market participants expect heavy selling as 100% anchor shares lock-in for 30 days expires this week.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-253-ANCHOR-LOCKIN" in reason

# 3. T+3 Listing timeline tests
def test_t3_listing_timeline_compliant_passes():
    title = "Mainboard IPO Schedule and Listing Date"
    content = "<p>In compliance with SEBI norms, the company will debut under the mandatory T+3 listing timeline on the NSE and BSE.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True

def test_t3_listing_legacy_t6_blocked():
    title = "New IPO Bidding and Listing Schedule"
    content = "<p>Following the issue closure, the shares will list under T+6 timeline on Dalal Street.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-CIR-2023-T3-LISTING" in reason

def test_t3_listing_invalid_7_days_blocked():
    title = "IPO Listing Day Expectations"
    content = "<p>The exchange confirmed listing takes 7 working days following the basis of allotment.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-CIR-2023-T3-LISTING" in reason

# 4. Retail individual investor ceiling tests
def test_retail_limit_two_lakh_compliant_passes():
    title = "Retail Quota and Application Lot Details"
    content = "<p>Retail individual investors can bid up to ₹2,00,000 across multiple lots in this public issue.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True

def test_retail_limit_five_lakh_blocked():
    title = "Retail Bidding Window Opens"
    content = "<p>In this issue, retail investors can bid up to ₹5 lakh under the individual category.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-002-RETAIL-LIMIT" in reason

def test_retail_limit_one_lakh_blocked():
    title = "Retail Category Guidelines"
    content = "<p>Small investors face a retail quota limit of ₹1 lakh per application.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-002-RETAIL-LIMIT" in reason

# 5. Employee reservation quota tests
def test_employee_quota_five_percent_compliant_passes():
    title = "Company Files DRHP with SEBI"
    content = "<p>The draft prospectus proposes reserving 5% of post-issue capital for eligible employees with a discount.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True

def test_employee_quota_ten_percent_blocked():
    title = "Issue Structure & Quotas"
    content = "<p>The board approved an employee quota of 10% of post-issue capital for internal staff.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-033-EMPLOYEE-RESERVATION" in reason

def test_employee_quota_fifteen_percent_blocked():
    title = "Promoter Dilution Details"
    content = "<p>Management confirmed plans to reserve 15% for employees in the upcoming issue.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-033-EMPLOYEE-RESERVATION" in reason

# 6. Trading days and weekend trading prohibition tests
def test_trading_days_weekday_compliant_passes():
    title = "Stock Market Weekly Outlook"
    content = "<p>Trading on the NSE and BSE resumes Monday through Friday from 9:15 AM to 3:30 PM IST.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True

def test_trading_on_sunday_blocked():
    title = "Special Session Announcement"
    content = "<p>Brokers informed clients that trading on Sunday will take place for three hours.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-EXCHANGE-TRADING-DAYS" in reason

def test_market_open_on_sunday_blocked():
    title = "Weekend Primary Market Action"
    content = "<p>Due to high investor interest, markets will trade on Sunday morning.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-EXCHANGE-TRADING-DAYS" in reason

def test_trading_on_saturday_blocked_unless_muhurat():
    title = "Weekend Bidding Schedule"
    content = "<p>Investors can participate as trading on this Saturday is active.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-EXCHANGE-TRADING-DAYS" in reason

# 7. Taxonomy: No IPO hubs from guide posts
def test_no_ipo_hubs_from_guide_posts():
    title = "How IPO Allotment Works: Complete Investor Guide"
    content = "<p>This educational guide walks you through the registrar lottery algorithm and allotment steps.</p>"
    # Pass metadata indicating invalid hub taxonomy assignment to guide
    ok, reason = check_sebi_rules(title, content, category="IPO Guides", metadata={'term_taxonomy': 'ipob_ipo'})
    assert ok is False
    assert "SEBI-ICDR-TAXONOMY-NO-GUIDE-HUBS" in reason

# 8. Price band 20% spread restriction tests
def test_price_band_spread_compliant_passes():
    title = "Company Announces IPO Price Band"
    content = "<p>The promoters have fixed the IPO price band of ₹100 to ₹120 per share (a 20% bid spread).</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is True

def test_price_band_spread_excessive_blocked():
    title = "Company Announces IPO Price Band"
    content = "<p>The promoters have fixed the IPO price band of ₹100 to ₹135 per share for public bidding.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-127-PRICE-BAND-SPREAD" in reason
    assert "spread of 35.0%" in reason

# 9. Quota routes tests
def test_quota_profitable_route_invalid_blocked():
    title = "Issue Allocation Breakup"
    content = "<p>The retail quota under regulation 6(1) is 15% with QIB taking the remainder.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-006-QUOTAS-PROFITABLE" in reason

def test_quota_qib_route_invalid_blocked():
    title = "Alternative Route Allocation"
    content = "<p>Under the unprofitable route under 6(2), the retail quota is reserved at 35%.</p>"
    ok, reason = check_sebi_rules(title, content)
    assert ok is False
    assert "SEBI-ICDR-006-QUOTAS-QIB-ROUTE" in reason

# 10. End-to-end Prepublish Gate integration
def test_prepublish_gate_rejects_sebi_violations():
    title = "Upcoming Mega IPO: Dates and Bidding Window"
    bad_html = """
    <p>This upcoming issue opens next week. Retail investors can bid up to ₹5 lakh under the individual category.
    Furthermore, anchor shares carry a 45 days anchor lock-in period. Markets will trade on Sunday.</p>
    <div class="ipo-regulatory-disclaimer">Not investment advice. For educational purposes only.</div>
    <table><tr><th>Metric</th><th>Value</th></tr><tr><td>P/E ratio</td><td>25.4</td></tr></table>
    """
    res = review_article(title, bad_html, category="IPO News & Analysis", recent_titles=[], ipos=[])
    assert res.status == "reject", f"Expected reject status, got {res.status}"
    assert any("SEBI Compliance Violation" in b for b in res.blocks)
