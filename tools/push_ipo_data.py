#!/usr/bin/env python3
"""Push IPO Bulletin data to the site's ipob-data bridge.

Uses the IPO Bulletin API (https://api.ipobulletin.com) as the primary data source,
merging with IPOGuru cache (data/ipoguru_cache.json) as fallback/gap-filler.

Design:
    Source priority per field:
        1) IPO Bulletin API
        2) IPOGuru cache
    Never overwrite a non-empty value with an empty one.
    Record provenance per row:
        "source": "api" | "ipoguru" | "merged"
        "sources_n": number of GMP sources from API
    Top-level payload adds:
        "track_record": { "ipos_measured", "within_5_pct", "within_10_pct", "within_10_count" }
        "source_note": "api" | "merged" | "fallback"
        "generated_at": ISO timestamp

Usage:
    WORDPRESS_URL, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD
    python tools/push_ipo_data.py [--dry-run] [--cache data/ipoguru_cache.json]

Exit codes:
    0 sent (or nothing to send / dry-run)
    1 failure
    2 configuration missing
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone, timedelta
import json
import logging
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Client import
try:
    from tools import ipob_api_client
except ImportError:
    import ipob_api_client

logger = logging.getLogger("push_ipo_data")

CACHE = Path(__file__).resolve().parent.parent / "data" / "ipoguru_cache.json"
EXCLUSIONS_FILE = Path(__file__).resolve().parent.parent / "n25" / "exclusions.json"
REJECTED_ROWS_FILE = Path(__file__).resolve().parent.parent / "n26" / "REJECTED_ROWS.md"
ENDPOINT = "/wp-json/ipob/v1/ipo-data"
MAX_ROWS = 400

STATUS_SUFFIX_RE = re.compile(r"\s+(?:Closed|Open|Upcoming)$", re.IGNORECASE)
STOPWORDS_RE = re.compile(r"\b(?:limited|ltd|ipo|private|pvt|india|sme|the)\b", re.IGNORECASE)
CURRENCY_SYMBOLS = set("₹$€£¥\u20b9\u0024\u20ac\u00a3\u00a5")
TEST_NAME_PATTERNS = re.compile(r"\b(?:safezone|dummy|test\s*company)\b", re.IGNORECASE)


def is_valid_company_name(name: str) -> Tuple[bool, str]:
    """Validate company name against junk rules.
    
    Rules:
      - must contain at least 3 letters
      - must not start with a currency symbol or digit-only
      - must not be a synthetic test fixture name (e.g. Safezone)
    """
    if not name or not name.strip():
        return False, "empty name"
    s = name.strip()
    if s[0] in CURRENCY_SYMBOLS:
        return False, "starts with currency symbol"
    letters = re.findall(r"[A-Za-z]", s)
    if len(letters) < 3:
        return False, f"fewer than 3 letters ({len(letters)} found)"
    # Pure numbers and punctuation
    if not re.search(r"[A-Za-z]", s):
        return False, "no letters in name"
    if TEST_NAME_PATTERNS.search(s):
        return False, "synthetic test name pattern"
    return True, ""


def write_rejected_rows_log(rejects: List[dict], path: Optional[Path] = None) -> None:
    """Record rejected rows into Markdown table with source id."""
    p = path or REJECTED_ROWS_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# N26 Rejected Rows Log",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "| Source ID | Bucket | Raw Name | Reason |",
        "| :--- | :--- | :--- | :--- |",
    ]
    seen = set()
    for r in rejects:
        sig = (r.get("id"), r.get("name"), r.get("reason"))
        if sig in seen:
            continue
        seen.add(sig)
        row_id = str(r.get("id") if r.get("id") is not None else "-")
        raw_name = str(r.get("name", "")).replace("|", "\\|")
        reason = str(r.get("reason", ""))
        bucket = str(r.get("bucket", ""))
        lines.append(f"| {row_id} | {bucket} | `{raw_name}` | {reason} |")
    lines.append("")
    p.write_text("\n".join(lines), encoding="utf-8")


def _num(value: Any) -> Optional[float]:
    try:
        if value in (None, "", "-"):
            return None
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def clean_company_name(name: str) -> str:
    """Strip stray status suffixes (Closed/Open/Upcoming) from company name."""
    if not name:
        return ""
    cleaned = STATUS_SUFFIX_RE.sub("", name.strip()).strip()
    return cleaned


def company_match_key(name: str) -> str:
    """Normalize name for deduplication and matching across sources."""
    s = clean_company_name(name).lower()
    s = STOPWORDS_RE.sub(" ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def get_ist_today() -> str:
    """Return today's date in IST (UTC+5:30) as YYYY-MM-DD."""
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    return ist_now.strftime("%Y-%m-%d")


def derive_status(
    open_date: Optional[str],
    close_date: Optional[str],
    listing_date: Optional[str],
    today_ist: Optional[str] = None,
) -> str:
    """Derive status from dates in IST.
    
    Status precedence:
        listed: listing_date <= today_ist
        closed: close_date < today_ist (and not listed)
        open: open_date <= today_ist <= close_date
        upcoming: today_ist < open_date
    """
    if not today_ist:
        today_ist = get_ist_today()

    op = str(open_date).strip() if open_date else ""
    cl = str(close_date).strip() if close_date else ""
    ls = str(listing_date).strip() if listing_date else ""

    if ls and ls <= today_ist:
        return "listed"
    if cl and cl < today_ist:
        return "closed"
    if op and cl and op <= today_ist <= cl:
        return "open"
    if op and today_ist < op:
        return "upcoming"
    if op and op <= today_ist:
        return "open"
    return "upcoming"


def format_price_band(low: Any, high: Any) -> str:
    """Format numeric low/high price band bounds into a string like '₹700' or '₹142 to ₹150'."""
    low_num = _num(low)
    high_num = _num(high)

    def _fmt_val(val: float) -> str:
        return str(int(val)) if val == int(val) else str(val)

    if low_num is not None and high_num is not None:
        if low_num == high_num:
            return f"₹{_fmt_val(low_num)}"
        return f"₹{_fmt_val(low_num)} to ₹{_fmt_val(high_num)}"
    if high_num is not None:
        return f"₹{_fmt_val(high_num)}"
    if low_num is not None:
        return f"₹{_fmt_val(low_num)}"
    return ""


def load_exclusions(path: Optional[Path] = None) -> List[str]:
    """Load exclusion list from n25/exclusions.json."""
    p = path or EXCLUSIONS_FILE
    default_exclusions = [
        "National Stock Exchange of India Limited",
        "Rays of Belief Limited- For Profit Social Enterprise (FPSE)",
    ]
    if not p.exists():
        return default_exclusions
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(x) for x in data if x]
    except Exception as e:
        logger.warning("Could not read exclusions from %s: %s", p, e)
    return default_exclusions


def is_excluded(name: str, exclusions: List[str]) -> bool:
    """Check if name matches any entry in exclusions."""
    if not name:
        return False
    key = company_match_key(name)
    name_lower = name.lower()
    for ex in exclusions:
        if not ex:
            continue
        if key == company_match_key(ex) or ex.lower() in name_lower:
            return True
    return False


def _api_row_to_standard(
    raw: dict,
    is_gmp_bucket: bool = False,
    today_ist: Optional[str] = None,
) -> dict:
    """Convert a raw API row to standard bridge shape."""
    name = clean_company_name(raw.get("ipo_name") or raw.get("name") or "")
    slug = raw.get("slug") or ""
    # strip suffix from slug if present e.g. -closed, -upcoming
    if slug:
        slug = re.sub(r"-(?:closed|upcoming|open)$", "", slug)

    board = raw.get("issue_type") or raw.get("board") or raw.get("type") or ""
    if board.lower() == "mainboard":
        board = "Mainboard"
    elif board.lower() == "sme":
        board = "SME"

    op = raw.get("open_date") or ""
    cl = raw.get("close_date") or ""
    ls = raw.get("listing_date") or ""
    al = raw.get("allotment_date") or ""

    status = derive_status(op, cl, ls, today_ist=today_ist)

    # Price band formatting
    price_band = raw.get("price_band") or ""
    if not price_band:
        price_band = format_price_band(raw.get("price_band_low"), raw.get("price_band_high"))

    issue_size = raw.get("issue_size") or ""
    if issue_size in (0, "0", "-"):
        issue_size = ""

    lot_size_raw = raw.get("lot_size") or raw.get("lotSize") or raw.get("minQty")
    lot_size = int(_num(lot_size_raw) or 0)

    gmp_val = _num(raw.get("gmp"))
    gmp_pct = _num(raw.get("gmp_pct") or raw.get("gmp_percent"))
    gmp_updated = raw.get("last_updated") or raw.get("gmp_updated") or ""

    sources_raw = raw.get("sources")
    sources_n = int(_num(sources_raw) or 0) if sources_raw is not None else 0

    sub = _num(raw.get("subscribed_times") or raw.get("subscription"))

    row = {
        "name": name,
        "slug": slug,
        "board": board,
        "status": status,
        "price_band": price_band,
        "issue_size": str(issue_size) if issue_size else "",
        "lot_size": lot_size if lot_size > 0 else 0,
        "open_date": op,
        "close_date": cl,
        "allotment_date": al,
        "listing_date": ls,
        "gmp": gmp_val if is_gmp_bucket else None,
        "gmp_percent": gmp_pct if is_gmp_bucket else None,
        "gmp_updated": gmp_updated if is_gmp_bucket else "",
        "sources_n": sources_n if is_gmp_bucket else 0,
        "subscription": sub,
        "source": "api",
    }
    return row


def _merge_two_rows(base: dict, incoming: dict) -> Tuple[dict, bool]:
    """Merge incoming row into base row. Never overwrite non-empty with empty.
    
    Returns (merged_dict, did_fill_gap).
    """
    merged = dict(base)
    filled_gap = False

    # Prefer row with more dates for name/slug if base was dirty
    if not merged.get("open_date") and incoming.get("open_date"):
        for k in ("open_date", "close_date", "allotment_date", "listing_date"):
            if incoming.get(k):
                merged[k] = incoming[k]
                filled_gap = True

    for k, v in incoming.items():
        if k in ("source", "sources_n"):
            continue
        base_val = merged.get(k)
        if base_val in (None, "", 0, "0") and v not in (None, "", 0, "0"):
            merged[k] = v
            filled_gap = True

    # GMP specific merging
    if (merged.get("gmp") is None) and (incoming.get("gmp") is not None):
        merged["gmp"] = incoming["gmp"]
        merged["gmp_percent"] = incoming.get("gmp_percent")
        merged["gmp_updated"] = incoming.get("gmp_updated", "")
        filled_gap = True

    # Sources count
    base_src = int(merged.get("sources_n") or 0)
    inc_src = int(incoming.get("sources_n") or 0)
    merged["sources_n"] = max(base_src, inc_src)

    return merged, filled_gap


def clean_and_dedup_api_rows(
    raw_list: List[dict],
    is_gmp_bucket: bool,
    exclusions: List[str],
    today_ist: Optional[str] = None,
    rejects: Optional[List[dict]] = None,
) -> List[dict]:
    """Clean API rows, filter exclusions, validate names, and deduplicate by match key."""
    grouped: Dict[str, dict] = {}
    bucket_label = "gmp" if is_gmp_bucket else "upcoming"

    for raw in raw_list:
        if not isinstance(raw, dict):
            continue
        raw_name = raw.get("ipo_name") or raw.get("name") or ""
        row_id = raw.get("id")

        if not raw_name:
            if rejects is not None:
                rejects.append({"id": row_id, "name": "", "reason": "empty name", "bucket": bucket_label})
            continue

        valid, reason = is_valid_company_name(raw_name)
        if not valid:
            if rejects is not None:
                rejects.append({"id": row_id, "name": raw_name, "reason": reason, "bucket": bucket_label})
            continue

        if is_excluded(raw_name, exclusions):
            if rejects is not None:
                rejects.append({"id": row_id, "name": raw_name, "reason": "excluded non-IPO entity", "bucket": bucket_label})
            continue

        std_row = _api_row_to_standard(raw, is_gmp_bucket=is_gmp_bucket, today_ist=today_ist)
        key = company_match_key(std_row["name"])
        if not key:
            continue

        if key not in grouped:
            grouped[key] = std_row
        else:
            existing = grouped[key]
            # If current existing has no dates but incoming does, swap base
            if not existing.get("open_date") and std_row.get("open_date"):
                merged, _ = _merge_two_rows(std_row, existing)
            else:
                merged, _ = _merge_two_rows(existing, std_row)
            grouped[key] = merged

    # Status re-derivation on cleaned rows
    out = []
    for r in grouped.values():
        r["status"] = derive_status(r.get("open_date"), r.get("close_date"), r.get("listing_date"), today_ist=today_ist)
        out.append(r)

    return out


def _gmp_row_from_cache(row: dict) -> dict:
    gmp = row.get("gmp") if isinstance(row.get("gmp"), dict) else {}
    return {
        "name": row.get("name") or "",
        "slug": row.get("slug") or "",
        "board": row.get("type") or row.get("board") or "",
        "status": row.get("status") or "",
        "price_band": row.get("price_band") or "",
        "issue_size": str(row.get("issue_size") or ""),
        "lot_size": int(_num(row.get("lot_size") or row.get("lotSize") or row.get("minQty")) or 0),
        "open_date": row.get("open_date") or "",
        "close_date": row.get("close_date") or "",
        "allotment_date": row.get("allotment_date") or "",
        "listing_date": row.get("listing_date") or "",
        "gmp": _num(gmp.get("price")),
        "gmp_percent": _num(gmp.get("percentage")),
        "gmp_updated": gmp.get("updated_at_label") or "",
        "sources_n": 0,
        "subscription": _num(row.get("subscription")),
        "source": "ipoguru",
    }


def _ipo_row_from_cache(row: dict) -> dict:
    out = _gmp_row_from_cache(row)
    out["gmp"] = None
    out["gmp_percent"] = None
    out["gmp_updated"] = ""
    out["sources_n"] = 0
    return out


def build_payload_from_cache_only(cache: dict) -> dict:
    """Fallback payload builder using IPOGuru cache only."""
    gmp = [_gmp_row_from_cache(r) for r in (cache.get("gmp") or []) if isinstance(r, dict)]
    ipos = [_ipo_row_from_cache(r) for r in (cache.get("ipos") or []) if isinstance(r, dict)]
    subs = {}
    for slug, row in (cache.get("subscriptions") or {}).items():
        if isinstance(row, dict):
            subs[str(slug)] = {
                "name": row.get("name") or "",
                "slug": str(slug),
                "subscription": _num(row.get("times_subscribed") or row.get("subscription")),
                "source": "ipoguru",
            }

    payload = {
        "source_note": "fallback",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "track_record": {},
        "gmp": gmp[:MAX_ROWS],
        "ipos": ipos[:MAX_ROWS],
        "subscriptions": subs,
    }
    _prune_payload(payload)
    return payload


def _prune_payload(payload: dict) -> None:
    """Never send "" / 0 placeholders that let one source mask another downstream."""
    for bucket in ("gmp", "ipos"):
        for row in payload.get(bucket, []):
            for key in list(row):
                if row[key] in ("", 0, "0", None) and key not in ("gmp", "sources_n", "pipeline"):
                    del row[key]


def fetch_current_bridge(url: Optional[str] = None, timeout: int = 10) -> Optional[dict]:
    """Read the current public bridge payload from /wp-json/ipob/v1/ipo-data for last known good values."""
    if not url:
        url = os.getenv("WORDPRESS_URL") or "https://ipobulletin.com"
    endpoint_url = url.rstrip("/") + ENDPOINT
    try:
        req = urllib.request.Request(endpoint_url, headers={"User-Agent": "IPO-Bulletin-Data/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict):
                    return data
    except Exception as e:
        logger.info("Could not fetch current bridge from %s: %s", endpoint_url, e)
    return None


def merge_api_and_cache(
    api_bundle: dict,
    cache: dict,
    exclusions: Optional[List[str]] = None,
    accuracy: Optional[dict] = None,
    today_ist: Optional[str] = None,
    bridge_data: Optional[dict] = None,
    record_rejects: bool = True,
) -> dict:
    """Build unified payload with API as primary source, keeping last known good from bridge and IPOGuru cache."""
    if exclusions is None:
        exclusions = load_exclusions()

    raw_gmp = api_bundle.get("gmp") or []
    raw_upcoming = api_bundle.get("upcoming") or []

    rejects_log: List[dict] = []

    # 1. Clean and deduplicate API rows
    api_gmp_rows = clean_and_dedup_api_rows(raw_gmp, is_gmp_bucket=True, exclusions=exclusions, today_ist=today_ist, rejects=rejects_log)
    api_ipo_rows = clean_and_dedup_api_rows(raw_upcoming, is_gmp_bucket=False, exclusions=exclusions, today_ist=today_ist, rejects=rejects_log)

    if record_rejects and rejects_log:
        write_rejected_rows_log(rejects_log)

    # Index API rows by match key
    gmp_by_key = {company_match_key(r["name"]): r for r in api_gmp_rows}
    ipo_by_key = {company_match_key(r["name"]): r for r in api_ipo_rows}

    # Cross-populate: ensure any company with a GMP row is also present in IPOs bucket (e.g. Core4 Engineers)
    for key, g_row in gmp_by_key.items():
        if key not in ipo_by_key:
            ipo_copy = dict(g_row)
            ipo_copy["gmp"] = None
            ipo_copy["gmp_percent"] = None
            ipo_copy["gmp_updated"] = ""
            ipo_copy["sources_n"] = 0
            ipo_by_key[key] = ipo_copy

    # 2. Keep last known good: fill empty fields from current bridge data
    if bridge_data and isinstance(bridge_data, dict):
        for b_row in bridge_data.get("ipos", []):
            if not isinstance(b_row, dict) or not b_row.get("name"):
                continue
            b_key = company_match_key(b_row["name"])
            if b_key in ipo_by_key:
                merged, _ = _merge_two_rows(ipo_by_key[b_key], b_row)
                ipo_by_key[b_key] = merged
            if b_key in gmp_by_key:
                merged, _ = _merge_two_rows(gmp_by_key[b_key], b_row)
                gmp_by_key[b_key] = merged

        for b_row in bridge_data.get("gmp", []):
            if not isinstance(b_row, dict) or not b_row.get("name"):
                continue
            b_key = company_match_key(b_row["name"])
            if b_key in gmp_by_key:
                merged, _ = _merge_two_rows(gmp_by_key[b_key], b_row)
                gmp_by_key[b_key] = merged
            if b_key in ipo_by_key:
                merged, _ = _merge_two_rows(ipo_by_key[b_key], b_row)
                ipo_by_key[b_key] = merged

    any_cache_merged = False

    # 2. Fill gaps from cache for GMP rows
    cache_gmp = [_gmp_row_from_cache(r) for r in (cache.get("gmp") or []) if isinstance(r, dict)]
    for c_row in cache_gmp:
        if not c_row.get("name") or is_excluded(c_row["name"], exclusions):
            continue
        key = company_match_key(c_row["name"])
        if key in gmp_by_key:
            merged, filled = _merge_two_rows(gmp_by_key[key], c_row)
            if filled:
                merged["source"] = "merged"
                any_cache_merged = True
            gmp_by_key[key] = merged
        else:
            # IPOGuru row not present in API
            c_row["source"] = "ipoguru"
            c_row["sources_n"] = 0
            gmp_by_key[key] = c_row
            any_cache_merged = True

    # 3. Fill gaps from cache for Upcoming / IPO rows
    cache_ipos = [_ipo_row_from_cache(r) for r in (cache.get("ipos") or []) if isinstance(r, dict)]
    for c_row in cache_ipos:
        if not c_row.get("name") or is_excluded(c_row["name"], exclusions):
            continue
        key = company_match_key(c_row["name"])
        if key in ipo_by_key:
            merged, filled = _merge_two_rows(ipo_by_key[key], c_row)
            if filled:
                merged["source"] = "merged"
                any_cache_merged = True
            ipo_by_key[key] = merged
        else:
            c_row["source"] = "ipoguru"
            c_row["sources_n"] = 0
            ipo_by_key[key] = c_row
            any_cache_merged = True

    # Subscriptions from cache
    subs = {}
    for slug, row in (cache.get("subscriptions") or {}).items():
        if isinstance(row, dict):
            subs[str(slug)] = {
                "name": row.get("name") or "",
                "slug": str(slug),
                "subscription": _num(row.get("times_subscribed") or row.get("subscription")),
                "source": "ipoguru",
            }

    # Accuracy / Track record
    track_record: Dict[str, Any] = {}
    if accuracy and isinstance(accuracy, dict):
        track_record = {
            "ipos_measured": accuracy.get("ipos_measured"),
            "within_5_pct": accuracy.get("within_5_pct"),
            "within_10_pct": accuracy.get("within_10_pct"),
        }
        if "buckets" in accuracy and isinstance(accuracy["buckets"], dict):
            w5 = accuracy["buckets"].get("within_5", 0) or 0
            w10 = accuracy["buckets"].get("within_10", 0) or 0
            track_record["within_10_count"] = w5 + w10
        elif accuracy.get("ipos_measured") and accuracy.get("within_10_pct"):
            track_record["within_10_count"] = int(round(accuracy["ipos_measured"] * accuracy["within_10_pct"] / 100))

    # Re-derive status and tag dateless upcoming issues as pipeline
    for key, r in ipo_by_key.items():
        r["status"] = derive_status(r.get("open_date"), r.get("close_date"), r.get("listing_date"), today_ist=today_ist)
        if r["status"] == "upcoming" and not r.get("open_date"):
            r["pipeline"] = True

    for key, r in gmp_by_key.items():
        r["status"] = derive_status(r.get("open_date"), r.get("close_date"), r.get("listing_date"), today_ist=today_ist)

    final_gmp = list(gmp_by_key.values())[:MAX_ROWS]
    final_ipos = list(ipo_by_key.values())[:MAX_ROWS]

    payload = {
        "source_note": "merged" if any_cache_merged else "api",
        "generated_at": api_bundle.get("generated_at") or datetime.now(timezone.utc).isoformat(),
        "track_record": track_record,
        "gmp": final_gmp,
        "ipos": final_ipos,
        "subscriptions": subs,
    }
    _prune_payload(payload)
    return payload


def post_payload(payload: dict, url: str, user: str, app_password: str, timeout: int = 30) -> Tuple[int, str]:
    token = base64.b64encode(f"{user}:{app_password}".encode()).decode()
    req = urllib.request.Request(
        url.rstrip("/") + ENDPOINT,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": "Basic " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "IPO-Bulletin-Data/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, type(e).__name__


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Push IPO data (API + IPOGuru cache) to the site.")
    ap.add_argument("--dry-run", action="store_true", help="print counts only, send nothing")
    ap.add_argument("--cache", default=str(CACHE), help="path to ipoguru_cache.json")
    args = ap.parse_args(argv)

    cache_path = Path(args.cache)
    cache = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("[IPO DATA] Cache at %s invalid JSON: %s", cache_path, e)

    # 1. Fetch from IPO Bulletin API
    api_bundle = ipob_api_client.fetch_site_bundle()
    accuracy = ipob_api_client.fetch_accuracy()

    # Fetch current bridge payload for 'keep last known good' and shrink guard
    current_bridge = fetch_current_bridge()

    if api_bundle is not None:
        print("[IPO DATA] API online: building payload from API with cache fallback")
        payload = merge_api_and_cache(api_bundle, cache, accuracy=accuracy, bridge_data=current_bridge)
    else:
        print("[IPO DATA] API unavailable: falling back to IPOGuru cache")
        payload = build_payload_from_cache_only(cache)

    gmp_rows = payload.get("gmp", [])
    ipo_rows = payload.get("ipos", [])

    if not gmp_rows and not ipo_rows:
        print("[IPO DATA] Both API and cache have no gmp or ipos rows; nothing sent")
        return 0

    # Scheduler safety: shrink guard (<50% of current bridge rows)
    if current_bridge:
        curr_total = len(current_bridge.get("ipos", [])) + len(current_bridge.get("gmp", []))
        new_total = len(ipo_rows) + len(gmp_rows)
        if curr_total > 0 and new_total < 0.5 * curr_total:
            print(f"[IPO DATA] refusing shrink: new rows {new_total} < 50% of current {curr_total}")
            return 0

    print(
        f"[IPO DATA] payload: {len(gmp_rows)} gmp rows, {len(ipo_rows)} ipo rows, "
        f"{len(payload.get('subscriptions', {}))} subscriptions, "
        f"source_note={payload.get('source_note')}"
    )

    if args.dry_run:
        print("[IPO DATA] --dry-run specified: skipping network post")
        return 0

    url = os.getenv("WORDPRESS_URL")
    user = os.getenv("WORDPRESS_USERNAME")
    password = os.getenv("WORDPRESS_APP_PASSWORD")

    if not (url and user and password):
        print("[IPO DATA] WORDPRESS_URL / WORDPRESS_USERNAME / WORDPRESS_APP_PASSWORD must be set; nothing sent")
        return 2

    status, body = post_payload(payload, url, user, password)
    if status == 200:
        stored_ipos = len(ipo_rows)
        stored_gmp = len(gmp_rows)
        try:
            res_data = json.loads(body)
            stored_ipos = res_data.get("stored_ipos", res_data.get("ipos", stored_ipos))
            stored_gmp = res_data.get("stored_gmp", res_data.get("gmp", stored_gmp))
        except Exception:
            pass
        print(
            f"[IPO DATA] accepted: sent {len(ipo_rows)} ipos, {len(gmp_rows)} gmp | "
            f"bridge stored: {stored_ipos} ipos, {stored_gmp} gmp"
        )
        return 0
    print(f"[IPO DATA] rejected with HTTP {status}: {body[:200]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
