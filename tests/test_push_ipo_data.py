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


def test_api_bundle_enrichment():
    api_bundle = {
        "generated_at": "2026-10-31T14:30:00Z",
        "gmp": [
            {
                "id": 167,
                "ipo_name": "Paras Healthcare Limited",
                "slug": "paras-healthcare",
                "issue_type": "mainboard",
                "status": "listed",
                "price_band_low": 660.0,
                "price_band_high": 693.0,
                "open_date": "2026-10-21",
                "close_date": "2026-10-23",
                "listing_date": "2026-10-28",
                "nse_symbol": "PARASHLTH",
                "gmp": 13.0,
                "gmp_pct": 1.88,
                "estimated_listing": 706.0,
                "sources": 2,
            },
            {
                "id": 162,
                "ipo_name": "Bombay Coated and Special Steels Limited",
                "slug": "bombay-coated",
                "issue_type": "mainboard",
                "status": "bidding",
                "price_band_low": 78.0,
                "price_band_high": 82.0,
                "open_date": "2026-10-29",
                "close_date": "2026-11-02",
                "nse_symbol": "BCSSL",
                "gmp": 7.0,
                "sources": 1,
            }
        ],
        "upcoming": [
            {
                "id": 180,
                "ipo_name": "Acme Tech Innovations Limited",
                "slug": "acme-tech",
                "issue_type": "sme",
                "status": "upcoming",
                "price_band_low": 115.0,
                "price_band_high": 120.0,
                "open_date": "2026-11-10",
                "close_date": "2026-11-12",
                "exchange": "NSE Emerge",
            }
        ],
        "allotment": {
            "items": [
                {
                    "ipo_id": 162,
                    "ipo_name": "Bombay Coated and Special Steels Limited",
                    "slug": "bombay-coated",
                    "status": "bidding",
                    "close_date": "2026-11-02",
                    "allotment_estimated": True,
                }
            ]
        }
    }

    payload = pid.merge_api_and_cache(api_bundle, {}, record_rejects=False)
    ipos = {r["name"]: r for r in payload["ipos"]}

    # Check Paras (Listed)
    paras = ipos["Paras Healthcare Limited"]
    assert paras["status"] == "listed"
    assert paras["issue_price"] == 693.0
    assert paras["listing_close"] == 706.0
    assert paras["listing_gain_pct"] == 1.88
    assert paras["exchange"] == "NSE"
    assert paras["listing_date"] == "2026-10-28"

    # Check Bombay Coated (Open/Bidding with expected dates)
    bcssl = ipos["Bombay Coated and Special Steels Limited"]
    assert bcssl["issue_price"] == 82.0
    assert bcssl["exchange"] == "NSE"
    assert bcssl["close_date"] == "2026-11-02"
    assert bcssl["allotment_date_expected"] == "2026-11-03"  # T+1
    assert bcssl["listing_date_expected"] == "2026-11-05"    # T+3

    # Check Acme (Upcoming SME)
    acme = ipos["Acme Tech Innovations Limited"]
    assert acme["issue_price"] == 120.0
    assert acme["exchange"] == "NSE Emerge"
    assert acme["board"] == "SME"



def test_real_api_fixtures_merge():
    import json
    from pathlib import Path
    fixtures_dir = Path(__file__).parent / "fixtures"
    ipos_fixture = json.loads((fixtures_dir / "api_ipos.json").read_text(encoding="utf-8"))
    gmp_fixture = json.loads((fixtures_dir / "api_gmp.json").read_text(encoding="utf-8"))
    bridge_fixture = json.loads((fixtures_dir / "bridge_55_fixture.json").read_text(encoding="utf-8"))

    bundle = {
        "generated_at": "2026-10-31T14:30:00Z",
        "gmp": gmp_fixture.get("data") or [],
        "upcoming": [],
    }

    payload = pid.merge_api_and_cache(
        api_bundle=bundle,
        cache={},
        bridge_data=bridge_fixture,
        all_ipos=ipos_fixture,
        record_rejects=False,
    )

    ipo_rows = payload.get("ipos", [])
    assert len(ipo_rows) >= 55, f"Expected >= 55 rows, got {len(ipo_rows)}"

    ex_count = sum(1 for r in ipo_rows if r.get("exchange"))
    assert ex_count >= 23, f"Expected >= 23 exchanges, got {ex_count}"

    price_count = sum(1 for r in ipo_rows if r.get("issue_price") is not None)
    assert price_count >= 52, f"Expected >= 52 issue prices, got {price_count}"

    # Verify no test rows leak into payload
    test_names = [r["name"] for r in ipo_rows if pid.TEST_NAME_PATTERNS.search(r["name"])]
    assert test_names == [], f"Found test names in payload: {test_names}"

    # Verify real companies are preserved
    names = {r["name"] for r in ipo_rows}
    assert "Maxwell Engineering Solutions Limited" in names
    assert "Nityas Gems" in names
    assert "Shah Investor's" in names
    assert "German Green Steel" in names
    assert "R.K.Fashion" in names
    assert "Papadmalji Agro" in names
