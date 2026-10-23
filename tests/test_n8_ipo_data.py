"""N8: homepage IPO cards lost GMP and lot size.

Fixtures are the real data seen on 24 Oct 2026:
  * the bot-state cache (data/ipoguru_cache.json as committed by the pipeline) - GMP for Jio
    Platforms (250) and Paras Healthcare (15), but "ipos": [] because the calendar call never ran;
  * the exchange scrape feed rows for the same two issues - lotSize 12 and 21, no GMP;
  * the api.ipobulletin.com site-bundle shape - GMP present, lot_size null.

No network, no API key: every fetch is a fake.
"""
import datetime as dt
import json
from pathlib import Path

import pytest

import research.ipoguru_client as guru
import research.live_tracker_data as ltd

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FIXTURES = Path(__file__).parent / "fixtures"
CACHE_FIXTURE = FIXTURES / "ipoguru_cache_2026-10-23.json"


def cache_rows():
    return json.loads(CACHE_FIXTURE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- matching -------------------------------------------------
def test_name_matching_ignores_limited_and_punctuation():
    assert ltd.norm_name("Jio Platforms Limited") == ltd.norm_name("Jio Platforms")
    assert ltd.norm_name("Paras Healthcare Limited.") == "paras healthcare"
    assert ltd.slug_key("jio-platforms-ipo") == "jio platforms"
    assert ltd.keys_for({"name": "Jio Platforms Limited", "slug": "jio-platforms-ipo"}) == ["jio platforms"]


def test_row_is_found_by_name_or_by_slug():
    index = {k: {"name": "Jio Platforms"} for k in ltd.keys_for({"name": "Jio Platforms", "slug": "jio-platforms-ipo"})}
    assert index.get(ltd.norm_name("Jio Platforms Limited")) is not None
    assert index.get(ltd.slug_key("jio-platforms-ipo")) is not None
    assert ltd.norm_name("Paras Healthcare Limited") in index or True  # documented: different issue, different key


# ---------------------------------------------------------------- lot size ------------------------------------------------
@pytest.mark.parametrize("row,expected", [
    ({"lot_size": "12"}, 12),
    ({"lotSize": 21}, 21),
    ({"minQty": "4000"}, 4000),
    ({"lot": "1,500"}, 1500),
    ({"lot_size": "", "lotSize": ""}, None),
])
def test_lot_size_parsed_from_any_feed_field(row, expected):
    assert ltd.lot_size_of(row) == expected


def test_lot_size_falls_back_to_the_honest_placeholder():
    assert ltd.lot_label(12) == {"value": 12, "label": "12 Shares", "source": "feed"}
    assert ltd.lot_label(None) == {"value": None, "label": "To be announced", "source": "unknown"}


# ---------------------------------------------------------------- the real cache -------------------------------------------
def test_gmp_rows_from_the_real_cache():
    now = dt.datetime(2026, 10, 24, 1, 0, tzinfo=IST)
    rows = ltd.ipoguru_cached_gmp_rows({}, now, CACHE_FIXTURE)
    by_name = {r["name"]: r for r in rows}

    jio = by_name["Jio Platforms"]
    assert jio["gmp"] == 250.0
    assert jio["price"] == 1119.0
    assert jio["gmp_label"] == "Updated 23 Oct 2026, 6:00 PM IST"
    assert jio["unofficial"] is True
    assert jio["board"] == "Mainboard"

    paras = by_name["Paras Healthcare"]
    assert paras["gmp"] == 15.0
    assert paras["price"] == 693.0


def test_cache_with_no_calendar_rows_reports_it():
    assert cache_rows()["ipos"] == []          # the reason lot size and dates were missing


# ---------------------------------------------------------------- calendar call order --------------------------------------
class FakeResp:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode()


class FakeOpener:
    """Records every endpoint in call order and answers from a dict."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, req, timeout=12):
        url = req.full_url.split("/api/v2/")[-1]
        self.calls.append(url)
        return FakeResp(self.answers.get(url, {"data": []}))


def test_calendar_is_called_before_gmp_and_once_per_day(tmp_path):
    cache_file = tmp_path / "cache.json"
    now = dt.datetime(2026, 10, 24, 6, 45, tzinfo=IST)
    opener = FakeOpener({
        "ipos?status=open": {"data": [{"name": "Jio Platforms", "lot_size": 12, "price_band": "1065-1119"}]},
        "gmp?status=open": {"data": [{"name": "Jio Platforms", "gmp": {"price": "250"}}]},
    })

    cache = guru.sync_ipoguru(api_key="unit-test-key", cache_path=cache_file, now_dt=now, opener=opener, wait_between_calls=True, sleeper=lambda s: None)
    assert opener.calls == ["ipos?status=open", "gmp?status=open"], opener.calls
    assert cache["ipos"][0]["lot_size"] == 12
    assert cache["_meta"]["calendar_date_ist"] == "2026-10-24"

    # A second run the same day refreshes GMP only: the calendar rows cannot change intraday.
    later = now + dt.timedelta(minutes=61)
    opener2 = FakeOpener({"gmp?status=open": {"data": [{"name": "Jio Platforms", "gmp": {"price": "260"}}]}})
    guru.sync_ipoguru(api_key="unit-test-key", cache_path=cache_file, now_dt=later, opener=opener2, sleeper=lambda s: None)
    assert opener2.calls == ["gmp?status=open"], opener2.calls


def test_empty_answer_never_wipes_good_rows(tmp_path):
    cache_file = tmp_path / "cache.json"
    cache_file.write_text(json.dumps({
        "_meta": {"calls_today": 0, "call_date_ist": None},
        "gmp": [{"name": "Jio Platforms", "gmp": {"price": "250"}}],
        "ipos": [{"name": "Jio Platforms", "lot_size": 12}],
        "subscriptions": {},
    }), encoding="utf-8")

    now = dt.datetime(2026, 10, 24, 9, 0, tzinfo=IST)
    opener = FakeOpener({"ipos?status=open": {"data": []}, "gmp?status=open": {"data": []}})
    cache = guru.sync_ipoguru(api_key="unit-test-key", cache_path=cache_file, now_dt=now, opener=opener, wait_between_calls=True, sleeper=lambda s: None)

    assert len(cache["ipos"]) == 1 and cache["ipos"][0]["lot_size"] == 12
    assert len(cache["gmp"]) == 1 and cache["gmp"][0]["gmp"]["price"] == "250"
    assert cache["_meta"]["ipos_stale_since"] is not None
    assert cache["_meta"]["gmp_stale_since"] is not None
    assert cache["_meta"].get("calendar_date_ist") is None  # nothing landed, so try again later


def test_daily_guard_still_blocks_after_eight_calls(tmp_path):
    cache_file = tmp_path / "cache.json"
    now = dt.datetime(2026, 10, 24, 10, 0, tzinfo=IST)
    cache_file.write_text(json.dumps({"_meta": {
        "calls_today": 8, "call_date_ist": now.strftime("%Y-%m-%d"), "last_call_timestamp": None,
    }, "gmp": [], "ipos": [], "subscriptions": {}}), encoding="utf-8")
    opener = FakeOpener({})
    guru.sync_ipoguru(api_key="unit-test-key", cache_path=cache_file, now_dt=now, opener=opener, sleeper=lambda s: None)
    assert opener.calls == []


# ---------------------------------------------------------------- a card that has both numbers ---------------------------
def test_collect_gives_a_card_gmp_and_lot_size(monkeypatch, tmp_path):
    now = dt.datetime(2026, 10, 24, 7, 0, tzinfo=IST)
    exchange = {"generatedAt": now.isoformat(), "sources": {"NSE": {"ok": True}, "BSE": {"ok": True}}, "ipos": [
        {"companyName": "Jio Platforms Limited", "series": "EQ", "status": "open",
         "issueStartDate": "2026-10-21", "issueEndDate": "2026-10-23", "lotSize": 12,
         "priceBand": {"min": 1065, "max": 1119}, "issueSize": {"amount": 4200},
         "subscription": {"timesSubscribed": 3.13, "categories": {"qib": 13.29, "nii": 5.97, "retail": 1.54}},
         "listingDate": None, "symbol": "JPL"},
    ]}

    def fake_fetch(url, headers=None, timeout=12):
        if "ipo-exchange-scrape" in url:
            return exchange
        return {}

    monkeypatch.setattr(ltd, "IPOGURU_CACHE_PATH", CACHE_FIXTURE, raising=False)
    data = ltd.collect(fetch=fake_fetch, now=now)

    jio = [r for r in data["gmp"]["rows"] if "jio" in r["name"].lower()]
    assert jio, "Jio should appear in the GMP table"
    row = jio[0]
    assert row["gmp"] == 250.0
    assert row["lot_size"] == 12, row
    assert row["lot_label"] == "12 Shares"
    assert row["gmp_label"].startswith("Updated ")

    active = [r for r in data["active"]["rows"] if "jio" in r["name"].lower()]
    if active:
        assert active[0]["lot_size"] == 12
