"""
Unit tests for IPO Guru v2 API integration, rate limiter, daily budget guard, and cache management.
"""
import datetime as dt
import json
import urllib.error
from pathlib import Path
import pytest

import research.ipoguru_client as IG

IST = IG.IST
D_TODAY = dt.datetime(2026, 10, 15, 10, 0, 0, tzinfo=IST)
D_YESTERDAY = dt.datetime(2026, 10, 14, 10, 0, 0, tzinfo=IST)
SECRET_KEY = "ipoguru_secret_xyz123456_do_not_leak"


def test_empty_cache_initialization(tmp_path):
    cache_file = tmp_path / "ipoguru_cache.json"
    cache = IG.load_cache(cache_file)
    assert cache["_meta"]["calls_today"] == 0
    assert cache["_meta"]["daily_limit"] == 8
    assert cache["_meta"]["min_gap_seconds"] == 60
    assert "https://www.ipoguru.in/" in cache["_meta"]["attribution_url"]
    assert cache["gmp"] == []
    assert cache["ipos"] == []
    assert cache["subscriptions"] == {}


def test_daily_counter_enforces_max_8_calls(tmp_path):
    cache = IG.empty_cache()
    cache["_meta"]["call_date_ist"] = "2026-10-15"
    cache["_meta"]["calls_today"] = 7
    cache["_meta"]["last_call_timestamp"] = (D_TODAY - dt.timedelta(seconds=120)).isoformat()

    # 7 calls today: Allowed
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is True
    assert reason == "OK"

    # Record 8th call
    IG.record_call(cache, now_dt=D_TODAY)
    assert cache["_meta"]["calls_today"] == 8

    # 8 calls today: Refused
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is False
    assert "Daily limit reached" in reason

    # 9 calls today: Refused
    cache["_meta"]["calls_today"] = 9
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is False
    assert "Daily limit reached" in reason


def test_rate_limit_guard_enforces_60_second_gap(tmp_path):
    cache = IG.empty_cache()
    cache["_meta"]["call_date_ist"] = "2026-10-15"
    cache["_meta"]["calls_today"] = 2

    # Last call was 30 seconds ago
    cache["_meta"]["last_call_timestamp"] = (D_TODAY - dt.timedelta(seconds=30)).isoformat()
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is False
    assert "Rate limit guard" in reason

    # Last call was 65 seconds ago
    cache["_meta"]["last_call_timestamp"] = (D_TODAY - dt.timedelta(seconds=65)).isoformat()
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is True
    assert reason == "OK"


def test_midnight_ist_counter_reset(tmp_path):
    cache = IG.empty_cache()
    cache["_meta"]["call_date_ist"] = "2026-10-14"  # Yesterday
    cache["_meta"]["calls_today"] = 8               # Limit was reached yesterday
    cache["_meta"]["last_call_timestamp"] = D_YESTERDAY.isoformat()

    # On today's date, counter resets to 0 and allows call
    allowed, reason = IG.can_call_api(cache, now_dt=D_TODAY)
    assert allowed is True
    assert cache["_meta"]["calls_today"] == 0
    assert cache["_meta"]["call_date_ist"] == "2026-10-15"


def test_missing_api_key_graceful_fallback(tmp_path, capsys):
    cache_file = tmp_path / "cache.json"
    cache = IG.empty_cache()
    cache["gmp"] = [{"slug": "existing-ipo", "name": "Existing IPO", "gmp": {"price": "50"}}]
    IG.save_cache(cache, cache_file)

    # Calling sync without key must not throw and should retain existing cache
    res = IG.sync_ipoguru(api_key="", cache_path=cache_file, now_dt=D_TODAY)
    out = capsys.readouterr().out
    assert "Secret IPOGURU_API_KEY is unset" in out
    assert len(res["gmp"]) == 1
    assert res["gmp"][0]["slug"] == "existing-ipo"


def test_api_key_never_leaked_in_logs_on_http_error(capsys):
    # Mock opener that raises HTTP 401
    def mock_opener_401(req, timeout=12):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

    res = IG.http_get_ipoguru("gmp", SECRET_KEY, opener=mock_opener_401)
    assert res is None
    out = capsys.readouterr().out
    assert SECRET_KEY not in out
    assert "HTTP 401 Authentication Error" in out


def test_api_failure_preserves_existing_cache(tmp_path, capsys):
    cache_file = tmp_path / "cache.json"
    cache = IG.empty_cache()
    cache["gmp"] = [{"slug": "preserved-ipo", "name": "Preserved IPO"}]
    IG.save_cache(cache, cache_file)

    def mock_failing_opener(req, timeout=12):
        raise urllib.error.HTTPError(req.full_url, 500, "Server Error", {}, None)

    res = IG.sync_ipoguru(api_key=SECRET_KEY, cache_path=cache_file, now_dt=D_TODAY, opener=mock_failing_opener)
    out = capsys.readouterr().out
    assert SECRET_KEY not in out
    assert len(res["gmp"]) == 1
    assert res["gmp"][0]["slug"] == "preserved-ipo"
    # Calls counter should not increment on failed requests
    assert res["_meta"]["calls_today"] == 0


def test_sync_updates_cache_and_increments_counter(tmp_path):
    cache_file = tmp_path / "cache.json"
    cache = IG.empty_cache()
    IG.save_cache(cache, cache_file)

    sample_gmp = {"data": [{"slug": "alpha-tech", "name": "Alpha Tech", "gmp": {"price": "35"}}]}
    sample_ipos = {"data": [{"slug": "alpha-tech", "name": "Alpha Tech", "price_band": {"min": 100, "max": 110}}]}

    def mock_successful_opener(req, timeout=12):
        if "gmp" in req.full_url:
            return sample_gmp
        if "ipos" in req.full_url:
            return sample_ipos
        return {}

    # Initial sync: calls GMP (gap allows both if timed or sequential mock)
    # Simulate first call at T=0
    t0 = D_TODAY
    # 2.0.0 (N8): the day's first run fetches the calendar before the GMP. This test is about the
    # GMP-only refresh, so mark today's calendar as already fetched.
    seeded = IG.load_cache(cache_file)
    seeded["_meta"]["calendar_date_ist"] = t0.strftime("%Y-%m-%d")
    IG.save_cache(seeded, cache_file)
    res = IG.sync_ipoguru(api_key=SECRET_KEY, cache_path=cache_file, now_dt=t0, opener=mock_successful_opener)
    # The GMP call succeeds and records the call
    assert len(res["gmp"]) == 1
    assert res["gmp"][0]["slug"] == "alpha-tech"
    assert res["_meta"]["calls_today"] >= 1


def test_detail_slug_limit_max_3(tmp_path):
    cache_file = tmp_path / "cache.json"
    cache = IG.empty_cache()
    IG.save_cache(cache, cache_file)

    calls = []
    def mock_opener(req, timeout=12):
        calls.append(req.full_url)
        return {"data": {"details": "ok"}}

    # Even if 5 slugs passed, client limits detail slugs to at most 3
    slugs = ["ipo1", "ipo2", "ipo3", "ipo4", "ipo5"]
    res = IG.sync_ipoguru(
        api_key=SECRET_KEY,
        cache_path=cache_file,
        detail_slugs=slugs,
        now_dt=D_TODAY,
        opener=mock_opener
    )
    # Check that detail calls did not exceed 3
    detail_calls = [c for c in calls if "ipos/ipo" in c]
    assert len(detail_calls) <= 3


def test_read_helpers(tmp_path):
    cache_file = tmp_path / "cache.json"
    cache = IG.empty_cache()
    cache["gmp"] = [{"slug": "test-gmp", "price": 25}]
    cache["ipos"] = [{"slug": "test-ipo", "name": "Test IPO"}]
    cache["subscriptions"] = {"test-ipo": {"retail": 3.5}}
    IG.save_cache(cache, cache_file)

    assert len(IG.get_cached_gmp(cache_file)) == 1
    assert len(IG.get_cached_ipos(cache_file)) == 1
    assert "test-ipo" in IG.get_cached_subscriptions(cache_file)


def test_live_tracker_incorporates_ipoguru_cache(tmp_path, monkeypatch):
    import research.live_tracker_data as LT
    cache_file = tmp_path / "ipoguru_cache.json"
    cache = IG.empty_cache()
    cache["_meta"]["updated_at"] = "2026-10-15T08:30:00+05:30"
    cache["gmp"] = [
        {
            "slug": "guru-sample-ipo",
            "name": "Guru Sample Limited",
            "type": "Mainboard",
            "price": 250.0,
            "close_date": "2026-10-16",
            "gmp": {"price": 45.0, "estimated_listing_price": 295.0}
        }
    ]
    IG.save_cache(cache, cache_file)

    monkeypatch.setattr(IG, "DEFAULT_CACHE_PATH", cache_file)
    boards = {"guru sample limited": "Mainboard"}
    rows = LT.ipoguru_cached_gmp_rows(boards, D_TODAY, cache_path=cache_file)
    assert len(rows) == 1
    assert rows[0]["name"] == "Guru Sample Limited"
    assert rows[0]["board"] == "Mainboard"
    assert rows[0]["gmp"] == 45.0
    assert rows[0]["source"] == "IPO Guru"
