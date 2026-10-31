"""Tests for tools/push_ipo_data.py payload builder and enrichment logic."""
import datetime as _dt
import pytest

from tools import push_ipo_data as pid


def test_extract_issue_price():
    assert pid._extract_issue_price("88-93", None) == 93.0
    assert pid._extract_issue_price("₹78 to ₹82", None) == 82.0
    assert pid._extract_issue_price("₹1,000 (fixed)", None) == 1000.0
    assert pid._extract_issue_price("1065-1119", "1119") == 1119.0
    assert pid._extract_issue_price("", "") is None


def test_add_business_days():
    # Friday 2026-10-23
    fri = _dt.date(2026, 10, 23)
    # T+1: Monday 2026-10-26
    assert pid._add_business_days(fri, 1) == _dt.date(2026, 10, 26)
    # T+3: Wednesday 2026-10-28
    assert pid._add_business_days(fri, 3) == _dt.date(2026, 10, 28)


def test_listing_gain_computation():
    row = {
        "name": "Test Co",
        "slug": "test-co",
        "price_band": "100",
        "listing_close": 135.0
    }
    enriched = pid._gmp_row(row)
    assert enriched["issue_price"] == 100.0
    assert enriched["listing_close"] == 135.0
    assert enriched["listing_gain_pct"] == 35.0


def test_enrichment_from_exchange_links(monkeypatch):
    mock_links = {
        "testcompany": {
            "name": "Test Company Limited",
            "nse": "https://www.nseindia.com/market-data/issue-information?symbol=TEST&series=EQ",
            "dates": ["2026-10-21", "2026-10-23", "2026-10-28"]
        }
    }
    monkeypatch.setattr(pid, "load_enrichment_data", lambda: ({}, mock_links))

    row = {
        "name": "Test Company Limited",
        "slug": "test-company",
        "price_band": "50-55",
        "close_date": "2026-10-23"
    }
    enriched = pid._gmp_row(row)
    assert enriched["exchange"] == "NSE"
    assert enriched["issue_price"] == 55.0
    assert enriched["listing_date"] == "2026-10-28"  # Verified from exchange dates
    assert enriched["listing_date_expected"] == ""
    assert enriched["allotment_date"] == ""  # Never sent calculated date as real
    assert enriched["allotment_date_expected"] == "2026-10-26"  # T+1 expected date


def test_calculated_dates_expected(monkeypatch):
    # Empty enrichment caches
    monkeypatch.setattr(pid, "load_enrichment_data", lambda: ({}, {}))

    # Case 1: No real allotment or listing dates provided -> stored in *_expected, real dates empty
    row1 = {
        "name": "Upcoming Co",
        "slug": "upcoming-co",
        "close_date": "2026-10-23"  # Friday
    }
    enriched1 = pid._gmp_row(row1)
    assert enriched1["allotment_date"] == ""
    assert enriched1["allotment_date_expected"] == "2026-10-26"  # T+1 Monday
    assert enriched1["listing_date"] == ""
    assert enriched1["listing_date_expected"] == "2026-10-28"  # T+3 Wednesday

    # Case 2: Real allotment and listing dates explicitly provided -> stored in real fields, expected empty
    row2 = {
        "name": "Confirmed Co",
        "slug": "confirmed-co",
        "close_date": "2026-10-23",
        "allotment_date": "2026-10-25",
        "listing_date": "2026-10-27"
    }
    enriched2 = pid._gmp_row(row2)
    assert enriched2["allotment_date"] == "2026-10-25"
    assert enriched2["allotment_date_expected"] == ""
    assert enriched2["listing_date"] == "2026-10-27"
    assert enriched2["listing_date_expected"] == ""


def test_build_payload_structure():
    cache = {
        "gmp": [{"name": "GMP Co", "slug": "gmp-co", "price_band": "100-110", "gmp": {"price": "20"}}],
        "ipos": [{"name": "IPO Co", "slug": "ipo-co", "price_band": "50"}],
        "subscriptions": {"ipo-co": {"name": "IPO Co", "subscription": "5.5"}}
    }
    payload = pid.build_payload(cache)
    assert len(payload["gmp"]) == 1
    assert payload["gmp"][0]["issue_price"] == 110.0
    assert payload["gmp"][0]["gmp"] == 20.0
    assert len(payload["ipos"]) == 1
    assert payload["ipos"][0]["issue_price"] == 50.0
    assert payload["ipos"][0]["gmp"] is None
    assert "ipo-co" in payload["subscriptions"]
