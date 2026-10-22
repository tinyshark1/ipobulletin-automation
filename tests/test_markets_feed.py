import datetime
import json
import pytest
from pathlib import Path

from cloud.markets_feed import (
    SYMBOLS,
    IST,
    parse_symbol_meta,
    generate_empty_fallback_feed,
    check_feed_health,
)

def test_rate_limit_constant_safety():
    """Verify rate limit is strictly 2.0s or higher."""
    from cloud import markets_feed
    # Default rate limit parameter must be >= 2.0s
    assert markets_feed.generate_markets_feed.__defaults__[0] >= 2.0


def test_symbols_configuration_integrity():
    """Verify all 7 core assets are defined with explicit honest labels."""
    expected_symbols = ["NIFTY 50", "BANK NIFTY", "SENSEX", "INDIA VIX", "GOLD", "BRENT CRUDE", "USDINR"]
    for sym in expected_symbols:
        assert sym in SYMBOLS
        assert "symbol" in SYMBOLS[sym]
        assert "currency" in SYMBOLS[sym]
        assert "label" in SYMBOLS[sym]

    # Futures labeling must be honest per ORDERS_2026-10-22_1500
    assert "COMEX futures" in SYMBOLS["GOLD"]["label"]
    assert "futures" in SYMBOLS["BRENT CRUDE"]["label"]


def test_parse_symbol_meta_valid_quote():
    now_ist = datetime.datetime.now(IST)
    cfg = SYMBOLS["NIFTY 50"]
    mock_meta = {
        "regularMarketPrice": 22811.35,
        "previousClose": 22888.90,
        "regularMarketChangePercent": -0.34,
        "regularMarketTime": 1792576868,
    }
    parsed = parse_symbol_meta(mock_meta, cfg, "closed", now_ist)
    assert parsed["value"] == 22811.35
    assert parsed["change_pct"] == -0.34
    assert parsed["status"] == "closed"
    assert parsed["currency"] == "INR"
    assert "Yahoo Finance (^NSEI)" in parsed["source"]
    assert "IST" in parsed["as_of"]


def test_parse_symbol_meta_missing_data_safe_fallback():
    now_ist = datetime.datetime.now(IST)
    cfg = SYMBOLS["GOLD"]
    parsed = parse_symbol_meta(None, cfg, "active", now_ist)
    assert parsed["value"] == "—"
    assert parsed["change_pct"] is None
    assert parsed["status"] == "unavailable"
    assert parsed["currency"] == "USD/oz"
    assert "Yahoo Finance (GC=F)" in parsed["source"]
    assert "IST" in parsed["as_of"]


def test_empty_fallback_feed_structure():
    feed = generate_empty_fallback_feed()
    assert feed["source"] == "Yahoo Finance via IPO Bulletin API"
    assert feed["status"] == "degraded"
    assert "updated_at" in feed
    assert "updated_at_ist" in feed
    for sym in SYMBOLS:
        assert sym in feed["indices"]
        assert feed["indices"][sym]["value"] == "—"
        assert feed["indices"][sym]["change_pct"] is None


def test_check_feed_health_healthy(tmp_path):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    feed_path = tmp_path / "markets.json"
    data = {
        "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_ist": "22 Oct 2026, 08:30 IST",
        "source": "Yahoo Finance via IPO Bulletin API",
        "indices": {k: {"value": 100.0, "change_pct": 0.5} for k in SYMBOLS}
    }
    feed_path.write_text(json.dumps(data), encoding="utf-8")

    health = check_feed_health(feed_path, max_age_minutes=30)
    assert health["healthy"] is True
    assert health["status"] == "healthy"
    assert health["available_symbols"] == len(SYMBOLS)
    assert health["missing_symbols"] == 0
    assert health["age_minutes"] < 1.0


def test_check_feed_health_stale(tmp_path):
    stale_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)
    feed_path = tmp_path / "markets.json"
    data = {
        "updated_at": stale_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_ist": "22 Oct 2026, 06:30 IST",
        "source": "Yahoo Finance via IPO Bulletin API",
        "indices": {k: {"value": 100.0, "change_pct": 0.5} for k in SYMBOLS}
    }
    feed_path.write_text(json.dumps(data), encoding="utf-8")

    health = check_feed_health(feed_path, max_age_minutes=30)
    assert health["healthy"] is False
    assert health["status"] == "stale"
    assert health["age_minutes"] >= 115.0


def test_check_feed_health_missing_file(tmp_path):
    missing_path = tmp_path / "non_existent.json"
    health = check_feed_health(missing_path)
    assert health["healthy"] is False
    assert health["status"] == "offline"
    assert health["age_minutes"] is None
