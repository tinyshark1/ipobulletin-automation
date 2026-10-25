"""Unit tests for N25 API cleaning, deduplication, and merge precedence layer."""
import json
from pathlib import Path
from unittest.mock import patch
import pytest

from tools import push_ipo_data as pid

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "api_site_bundle_2026-10-25.json"


def test_clean_company_name_stray_suffixes():
    """Verify stray suffixes (Closed, Open, Upcoming) are stripped from company names."""
    cases = [
        ("Tonbo Imaging Closed", "Tonbo Imaging"),
        ("Paras Healthcare Closed", "Paras Healthcare"),
        ("Zetwerk Closed", "Zetwerk"),
        ("Sahajanand Medical Closed", "Sahajanand Medical"),
        ("Omara Ventures Open", "Omara Ventures"),
        ("Acme Universal Closed", "Acme Universal"),
        ("R.K.Fashion Open", "R.K.Fashion"),
        ("German Green Steel Closed", "German Green Steel"),
        ("Shah Investor's Closed", "Shah Investor's"),
        ("Nityas Gems Closed", "Nityas Gems"),
        ("Normal Company Limited", "Normal Company Limited"),
    ]
    for raw, expected in cases:
        assert pid.clean_company_name(raw) == expected


def test_company_match_key():
    """Verify normalized matching key ignores stopwords, punctuation, and suffixes."""
    # Suffixes and stopwords should match the canonical company
    k1 = pid.company_match_key("Tonbo Imaging India Limited")
    k2 = pid.company_match_key("Tonbo Imaging Closed")
    assert k1 == k2 == "tonbo imaging"

    k3 = pid.company_match_key("Paras Healthcare Closed")
    k4 = pid.company_match_key("Paras Healthcare Limited")
    assert k3 == k4 == "paras healthcare"

    k5 = pid.company_match_key("Bonfiglioli Transmissions Limited")
    k6 = pid.company_match_key("Bonfiglioli Transmissions")
    assert k5 == k6 == "bonfiglioli transmissions"


def test_exclusions_filtering():
    """Verify non-IPO entities are dropped via exclusions list."""
    exclusions = pid.load_exclusions()
    assert "National Stock Exchange of India Limited" in exclusions
    assert any("Rays of Belief" in x for x in exclusions)

    assert pid.is_excluded("National Stock Exchange of India Limited", exclusions) is True
    assert pid.is_excluded("NSE India Limited", exclusions) is False
    assert pid.is_excluded("Rays of Belief Limited- For Profit Social Enterprise (FPSE)", exclusions) is True
    assert pid.is_excluded("Core4 Engineers Limited", exclusions) is False


def test_derive_status_fixed_ist_clock():
    """Verify status is derived strictly from dates in IST (ignoring API status)."""
    fixed_today = "2026-10-25"

    # Core4 Engineers: API says "upcoming", but dates 23 Oct to 27 Oct mean OPEN on 25 Oct
    status_core4 = pid.derive_status(
        open_date="2026-10-23",
        close_date="2026-10-27",
        listing_date=None,
        today_ist=fixed_today,
    )
    assert status_core4 == "open"

    # Listed issue: listing date on or before today
    assert pid.derive_status(
        open_date="2026-10-15",
        close_date="2026-10-19",
        listing_date="2026-10-23",
        today_ist=fixed_today,
    ) == "listed"

    # Closed issue: close date passed, but not yet listed
    assert pid.derive_status(
        open_date="2026-10-18",
        close_date="2026-10-22",
        listing_date="2026-10-28",
        today_ist=fixed_today,
    ) == "closed"

    # Upcoming issue: open date in future
    assert pid.derive_status(
        open_date="2026-10-28",
        close_date="2026-10-30",
        listing_date=None,
        today_ist=fixed_today,
    ) == "upcoming"

    # No dates: defaults to upcoming
    assert pid.derive_status(None, None, None, today_ist=fixed_today) == "upcoming"


def test_format_price_band():
    """Verify price band formatting produces clean strings and never dashes/zeros."""
    assert pid.format_price_band(700, 700) == "₹700"
    assert pid.format_price_band(142, 150) == "₹142 to ₹150"
    assert pid.format_price_band(None, 500) == "₹500"
    assert pid.format_price_band(300, None) == "₹300"
    assert pid.format_price_band(None, None) == ""
    assert pid.format_price_band(0, 0) == "₹0"  # if numerical 0 explicitly passed


def test_clean_and_dedup_api_rows_bonfiglioli():
    """Verify duplicate rows (such as Bonfiglioli Transmissions) are merged into one."""
    raw_rows = [
        {
            "id": 157,
            "ipo_name": "Bonfiglioli Transmissions Limited",
            "slug": "bonfiglioli-transmissions-closed",
            "issue_type": "mainboard",
            "status": "listed",
            "price_band_low": 586.0,
            "price_band_high": 586.0,
            "open_date": "2026-10-15",
            "close_date": "2026-10-19",
            "listing_date": "2026-10-23",
            "gmp": 68.0,
            "sources": 2,
        },
        {
            "id": 132,
            "ipo_name": "Bonfiglioli Transmissions Limited",
            "slug": "bonfiglioli-transmissions-upcoming",
            "issue_type": "mainboard",
            "status": "listed",
            "price_band_low": 586.0,
            "price_band_high": 586.0,
            "open_date": "2026-10-15",
            "close_date": "2026-10-19",
            "listing_date": "2026-10-23",
            "gmp": 66.0,
            "sources": 1,
        },
    ]
    cleaned = pid.clean_and_dedup_api_rows(raw_rows, is_gmp_bucket=True, exclusions=[])
    assert len(cleaned) == 1
    assert cleaned[0]["name"] == "Bonfiglioli Transmissions Limited"
    assert cleaned[0]["sources_n"] == 2
    assert cleaned[0]["source"] == "api"


def test_clean_and_dedup_tonbo_suffix_merge():
    """Verify row with stray suffix merges into canonical row and fills dates."""
    raw_rows = [
        {
            "id": 138,
            "ipo_name": "Tonbo Imaging India Limited",
            "slug": "tonbo-imaging-india",
            "open_date": "2026-10-15",
            "close_date": "2026-10-19",
            "listing_date": "2026-10-23",
            "gmp": 452.0,
            "sources": 1,
        },
        {
            "id": 158,
            "ipo_name": "Tonbo Imaging Closed",
            "slug": "tonbo-imaging-closed",
            "open_date": None,
            "close_date": None,
            "listing_date": None,
            "gmp": 450.0,
            "sources": 1,
        },
    ]
    cleaned = pid.clean_and_dedup_api_rows(raw_rows, is_gmp_bucket=True, exclusions=[])
    assert len(cleaned) == 1
    assert cleaned[0]["name"] == "Tonbo Imaging India Limited"
    assert cleaned[0]["open_date"] == "2026-10-15"
    assert cleaned[0]["status"] == "listed"


def test_merge_precedence_api_over_ipoguru():
    """Verify merge precedence: API values win, empty values never overwrite non-empty values."""
    api_bundle = {
        "generated_at": "2026-10-25T16:00:00+00:00",
        "gmp": [
            {
                "ipo_name": "Acme Widgets Limited",
                "open_date": "2026-10-26",
                "close_date": "2026-10-28",
                "price_band_low": 200,
                "price_band_high": 210,
                "gmp": 45.0,
                "sources": 2,
                "last_updated": "2026-10-25T16:00:00+00:00",
            }
        ],
        "upcoming": [],
    }

    cache = {
        "gmp": [
            {
                "name": "Acme Widgets Limited",
                "lot_size": 70,  # missing in API, should be filled from cache
                "gmp": {"price": 30.0},  # API 45.0 must NOT be overwritten by cache 30.0
            },
            {
                "name": "Legacy Cache Only Corp",
                "open_date": "2026-10-27",
                "close_date": "2026-10-29",
                "gmp": {"price": 12.0, "updated_at_label": "25 Oct"},
            },
        ],
        "ipos": [],
        "subscriptions": {},
    }

    payload = pid.merge_api_and_cache(
        api_bundle=api_bundle,
        cache=cache,
        exclusions=[],
        accuracy={"ipos_measured": 24, "within_5_pct": 41.7, "within_10_pct": 66.7},
        today_ist="2026-10-25",
    )

    assert payload["source_note"] == "merged"
    assert payload["track_record"]["ipos_measured"] == 24
    assert payload["track_record"]["within_10_pct"] == 66.7

    gmp_rows = {r["name"]: r for r in payload["gmp"]}
    assert "Acme Widgets Limited" in gmp_rows
    acme = gmp_rows["Acme Widgets Limited"]
    assert acme["gmp"] == 45.0  # API value retained
    assert acme["lot_size"] == 70  # gap filled from cache
    assert acme["source"] == "merged"
    assert acme["sources_n"] == 2

    assert "Legacy Cache Only Corp" in gmp_rows
    legacy = gmp_rows["Legacy Cache Only Corp"]
    assert legacy["gmp"] == 12.0
    assert legacy["source"] == "ipoguru"
    assert legacy["sources_n"] == 0


def test_fallback_when_api_fails():
    """Verify fallback payload when API returns None."""
    cache = {
        "gmp": [
            {
                "name": "Emergency Fallback Ltd",
                "open_date": "2026-10-26",
                "close_date": "2026-10-28",
                "gmp": {"price": 25.0},
            }
        ],
        "ipos": [],
        "subscriptions": {},
    }
    payload = pid.build_payload_from_cache_only(cache)
    assert payload["source_note"] == "fallback"
    assert payload["track_record"] == {}
    assert len(payload["gmp"]) == 1
    assert payload["gmp"][0]["source"] == "ipoguru"


def test_real_fixture_processing():
    """Verify processing real 25 Oct 2026 fixture trims exclusions and fixes status."""
    assert FIXTURE_PATH.exists(), f"Fixture missing at {FIXTURE_PATH}"
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    payload = pid.merge_api_and_cache(
        api_bundle=data,
        cache={},
        today_ist="2026-10-25",
    )

    names = [r["name"] for r in payload["gmp"]] + [r["name"] for r in payload["ipos"]]
    # Exclusions must not be present
    assert not any("National Stock Exchange" in n for n in names)
    assert not any("Rays of Belief" in n for n in names)

    # Core4 Engineers must be present and marked open
    c4 = next((r for r in payload["gmp"] + payload["ipos"] if "Core4" in r["name"]), None)
    assert c4 is not None
    assert c4["status"] == "open"

    # Stray suffixes must be stripped
    assert not any(n.endswith(" Closed") or n.endswith(" Open") for n in names)
