#!/usr/bin/env python3
"""Push data/ipoguru_cache.json to the site's ipob-data bridge.

    WORDPRESS_URL, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD   (already set for the mailer)
    python tools/push_ipo_data.py [--dry-run] [--cache data/ipoguru_cache.json]

Never prints a secret, never sends HTML: the bridge stores plain scalars only.
Exit codes: 0 sent (or nothing to send), 1 failure, 2 configuration missing.
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE = DATA_DIR / "ipoguru_cache.json"
LISTED_REG_PATH = DATA_DIR / "listed_register.json"
EXCHANGE_LINKS_PATH = DATA_DIR / "exchange_links.json"

ENDPOINT = "/wp-json/ipob/v1/ipo-data"
MAX_ROWS = 400


def _num(value):
    try:
        if value in (None, "", "-"):
            return None
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _clean_name(s: str) -> str:
    s = re.sub(r"\b(limited|ltd|ipo|private|pvt|the|sme|of|and|in|india)\b", " ", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", "", s).strip()


def _parse_date(v: Any) -> Optional[_dt.date]:
    if not v or not isinstance(v, str):
        return None
    s = v.strip()[:10]
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d/%m/%Y"):
        try:
            return _dt.datetime.strptime(s, fmt).date()
        except Exception:
            continue
    return None


def _add_business_days(start_date: _dt.date, n: int) -> _dt.date:
    cur = start_date
    added = 0
    while added < n:
        cur += _dt.timedelta(days=1)
        if cur.weekday() < 5:  # Monday to Friday
            added += 1
    return cur


def _extract_issue_price(price_band: Any, raw_issue_price: Any) -> Optional[float]:
    if raw_issue_price not in (None, "", "-"):
        p = _num(raw_issue_price)
        if p and p > 0:
            return p
    if price_band not in (None, "", "-"):
        nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", str(price_band))]
        if nums:
            return max(nums)
    return None


_REGISTER_CACHE: Optional[dict] = None
_EXCHANGE_CACHE: Optional[dict] = None


def load_enrichment_data():
    global _REGISTER_CACHE, _EXCHANGE_CACHE
    if _REGISTER_CACHE is not None and _EXCHANGE_CACHE is not None:
        return _REGISTER_CACHE, _EXCHANGE_CACHE

    reg_by_name = {}
    if LISTED_REG_PATH.exists():
        try:
            data = json.loads(LISTED_REG_PATH.read_text(encoding="utf-8"))
            for c in data.get("companies", []):
                cn = _clean_name(c.get("name", ""))
                if cn and cn not in reg_by_name:
                    reg_by_name[cn] = c
                sym = (c.get("symbol") or "").upper()
                if sym and sym not in reg_by_name:
                    reg_by_name[sym] = c
        except Exception:
            pass

    ex_links = {}
    if EXCHANGE_LINKS_PATH.exists():
        try:
            ex_links = json.loads(EXCHANGE_LINKS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    _REGISTER_CACHE, _EXCHANGE_CACHE = reg_by_name, ex_links
    return _REGISTER_CACHE, _EXCHANGE_CACHE


def find_enrichment(name: str, slug: str, reg_by_name: dict, ex_links: dict) -> tuple[Optional[dict], Optional[dict]]:
    cn = _clean_name(name)
    cslug = _clean_name(slug.replace("-", " ").replace("_", " "))

    ex_hit = None
    for k, v in ex_links.items():
        kv = _clean_name(k)
        vn = _clean_name(v.get("name", ""))
        if kv in (cn, cslug) or vn in (cn, cslug) or (len(cn) > 5 and cn in kv) or (len(kv) > 5 and kv in cn):
            ex_hit = v
            break

    reg_hit = reg_by_name.get(cn) or reg_by_name.get(cslug)
    if not reg_hit and len(cn) > 5:
        for k, v in reg_by_name.items():
            if len(k) > 5 and (cn in k or k in cn):
                reg_hit = v
                break

    return reg_hit, ex_hit


def _gmp_row(row: dict) -> dict:
    gmp = row.get("gmp") if isinstance(row.get("gmp"), dict) else {}
    name = row.get("name") or ""
    slug = row.get("slug") or ""
    board = row.get("board") or row.get("type") or ""
    if board.lower() in ("sme", "emerge"):
        board = "SME"
    elif board.lower() in ("mainboard", "main", "eq"):
        board = "Mainboard"

    reg_by_name, ex_links = load_enrichment_data()
    reg_hit, ex_hit = find_enrichment(name, slug, reg_by_name, ex_links)

    open_d = _parse_date(row.get("open_date"))
    close_d = _parse_date(row.get("close_date"))
    allot_d = _parse_date(row.get("allotment_date"))
    list_d = _parse_date(row.get("listing_date"))

    if ex_hit and ex_hit.get("dates"):
        ex_dates = [_parse_date(d) for d in ex_hit["dates"] if _parse_date(d)]
        if len(ex_dates) >= 1 and not open_d:
            open_d = ex_dates[0]
        if len(ex_dates) >= 2 and not close_d:
            close_d = ex_dates[1]
        if len(ex_dates) >= 3 and not list_d:
            list_d = ex_dates[2]

    if reg_hit and reg_hit.get("listed") and not list_d:
        list_d = _parse_date(reg_hit["listed"])

    # T+1 / T+3 calendar logic: calculated dates must NEVER be sent as real dates.
    # Store them in expected fields so templates can label them "Expected".
    allot_expected = None
    list_expected = None
    if close_d:
        if not allot_d:
            allot_expected = _add_business_days(close_d, 1)
        if not list_d:
            list_expected = _add_business_days(close_d, 3)

    exchange = row.get("exchange") or ""
    if not exchange:
        if ex_hit:
            has_nse = bool(ex_hit.get("nse"))
            has_bse = bool(ex_hit.get("bse"))
            if has_nse and has_bse:
                exchange = "NSE / BSE"
            elif has_nse:
                exchange = "NSE"
            elif has_bse:
                exchange = "BSE"
        elif reg_hit:
            exchange = reg_hit.get("exchange", "")

    issue_price = _extract_issue_price(row.get("price_band"), row.get("issue_price"))
    listing_open = _num(row.get("listing_open"))
    listing_close = _num(row.get("listing_close") or row.get("listing_price"))
    listing_gain_pct = _num(row.get("listing_gain_pct") or row.get("gain_pct"))
    if listing_gain_pct is None and listing_close is not None and issue_price and issue_price > 0:
        listing_gain_pct = round(((listing_close - issue_price) / issue_price) * 100.0, 2)

    lot_size = int(_num(row.get("lot_size") or row.get("lotSize") or row.get("minQty") or row.get("min_qty") or row.get("lot")) or 0)
    issue_size = row.get("issue_size") or row.get("issueSize") or ""

    return {
        "name": name,
        "slug": slug,
        "board": board,
        "status": row.get("status") or "",
        "price_band": row.get("price_band") or "",
        "issue_size": issue_size,
        "lot_size": lot_size,
        "open_date": open_d.isoformat() if open_d else (row.get("open_date") or ""),
        "close_date": close_d.isoformat() if close_d else (row.get("close_date") or ""),
        "allotment_date": allot_d.isoformat() if allot_d else (row.get("allotment_date") or ""),
        "allotment_date_expected": allot_expected.isoformat() if allot_expected else (row.get("allotment_date_expected") or ""),
        "listing_date": list_d.isoformat() if list_d else (row.get("listing_date") or ""),
        "listing_date_expected": list_expected.isoformat() if list_expected else (row.get("listing_date_expected") or ""),
        "issue_price": issue_price,
        "listing_open": listing_open,
        "listing_close": listing_close,
        "listing_gain_pct": listing_gain_pct,
        "exchange": exchange,
        "gmp": _num(gmp.get("price")),
        "gmp_percent": _num(gmp.get("percentage")),
        "gmp_updated": gmp.get("updated_at_label") or "",
        "subscription": _num(row.get("subscription")),
    }


def _ipo_row(row: dict) -> dict:
    out = _gmp_row(row)
    out["gmp"] = None
    out["gmp_percent"] = None
    out["gmp_updated"] = ""
    return out


def build_payload(cache: dict) -> dict:
    gmp = [_gmp_row(r) for r in (cache.get("gmp") or []) if isinstance(r, dict)]
    ipos = [_ipo_row(r) for r in (cache.get("ipos") or []) if isinstance(r, dict)]
    subs = {}
    for slug, row in (cache.get("subscriptions") or {}).items():
        if isinstance(row, dict):
            subs[str(slug)] = {"name": row.get("name") or "", "slug": str(slug),
                               "subscription": _num(row.get("times_subscribed") or row.get("subscription"))}
    payload = {"gmp": gmp[:MAX_ROWS], "ipos": ipos[:MAX_ROWS], "subscriptions": subs}
    payload = {k: v for k, v in payload.items() if v}
    return payload


def post_payload(payload: dict, url: str, user: str, app_password: str, timeout: int = 30) -> tuple[int, str]:
    token = base64.b64encode(f"{user}:{app_password}".encode()).decode()
    req = urllib.request.Request(
        url.rstrip("/") + ENDPOINT,
        data=json.dumps(payload).encode(),
        headers={"Authorization": "Basic " + token, "Content-Type": "application/json",
                 "Accept": "application/json", "User-Agent": "IPO-Bulletin-Data/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # never echo the request (it carries the password)
        return 0, type(e).__name__


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Push the IPO Guru cache to the site.")
    ap.add_argument("--dry-run", action="store_true", help="print counts only, send nothing")
    ap.add_argument("--cache", default=str(CACHE))
    args = ap.parse_args(argv)

    cache_path = Path(args.cache)
    if not cache_path.exists():
        print(f"[IPO DATA] no cache at {cache_path.name}; nothing to send")
        return 0
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[IPO DATA] cache is not valid JSON ({type(e).__name__}); nothing sent")
        return 1

    payload = build_payload(cache)
    if not payload:
        print("[IPO DATA] cache has no gmp or ipos rows; nothing sent")
        return 0
    print(f"[IPO DATA] payload: {len(payload.get('gmp', []))} gmp rows, {len(payload.get('ipos', []))} ipo rows, "
          f"{len(payload.get('subscriptions', {}))} subscriptions")
    if args.dry_run:
        return 0

    url, user, password = os.getenv("WORDPRESS_URL"), os.getenv("WORDPRESS_USERNAME"), os.getenv("WORDPRESS_APP_PASSWORD")
    if not (url and user and password):
        print("[IPO DATA] WORDPRESS_URL / WORDPRESS_USERNAME / WORDPRESS_APP_PASSWORD must be set; nothing sent")
        return 2

    status, body = post_payload(payload, url, user, password)
    if status == 200:
        print(f"[IPO DATA] accepted: {body[:200]}")
        return 0
    print(f"[IPO DATA] rejected with HTTP {status}: {body[:200]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
