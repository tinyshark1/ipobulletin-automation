"""
Markets Ticker Feed for IPO Bulletin API (api.ipobulletin.com/markets)
Fetches and aggregates market indices, commodities, and currency benchmarks
upstream from Yahoo Finance, enforcing strict rate-limits (max 1 request per 2 seconds).

Source attribution: 'Yahoo Finance via IPO Bulletin API'.
All missing/unconfirmed values default to '—' with timestamp. Zero hard-coded values.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
MARKETS_JSON = DATA_DIR / "markets.json"

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

SYMBOLS = {
    "NIFTY 50": {"symbol": "^NSEI", "type": "index", "currency": "INR", "label": "NIFTY 50"},
    "BANK NIFTY": {"symbol": "^NSEBANK", "type": "index", "currency": "INR", "label": "BANK NIFTY"},
    "SENSEX": {"symbol": "^BSESN", "type": "index", "currency": "INR", "label": "SENSEX"},
    "INDIA VIX": {"symbol": "^INDIAVIX", "type": "volatility", "currency": "pts", "label": "INDIA VIX"},
    "GOLD": {"symbol": "GC=F", "type": "commodity", "currency": "USD/oz", "label": "Gold (COMEX futures, USD/oz)"},
    "BRENT CRUDE": {"symbol": "BZ=F", "type": "commodity", "currency": "USD/bbl", "label": "Brent (futures, USD/bbl)"},
    "USDINR": {"symbol": "INR=X", "type": "forex", "currency": "INR", "label": "USD / INR"},
}

USER_AGENT = "IPO-Bulletin-Markets-Engine/1.0 (+https://ipobulletin.com)"


def fetch_yahoo_quote(symbol: str, timeout: int = 10) -> Optional[Dict[str, Any]]:
    """Fetch single symbol meta from Yahoo Finance."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            body = json.loads(resp.read().decode("utf-8"))
            result = body.get("chart", {}).get("result", [])
            if not result:
                return None
            meta = result[0].get("meta", {})
            return meta
    except Exception as exc:
        print(f"[MARKETS ENGINE] Upstream fetch error for {symbol}: {exc}", file=sys.stderr)
        return None


def is_market_open_ist() -> str:
    """Return 'open' or 'closed' for Indian equity markets (09:15-15:30 IST Mon-Fri)."""
    now = datetime.datetime.now(IST)
    if now.weekday() >= 5:  # Saturday or Sunday
        return "closed"
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    if market_open <= now <= market_close:
        return "open"
    return "closed"


def generate_empty_fallback_feed() -> Dict[str, Any]:
    """Generates an honest fallback feed where all values default to '—' with real timestamps."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_ist = datetime.datetime.now(IST)
    dt_str = now_ist.strftime("%d %b %Y, %H:%M IST")

    indices_payload: Dict[str, Any] = {}
    for name, cfg in SYMBOLS.items():
        indices_payload[name] = {
            "value": "—",
            "change_pct": None,
            "status": "unavailable",
            "currency": cfg["currency"],
            "label": cfg["label"],
            "time": None,
            "as_of": dt_str,
            "source": f"Yahoo Finance ({cfg['symbol']})",
        }

    return {
        "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_ist": dt_str,
        "source": "Yahoo Finance via IPO Bulletin API",
        "status": "degraded",
        "indices": indices_payload,
    }


def parse_symbol_meta(meta: Optional[Dict[str, Any]], cfg: Dict[str, Any], market_status: str, now_ist: datetime.datetime) -> Dict[str, Any]:
    """Parses raw Yahoo meta into the standardized feed dictionary."""
    sym = cfg["symbol"]
    if meta and meta.get("regularMarketPrice") is not None:
        price = float(meta["regularMarketPrice"])
        prev = meta.get("previousClose") or meta.get("chartPreviousClose") or price
        prev = float(prev) if prev else price
        
        # Prefer upstream regularMarketChangePercent if present, otherwise compute
        upstream_pct = meta.get("regularMarketChangePercent")
        if upstream_pct is not None:
            chg_pct = round(float(upstream_pct), 2)
        else:
            chg_pct = round(((price - prev) / prev * 100), 2) if prev else 0.0

        t = meta.get("regularMarketTime")
        dt_str = (
            datetime.datetime.fromtimestamp(t, tz=IST).strftime("%d %b %Y, %H:%M IST")
            if t
            else now_ist.strftime("%d %b %Y, %H:%M IST")
        )

        return {
            "value": round(price, 2),
            "change_pct": chg_pct,
            "status": market_status if cfg["type"] == "index" else "active",
            "currency": cfg["currency"],
            "label": cfg["label"],
            "time": t,
            "as_of": dt_str,
            "source": f"Yahoo Finance ({sym})",
        }
    else:
        # Safe fallback: honest '—' with timestamp
        return {
            "value": "—",
            "change_pct": None,
            "status": "unavailable",
            "currency": cfg["currency"],
            "label": cfg["label"],
            "time": None,
            "as_of": now_ist.strftime("%d %b %Y, %H:%M IST"),
            "source": f"Yahoo Finance ({sym})",
        }


def generate_markets_feed(rate_limit_sec: float = 2.0) -> Dict[str, Any]:
    """
    Fetch all tracked market symbols sequentially with strict rate-limiting.
    Guarantees max 1 request per rate_limit_sec (default 2.0s).
    """
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_ist = datetime.datetime.now(IST)
    market_status = is_market_open_ist()

    indices_payload: Dict[str, Any] = {}
    missing_count = 0

    for name, cfg in SYMBOLS.items():
        meta = fetch_yahoo_quote(cfg["symbol"])
        parsed = parse_symbol_meta(meta, cfg, market_status, now_ist)
        indices_payload[name] = parsed
        if parsed["value"] == "—":
            missing_count += 1

        # Enforce rate limit strictly between calls
        time.sleep(rate_limit_sec)

    status_str = "ok" if missing_count == 0 else ("degraded" if missing_count < len(SYMBOLS) else "unavailable")

    feed = {
        "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_ist": now_ist.strftime("%d %b %Y, %H:%M IST"),
        "source": "Yahoo Finance via IPO Bulletin API",
        "status": status_str,
        "indices": indices_payload,
    }

    # Save to disk
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MARKETS_JSON.write_text(json.dumps(feed, indent=2), encoding="utf-8")
    print(f"[MARKETS ENGINE] Feed updated ({status_str}) with {len(indices_payload)} symbols at {feed['updated_at_ist']}.")
    return feed


def check_feed_health(feed_path: Path = MARKETS_JSON, max_age_minutes: int = 30) -> Dict[str, Any]:
    """
    Inspects feed health: verifies file presence, valid JSON structure,
    timestamp freshness, and symbol availability.
    """
    if not feed_path.exists():
        return {
            "status": "offline",
            "healthy": False,
            "reason": f"Feed file not found at {feed_path}",
            "age_minutes": None,
            "available_symbols": 0,
            "missing_symbols": len(SYMBOLS),
        }

    try:
        data = json.loads(feed_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "status": "offline",
            "healthy": False,
            "reason": f"Malformed JSON in feed file: {exc}",
            "age_minutes": None,
            "available_symbols": 0,
            "missing_symbols": len(SYMBOLS),
        }

    updated_at_str = data.get("updated_at")
    if not updated_at_str:
        return {
            "status": "offline",
            "healthy": False,
            "reason": "Missing 'updated_at' timestamp",
            "age_minutes": None,
            "available_symbols": 0,
            "missing_symbols": len(SYMBOLS),
        }

    try:
        updated_dt = datetime.datetime.fromisoformat(updated_at_str.replace("Z", "+00:00"))
        now_dt = datetime.datetime.now(datetime.timezone.utc)
        age_sec = (now_dt - updated_dt).total_seconds()
        age_min = max(0.0, round(age_sec / 60.0, 1))
    except Exception as exc:
        return {
            "status": "offline",
            "healthy": False,
            "reason": f"Cannot parse timestamp {updated_at_str}: {exc}",
            "age_minutes": None,
            "available_symbols": 0,
            "missing_symbols": len(SYMBOLS),
        }

    indices = data.get("indices", {})
    available = [k for k, v in indices.items() if v.get("value") not in (None, "—")]
    missing = [k for k in SYMBOLS if k not in available]

    is_stale = age_min > max_age_minutes
    if len(available) == 0:
        overall_status = "unavailable"
    elif is_stale or len(missing) > 0:
        overall_status = "degraded" if not is_stale else "stale"
    else:
        overall_status = "healthy"

    return {
        "status": overall_status,
        "healthy": overall_status == "healthy",
        "age_minutes": age_min,
        "max_age_minutes_threshold": max_age_minutes,
        "updated_at": updated_at_str,
        "updated_at_ist": data.get("updated_at_ist"),
        "available_symbols": len(available),
        "missing_symbols": len(missing),
        "available_list": available,
        "missing_list": missing,
        "source": data.get("source", "Unknown"),
    }


class MarketsHTTPHandler(BaseHTTPRequestHandler):
    """Minimal standalone HTTP server for testing /markets and /health on localhost."""

    def do_GET(self):
        if self.path in ("/markets", "/api/v1/markets", "/"):
            if not MARKETS_JSON.exists():
                feed = generate_empty_fallback_feed()
                data = json.dumps(feed, indent=2).encode("utf-8")
            else:
                data = MARKETS_JSON.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "public, max-age=60")
            self.end_headers()
            self.wfile.write(data)
        elif self.path in ("/health", "/api/v1/health"):
            health = check_feed_health()
            code = 200 if health["healthy"] else (503 if health["status"] == "offline" else 200)
            data = json.dumps(health, indent=2).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"detail":"Not Found"}')


def main():
    parser = argparse.ArgumentParser(description="IPO Bulletin Markets Ticker Feed Generator & Server")
    parser.add_argument("--fetch", action="store_true", help="Fetch fresh live quotes and write data/markets.json")
    parser.add_argument("--serve", type=int, help="Start standalone HTTP server on given port")
    parser.add_argument("--check-health", action="store_true", help="Perform feed health and staleness check")
    parser.add_argument("--rate-limit", type=float, default=2.0, help="Minimum seconds between upstream requests")
    args = parser.parse_args()

    if args.check_health:
        health = check_feed_health()
        print(json.dumps(health, indent=2))
        sys.exit(0 if health["healthy"] else 1)

    if args.fetch or not MARKETS_JSON.exists():
        generate_markets_feed(rate_limit_sec=args.rate_limit)

    if args.serve:
        server = HTTPServer(("127.0.0.1", args.serve), MarketsHTTPHandler)
        print(f"[MARKETS SERVER] Serving /markets and /health at http://127.0.0.1:{args.serve} ...")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n[MARKETS SERVER] Stopped.")


if __name__ == "__main__":
    main()
