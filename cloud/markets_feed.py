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
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Dict, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
MARKETS_JSON = DATA_DIR / "markets.json"

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

SYMBOLS = {
    "NIFTY 50": {"symbol": "^NSEI", "type": "index", "currency": "INR"},
    "BANK NIFTY": {"symbol": "^NSEBANK", "type": "index", "currency": "INR"},
    "SENSEX": {"symbol": "^BSESN", "type": "index", "currency": "INR"},
    "INDIA VIX": {"symbol": "^INDIAVIX", "type": "volatility", "currency": "pts"},
    "GOLD": {"symbol": "GC=F", "type": "commodity", "currency": "USD/oz"},
    "BRENT CRUDE": {"symbol": "BZ=F", "type": "commodity", "currency": "USD/bbl"},
    "USDINR": {"symbol": "INR=X", "type": "forex", "currency": "INR"},
}

USER_AGENT = "IPO-Bulletin-Markets-Engine/1.0 (+https://ipobulletin.com)"


def fetch_yahoo_quote(symbol: str, timeout: int = 10) -> Optional[Dict[str, Any]]:
    """Fetch single symbol meta from Yahoo Finance."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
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


def generate_markets_feed(rate_limit_sec: float = 2.0) -> Dict[str, Any]:
    """
    Fetch all tracked market symbols sequentially with strict rate-limiting.
    Guarantees max 1 request per rate_limit_sec (default 2.0s).
    """
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_ist = datetime.datetime.now(IST)
    market_status = is_market_open_ist()

    indices_payload: Dict[str, Any] = {}

    for name, cfg in SYMBOLS.items():
        sym = cfg["symbol"]
        meta = fetch_yahoo_quote(sym)

        if meta and meta.get("regularMarketPrice") is not None:
            price = float(meta["regularMarketPrice"])
            prev = meta.get("previousClose") or meta.get("chartPreviousClose") or price
            prev = float(prev) if prev else price
            if cfg["type"] in ("forex", "commodity") and (abs(price - prev) < 1e-6 or prev == 0.0):
                chg_pct = None  # Show '—' for flat/untraded previousClose == price per Claude review
            else:
                chg_pct = round(((price - prev) / prev * 100), 2) if prev else 0.0

            t = meta.get("regularMarketTime")
            dt_str = (
                datetime.datetime.fromtimestamp(t, tz=IST).strftime("%d %b %Y, %H:%M IST")
                if t
                else now_ist.strftime("%d %b %Y, %H:%M IST")
            )

            indices_payload[name] = {
                "value": round(price, 2),
                "change_pct": chg_pct,
                "status": market_status if cfg["type"] == "index" else "active",
                "currency": cfg["currency"],
                "time": t,
                "as_of": dt_str,
                "source": f"Yahoo Finance ({sym})",
            }
        else:
            # Missing or error -> Graceful fallback per Claude specification: "—" plus as-of time
            indices_payload[name] = {
                "value": "—",
                "change_pct": None,
                "status": "unavailable",
                "currency": cfg["currency"],
                "time": None,
                "as_of": now_ist.strftime("%d %b %Y, %H:%M IST"),
                "source": f"Yahoo Finance ({sym})",
            }

        # Enforce rate limit strictly between calls
        time.sleep(rate_limit_sec)

    feed = {
        "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_ist": now_ist.strftime("%d %b %Y, %H:%M IST"),
        "source": "Yahoo Finance via IPO Bulletin API",
        "status": "ok",
        "indices": indices_payload,
    }

    # Save to disk
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MARKETS_JSON.write_text(json.dumps(feed, indent=2), encoding="utf-8")
    print(f"[MARKETS ENGINE] Feed updated successfully with {len(indices_payload)} symbols at {feed['updated_at_ist']}.")
    return feed


class MarketsHTTPHandler(BaseHTTPRequestHandler):
    """Minimal standalone HTTP server for testing /markets on localhost."""

    def do_GET(self):
        if self.path in ("/markets", "/api/v1/markets", "/"):
            if not MARKETS_JSON.exists():
                generate_markets_feed(rate_limit_sec=2.0)
            data = MARKETS_JSON.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "public, max-age=60")
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        else:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"detail":"Not Found"}')


def main():
    parser = argparse.ArgumentParser(description="IPO Bulletin Markets Ticker Feed Generator & Server")
    parser.add_argument("--fetch", action="store_true", help="Fetch fresh live quotes and write data/markets.json")
    parser.add_argument("--serve", type=int, help="Start standalone HTTP server on given port")
    parser.add_argument("--rate-limit", type=float, default=2.0, help="Minimum seconds between upstream requests")
    args = parser.parse_args()

    if args.fetch or not MARKETS_JSON.exists():
        generate_markets_feed(rate_limit_sec=args.rate_limit)

    if args.serve:
        server = HTTPServer(("127.0.0.1", args.serve), MarketsHTTPHandler)
        print(f"[MARKETS SERVER] Serving /markets at http://127.0.0.1:{args.serve}/markets ...")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n[MARKETS SERVER] Stopped.")


if __name__ == "__main__":
    import urllib.parse
    main()
