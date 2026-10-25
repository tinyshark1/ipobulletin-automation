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


# ---------------------------------------------------------------------------
# N26 Tests: Junk rows, Core4 preservation, Pipeline flagging, Shrink guard
# ---------------------------------------------------------------------------

def test_junk_row_rejection():
    """Verify junk names (₹0, ₹1, Safezone, digit-only) are rejected."""
    # Invalid names
    bad_names = ["₹0", "₹1", "\u20b90", "\u20b91", "Acme Universal Safezone 9", "12345", "A", "AB", ""]
    for name in bad_names:
        valid, reason = pid.is_valid_company_name(name)
        assert not valid, f"Expected {name!r} to be rejected, but got valid=True"
        assert reason, f"Expected rejection reason for {name!r}"

    # Valid names
    good_names = ["Core4 Engineers", "Tonbo Imaging", "Bonfiglioli Transmissions", "Zetwerk", "SMC Global Securities"]
    for name in good_names:
        valid, reason = pid.is_valid_company_name(name)
        assert valid, f"Expected {name!r} to be valid, but got rejected with {reason}"


def test_core4_bridge_keep_last_known_good():
    """Verify Core4 survives even if API has no dates, keeping last known good dates from bridge."""
    api_bundle = {
        "generated_at": "2026-10-26T00:00:00Z",
        "upcoming": [],  # Core4 completely missing from upcoming API bucket
        "gmp": [
            {
                "id": 152,
                "ipo_name": "Core4 Engineers",
                "slug": "core4-engineers",
                "issue_type": "sme",
                "price_band_high": 93.0,
                "open_date": None,
                "close_date": None,
                "gmp": 0.0,
            }
        ],
    }

    # Bridge already holds known good dates
    bridge_data = {
        "ipos": [
            {
                "name": "Core4 Engineers",
                "slug": "core4-engineers-sme-ipo",
                "board": "SME",
                "status": "Open",
                "price_band": "88-93",
                "issue_size": "54.82",
                "lot_size": 1200,
                "open_date": "2026-10-23",
                "close_date": "2026-10-27",
                "allotment_date": "2026-10-28",
                "listing_date": "2026-10-30",
            }
        ],
        "gmp": [],
    }

    payload = pid.merge_api_and_cache(
        api_bundle=api_bundle,
        cache={},
        today_ist="2026-10-25",
        bridge_data=bridge_data,
        record_rejects=False,
    )

    # Core4 must be in ipos
    c4_ipo = next((r for r in payload["ipos"] if "Core4" in r["name"]), None)
    assert c4_ipo is not None, "Core4 must be present in ipos"
    # Known good dates and sizes must survive
    assert c4_ipo["open_date"] == "2026-10-23"
    assert c4_ipo["close_date"] == "2026-10-27"
    assert c4_ipo["lot_size"] == 1200
    assert c4_ipo["issue_size"] == "54.82"
    assert c4_ipo["status"] == "open"

    # Core4 must also be in gmp
    c4_gmp = next((r for r in payload["gmp"] if "Core4" in r["name"]), None)
    assert c4_gmp is not None, "Core4 must be present in gmp"
    assert c4_gmp["open_date"] == "2026-10-23"
    assert c4_gmp["status"] == "open"


def test_pipeline_flag_dateless_upcoming():
    """Verify upcoming rows without dates are marked pipeline: True."""
    api_bundle = {
        "generated_at": "2026-10-26T00:00:00Z",
        "upcoming": [
            {
                "id": 76,
                "ipo_name": "TNA Solutions",
                "open_date": None,
                "close_date": None,
            },
            {
                "id": 77,
                "ipo_name": "Scheduled Firm",
                "open_date": "2026-11-05",
                "close_date": "2026-11-08",
            },
        ],
        "gmp": [],
    }
    payload = pid.merge_api_and_cache(
        api_bundle=api_bundle,
        cache={},
        today_ist="2026-10-26",
        record_rejects=False,
    )
    tna = next(r for r in payload["ipos"] if "TNA" in r["name"])
    assert tna.get("pipeline") is True, "Dateless upcoming row must have pipeline: True"

    sched = next(r for r in payload["ipos"] if "Scheduled" in r["name"])
    assert sched.get("pipeline") is not True, "Dated upcoming row must not have pipeline: True"


def test_shrink_guard_in_main(capsys):
    """Verify push_ipo_data refuses shrink when new payload is <50% of bridge payload."""
    with patch("tools.push_ipo_data.fetch_current_bridge") as mock_bridge, \
         patch("tools.ipob_api_client.fetch_site_bundle") as mock_bundle, \
         patch("tools.ipob_api_client.fetch_accuracy") as mock_acc:

        # Bridge has 100 rows
        mock_bridge.return_value = {
            "ipos": [{"name": f"Company {i}"} for i in range(50)],
            "gmp": [{"name": f"Company {i}"} for i in range(50)],
        }
        # Incoming API bundle only has 10 rows (<50% of 100)
        mock_bundle.return_value = {
            "upcoming": [{"id": i, "ipo_name": f"Company {i}"} for i in range(10)],
            "gmp": [],
        }
        mock_acc.return_value = {}

        exit_code = pid.main(["--dry-run"])
        captured = capsys.readouterr().out
        assert exit_code == 0
        assert "refusing shrink" in captured
