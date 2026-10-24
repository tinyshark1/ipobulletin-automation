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
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "data" / "ipoguru_cache.json"
ENDPOINT = "/wp-json/ipob/v1/ipo-data"
MAX_ROWS = 400


def _num(value):
    try:
        if value in (None, "", "-"):
            return None
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _gmp_row(row: dict) -> dict:
    gmp = row.get("gmp") if isinstance(row.get("gmp"), dict) else {}
    return {
        "name": row.get("name") or "",
        "slug": row.get("slug") or "",
        "board": row.get("type") or row.get("board") or "",
        "status": row.get("status") or "",
        "price_band": row.get("price_band") or "",
        "issue_size": row.get("issue_size") or "",
        "lot_size": int(_num(row.get("lot_size") or row.get("lotSize") or row.get("minQty")) or 0),
        "open_date": row.get("open_date") or "",
        "close_date": row.get("close_date") or "",
        "allotment_date": row.get("allotment_date") or "",
        "listing_date": row.get("listing_date") or "",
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
    # Part 0b: never send "" / 0 placeholders - they let one source mask another downstream.
    for bucket in ("gmp", "ipos"):
        for row in payload.get(bucket, []):
            for key in list(row):
                if row[key] in ("", 0, "0", None) and key != "gmp":
                    del row[key]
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
