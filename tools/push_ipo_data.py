#!/usr/bin/env python3
"""Unified push_ipo_data with complete API integration and bridge field enrichment."""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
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

try:
    from tools import ipob_api_client
except ImportError:
    import ipob_api_client

logger = logging.getLogger("push_ipo_data")

REPO_ROOT = Path(__file__).resolve().parent.parent
CACHE = REPO_ROOT / "data" / "ipoguru_cache.json"
EXCLUSIONS_FILE = REPO_ROOT / "n25" / "exclusions.json"
REJECTED_ROWS_FILE = REPO_ROOT / "n26" / "REJECTED_ROWS.md"
REGISTER_FILE = REPO_ROOT / "data" / "listed_register.json"
EXCHANGE_LINKS_FILE = REPO_ROOT / "data" / "exchange_links.json"

ENDPOINT = "/wp-json/ipob/v1/ipo-data"
MAX_ROWS = 400

STATUS_SUFFIX_RE = re.compile(r"\s+(?:Closed|Open|Upcoming)$", re.IGNORECASE)
STOPWORDS_RE = re.compile(r"\b(?:limited|ltd|ipo|private|pvt|india|sme|the)\b", re.IGNORECASE)
CURRENCY_SYMBOLS = set("₹$€£¥\u20b9\u0024\u20ac\u00a3\u00a5")
TEST_NAME_PATTERNS = re.compile(
    r"(?:\s+(?:Closed|Open|Upcoming)$|^(?:Upcoming|Closed|Open)\s+|\b(?:safezone|dummy|test\s*company|mainboard\s+(?:closed|open|upcoming)|sme\s+(?:closed|open|upcoming)|upcoming\s+(?:mainboard|sme))\b)",
    re.IGNORECASE,
)


def load_enrichment_data(
    register_path: Optional[Path] = None,
    links_path: Optional[Path] = None,
) -> Tuple[Dict[str, dict], Dict[str, dict]]:
    r_path = register_path or REGISTER_FILE
    l_path = links_path or EXCHANGE_LINKS_FILE
    register: Dict[str, dict] = {}
    links: Dict[str, dict] = {}
    if r_path.exists():
        try:
            r_data = json.loads(r_path.read_text(encoding="utf-8"))
            if isinstance(r_data, dict):
                comps = r_data.get("companies")
                if isinstance(comps, list):
                    for c in comps:
                        if isinstance(c, dict) and c.get("name"):
                            register[company_match_key(c["name"])] = c
                else:
                    for k, v in r_data.items():
                        if isinstance(v, dict):
                            register[company_match_key(k)] = v
            elif isinstance(r_data, list):
                for c in r_data:
                    if isinstance(c, dict) and c.get("name"):
                        register[company_match_key(c["name"])] = c
        except Exception as e:
            logger.warning("Could not read listed register: %s", e)
    if l_path.exists():
        try:
            links = json.loads(l_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Could not read exchange links: %s", e)
    return register, links


def _find_exchange_link(name: str, links: Dict[str, dict]) -> Optional[dict]:
    if not name or not links:
        return None
    key = company_match_key(name)
    if key in links and isinstance(links[key], dict):
        return links[key]
    compact = re.sub(r"[^a-z0-9]+", "", key)
    for lk, val in links.items():
        if not isinstance(val, dict):
            continue
        lk_compact = re.sub(r"[^a-z0-9]+", "", lk)
        if compact and (compact == lk_compact or compact in lk_compact or lk_compact in compact):
            return val
    return None


def _find_registered_company(name: str, register: Dict[str, dict]) -> Optional[dict]:
    if not name or not register:
        return None
    key = company_match_key(name)
    if key in register and isinstance(register[key], dict):
        return register[key]
    compact = re.sub(r"[^a-z0-9]+", "", key)
    for rk, val in register.items():
        if not isinstance(val, dict):
            continue
        rk_compact = re.sub(r"[^a-z0-9]+", "", rk)
        if compact and (compact == rk_compact or compact in rk_compact or rk_compact in compact):
            return val
    return None


def _extract_issue_price(price_band: Any, raw_issue_price: Any) -> Optional[float]:
    num = _num(raw_issue_price)
    if num is not None and num > 0:
        return num
    if not price_band or not isinstance(price_band, str):
        return None
    cleaned = re.sub(r"[₹$,\s]", "", price_band).lower()
    cleaned = re.sub(r"\([^)]*\)", "", cleaned).strip()
    cleaned = re.sub(r"pershare", "", cleaned).strip()
    to_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)", cleaned)
    if to_match:
        try:
            return float(to_match.group(2))
        except ValueError:
            pass
    single = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if single:
        try:
            return float(single.group(1))
        except ValueError:
            pass
    return None


def _add_business_days(start_date: _dt.date, n: int) -> _dt.date:
    cur = start_date
    added = 0
    while added < n:
        cur += _dt.timedelta(days=1)
        if cur.weekday() < 5:  # Monday to Friday
            added += 1
    return cur


def _parse_date(val: Any) -> Optional[_dt.date]:
    if not val:
        return None
    s = str(val).strip()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return _dt.date.fromisoformat(m.group(1))
        except ValueError:
            return None
    return None


def is_valid_company_name(name: str) -> Tuple[bool, str]:
    if not name or not name.strip():
        return False, "empty name"
    s = name.strip()
    if s[0] in CURRENCY_SYMBOLS:
        return False, "starts with currency symbol"
    letters = re.findall(r"[A-Za-z]", s)
    if len(letters) < 3:
        return False, f"fewer than 3 letters ({len(letters)} found)"
    if not re.search(r"[A-Za-z]", s):
        return False, "no letters in name"
    if TEST_NAME_PATTERNS.search(s):
        return False, "synthetic test name pattern"
    return True, ""


def write_rejected_rows_log(rejects: List[dict], path: Optional[Path] = None) -> None:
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
    if not name:
        return ""
    return STATUS_SUFFIX_RE.sub("", name.strip()).strip()


def company_match_key(name: str) -> str:
    s = clean_company_name(name).lower()
    s = STOPWORDS_RE.sub(" ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def get_ist_today() -> str:
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    return ist_now.strftime("%Y-%m-%d")


def derive_status(
    open_date: Optional[str],
    close_date: Optional[str],
    listing_date: Optional[str],
    today_ist: Optional[str] = None,
) -> str:
    today = today_ist or get_ist_today()
    if listing_date and listing_date.strip() and listing_date <= today:
        return "listed"
    if close_date and close_date.strip():
        if close_date < today:
            return "closed"
        if open_date and open_date.strip():
            if open_date <= today <= close_date:
                return "open"
            if open_date > today:
                return "upcoming"
        return "open"
    if open_date and open_date.strip():
        if open_date > today:
            return "upcoming"
        return "open"
    return "upcoming"


def format_price_band(low: Any, high: Any) -> str:
    l_val = _num(low)
    h_val = _num(high)
    if l_val is not None and h_val is not None and l_val > 0 and h_val > 0:
        if l_val == h_val:
            return f"₹{int(h_val) if h_val.is_integer() else h_val}"
        return f"₹{int(l_val) if l_val.is_integer() else l_val} to ₹{int(h_val) if h_val.is_integer() else h_val}"
    if h_val is not None and h_val > 0:
        return f"₹{int(h_val) if h_val.is_integer() else h_val}"
    return ""


def load_exclusions(path: Optional[Path] = None) -> List[str]:
    p = path or EXCLUSIONS_FILE
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(x) for x in data]
        if isinstance(data, dict):
            return [str(x) for x in data.get("exclusions", [])]
    except Exception as e:
        logger.warning("Could not read exclusions: %s", e)
    return []


def is_excluded(name: str, exclusions: List[str]) -> bool:
    if not name:
        return False
    key = company_match_key(name)
    name_lower = name.lower()
    for ex in exclusions:
        if key == company_match_key(ex) or ex.lower() in name_lower:
            return True
    return False


def _enrich_single_row(
    row: dict,
    register: Optional[Dict[str, dict]] = None,
    links: Optional[Dict[str, dict]] = None,
) -> dict:
    name = row.get("name") or ""
    reg_hit = _find_registered_company(name, register or {})
    ex_hit = _find_exchange_link(name, links or {})

    # 1. Price band & Issue price
    pb = row.get("price_band") or ""
    issue_price = _extract_issue_price(pb, row.get("issue_price"))
    if issue_price is None and reg_hit:
        issue_price = _num(reg_hit.get("issue_price"))
    row["issue_price"] = issue_price

    # 2. Exchange
    exchange = row.get("exchange") or ""
    if not exchange:
        if row.get("nse_symbol"):
            exchange = "NSE"
        elif ex_hit:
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
    row["exchange"] = exchange

    # 3. Dates & Expected Dates
    open_d = _parse_date(row.get("open_date"))
    close_d = _parse_date(row.get("close_date"))
    allot_d = _parse_date(row.get("allotment_date"))
    list_d = _parse_date(row.get("listing_date"))

    if not list_d and ex_hit and ex_hit.get("dates"):
        verified_dates = [_parse_date(d) for d in ex_hit["dates"] if _parse_date(d)]
        candidates = [d for d in verified_dates if close_d and d > close_d]
        if candidates:
            list_d = max(candidates)

    allot_expected = None
    list_expected = None
    if close_d:
        if not allot_d:
            allot_expected = _add_business_days(close_d, 1)
        if not list_d:
            list_expected = _add_business_days(close_d, 3)

    row["open_date"] = open_d.isoformat() if open_d else (row.get("open_date") or "")
    row["close_date"] = close_d.isoformat() if close_d else (row.get("close_date") or "")
    row["allotment_date"] = allot_d.isoformat() if allot_d else (row.get("allotment_date") or "")
    row["allotment_date_expected"] = allot_expected.isoformat() if allot_expected else (row.get("allotment_date_expected") or "")
    row["listing_date"] = list_d.isoformat() if list_d else (row.get("listing_date") or "")
    row["listing_date_expected"] = list_expected.isoformat() if list_expected else (row.get("listing_date_expected") or "")

    # 4. Listing metrics
    listing_open = _num(row.get("listing_open") or (reg_hit.get("listing_open") if reg_hit else None))
    listing_close = _num(row.get("listing_close") or row.get("listing_price") or (reg_hit.get("listing_price") if reg_hit else None) or (row.get("estimated_listing") if row.get("status") == "listed" else None))
    listing_gain_pct = _num(row.get("listing_gain_pct") or row.get("gain_pct") or (reg_hit.get("gain_pct") if reg_hit else None))
    if listing_gain_pct is None and listing_close is not None and issue_price and issue_price > 0:
        listing_gain_pct = round(((listing_close - issue_price) / issue_price) * 100.0, 2)

    row["listing_open"] = listing_open
    row["listing_close"] = listing_close
    row["listing_gain_pct"] = listing_gain_pct

    # Issue size & lot size
    if not row.get("issue_size") and reg_hit:
        row["issue_size"] = str(reg_hit.get("issue_size_cr") or "")
    if not row.get("lot_size") and reg_hit:
        row["lot_size"] = int(_num(reg_hit.get("lot_size")) or 0)

    return row


def _api_row_to_standard(
    raw: dict,
    is_gmp_bucket: bool = False,
    today_ist: Optional[str] = None,
    register: Optional[Dict[str, dict]] = None,
    links: Optional[Dict[str, dict]] = None,
) -> dict:
    name = clean_company_name(raw.get("ipo_name") or raw.get("name") or "")
    slug = raw.get("slug") or ""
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

    status = raw.get("status") or derive_status(op, cl, ls, today_ist=today_ist)

    price_band = raw.get("price_band") or ""
    if not price_band:
        price_band = format_price_band(raw.get("price_band_low"), raw.get("price_band_high"))

    issue_size = raw.get("issue_size") or raw.get("issue_size_cr") or ""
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
        "allotment_date_expected": "",
        "listing_date": ls,
        "listing_date_expected": "",
        "issue_price": None,
        "listing_open": None,
        "listing_close": None,
        "listing_gain_pct": None,
        "exchange": raw.get("exchange") or "",
        "nse_symbol": raw.get("nse_symbol") or "",
        "estimated_listing": _num(raw.get("estimated_listing")),
        "gmp": gmp_val if is_gmp_bucket else None,
        "gmp_percent": gmp_pct if is_gmp_bucket else None,
        "gmp_updated": gmp_updated if is_gmp_bucket else "",
        "sources_n": sources_n if is_gmp_bucket else 0,
        "subscription": sub,
        "source": "api",
    }
    return _enrich_single_row(row, register, links)


def _merge_two_rows(base: dict, incoming: dict) -> Tuple[dict, bool]:
    merged = dict(base)
    filled_gap = False

    if incoming.get("status") == "listed":
        merged["status"] = "listed"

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

    if (merged.get("gmp") is None) and (incoming.get("gmp") is not None):
        merged["gmp"] = incoming["gmp"]
        merged["gmp_percent"] = incoming.get("gmp_percent")
        merged["gmp_updated"] = incoming.get("gmp_updated", "")
        filled_gap = True

    base_src = int(merged.get("sources_n") or 0)
    inc_src = int(incoming.get("sources_n") or 0)
    merged["sources_n"] = max(base_src, inc_src)

    return merged, filled_gap


def dedup_near_duplicate_rows(rows: List[dict]) -> List[dict]:
    """Merges near-duplicate rows only when confirmed details (price, dates, size) are all present
    and agree. Never treats missing price, dates, or size as a match, and never merges on name
    containment alone."""
    if not rows or len(rows) < 2:
        return rows or []

    def _extract_prices(row: dict) -> List[float]:
        p_raw = row.get("price_band") or row.get("issue_price")
        if p_raw is None:
            return []
        nums = re.findall(r"(\d+(?:\.\d+)?)", str(p_raw).replace(",", ""))
        return [float(x) for x in nums] if nums else []

    def _confirmed_prices_agree(a: dict, b: dict) -> bool:
        pa, pb = _extract_prices(a), _extract_prices(b)
        # Must have prices on both sides; missing is NOT a match
        if not pa or not pb:
            return False
        return any(abs(x - y) <= 0.01 or (max(x, y) > 0 and abs(x - y) / max(x, y) <= 0.01) for x in pa for y in pb)

    def _confirmed_dates_agree(a: dict, b: dict) -> bool:
        da_open, da_close = (a.get("open_date") or "").strip(), (a.get("close_date") or "").strip()
        db_open, db_close = (b.get("open_date") or "").strip(), (b.get("close_date") or "").strip()
        # Must have confirmed open and close dates on both sides; missing is NOT a match
        if not (da_open and da_close and db_open and db_close):
            return False
        return da_open == db_open and da_close == db_close

    def _confirmed_sizes_agree(a: dict, b: dict) -> bool:
        sa, sb = _num(a.get("issue_size")), _num(b.get("issue_size"))
        # Must have size on both sides; missing is NOT a match
        if sa is None or sb is None:
            return False
        if sa <= 0 or sb <= 0:
            return False
        return abs(sa - sb) / max(sa, sb) <= 0.05

    def _are_name_variants(na: str, nb: str) -> bool:
        if not na or not nb:
            return False
        ka = company_match_key(na)
        kb = company_match_key(nb)
        if ka and kb and ka == kb:
            return True
        try:
            from content.dedup import is_entity_match
            if is_entity_match(na, nb):
                return True
        except Exception:
            pass
        # Never merge on substring containment alone
        return False

    merged_indices = set()
    result = []
    n = len(rows)

    for i in range(n):
        if i in merged_indices:
            continue
        base = dict(rows[i])
        for j in range(i + 1, n):
            if j in merged_indices:
                continue
            cand = rows[j]
            na = base.get("name") or base.get("ipo_name") or ""
            nb = cand.get("name") or cand.get("ipo_name") or ""
            if _are_name_variants(na, nb):
                # Only merge if confirmed price, dates, AND size are all present and agree
                if _confirmed_prices_agree(base, cand) and _confirmed_dates_agree(base, cand) and _confirmed_sizes_agree(base, cand):
                    # Pick official / longer name as target
                    if len(nb) > len(na):
                        merged, _ = _merge_two_rows(cand, base)
                    else:
                        merged, _ = _merge_two_rows(base, cand)
                    base = merged
                    merged_indices.add(j)
                    logger.info(f"[DEDUP] Merged '{na}' and '{nb}' -> '{base.get('name')}'")
        result.append(base)
    return result


def clean_and_dedup_api_rows(
    rows: List[dict],
    is_gmp_bucket: bool,
    exclusions: List[str],
    today_ist: Optional[str] = None,
    rejects: Optional[List[dict]] = None,
    register: Optional[Dict[str, dict]] = None,
    links: Optional[Dict[str, dict]] = None,
) -> List[dict]:
    out: List[dict] = []
    seen: Dict[str, dict] = {}

    for raw in rows:
        if not isinstance(raw, dict):
            continue
        raw_name = raw.get("ipo_name") or raw.get("name") or ""
        valid, reason = is_valid_company_name(raw_name)
        if not valid:
            if rejects is not None:
                rejects.append({"id": raw.get("id"), "bucket": "gmp" if is_gmp_bucket else "upcoming", "name": raw_name, "reason": reason})
            continue

        if is_excluded(raw_name, exclusions):
            if rejects is not None:
                rejects.append({"id": raw.get("id"), "bucket": "gmp" if is_gmp_bucket else "upcoming", "name": raw_name, "reason": "excluded non-IPO entity"})
            continue

        std = _api_row_to_standard(raw, is_gmp_bucket=is_gmp_bucket, today_ist=today_ist, register=register, links=links)
        key = company_match_key(std["name"])

        if key in seen:
            prev = seen[key]
            merged, _ = _merge_two_rows(prev, std)
            seen[key] = merged
        else:
            seen[key] = std
            out.append(std)

    final_out = []
    for r in out:
        key = company_match_key(r["name"])
        final_out.append(seen[key])
    return dedup_near_duplicate_rows(final_out)


def _gmp_row(row: dict, register: Optional[Dict[str, dict]] = None, links: Optional[Dict[str, dict]] = None) -> dict:
    if register is None and links is None:
        register, links = load_enrichment_data()
    gmp = row.get("gmp") if isinstance(row.get("gmp"), dict) else {}
    r = {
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
        "allotment_date_expected": row.get("allotment_date_expected") or "",
        "listing_date": row.get("listing_date") or "",
        "listing_date_expected": row.get("listing_date_expected") or "",
        "issue_price": _num(row.get("issue_price")),
        "listing_open": _num(row.get("listing_open")),
        "listing_close": _num(row.get("listing_close")),
        "listing_gain_pct": _num(row.get("listing_gain_pct")),
        "exchange": row.get("exchange") or "",
        "gmp": _num(gmp.get("price") if gmp else row.get("gmp")),
        "gmp_percent": _num(gmp.get("percentage") if gmp else row.get("gmp_percent")),
        "gmp_updated": (gmp.get("updated_at_label") if gmp else row.get("gmp_updated")) or "",
        "sources_n": int(_num(row.get("sources_n")) or 0),
        "subscription": _num(row.get("subscription")),
        "source": "ipoguru",
    }
    return _enrich_single_row(r, register, links)


def _ipo_row(row: dict, register: Optional[Dict[str, dict]] = None, links: Optional[Dict[str, dict]] = None) -> dict:
    out = _gmp_row(row, register, links)
    out["gmp"] = None
    out["gmp_percent"] = None
    out["gmp_updated"] = ""
    out["sources_n"] = 0
    return out


_gmp_row_from_cache = _gmp_row
_ipo_row_from_cache = _ipo_row


def build_payload(cache: dict) -> dict:
    return build_payload_from_cache_only(cache)


def build_payload_from_cache_only(cache: dict) -> dict:
    register, links = load_enrichment_data()
    gmp = [_gmp_row(r, register, links) for r in (cache.get("gmp") or []) if isinstance(r, dict)]
    ipos = [_ipo_row(r, register, links) for r in (cache.get("ipos") or []) if isinstance(r, dict)]
    subs = {}
    for slug, row in (cache.get("subscriptions") or {}).items():
        if isinstance(row, dict):
            subs[str(slug)] = {
                "name": row.get("name") or "",
                "slug": str(slug),
                "subscription": _num(row.get("times_subscribed") or row.get("subscription")),
                "source": "ipoguru",
            }
    payload = {"gmp": gmp[:MAX_ROWS], "ipos": ipos[:MAX_ROWS], "subscriptions": subs}
    _prune_payload(payload)
    return payload


def _prune_payload(payload: dict) -> None:
    for bucket in ("gmp", "ipos"):
        for row in payload.get(bucket, []):
            for key in list(row):
                val = row[key]
                if val in (None, "") and key not in ("gmp", "sources_n", "pipeline"):
                    del row[key]
                elif val == 0 and key not in ("gmp", "sources_n", "pipeline", "listing_gain_pct", "issue_price", "listing_open", "listing_close"):
                    del row[key]


def fetch_current_bridge(url: Optional[str] = None, timeout: int = 10) -> Optional[dict]:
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
    all_ipos: Optional[dict] = None,
) -> dict:
    if exclusions is None:
        exclusions = load_exclusions()

    register, links = load_enrichment_data()

    raw_gmp = api_bundle.get("gmp") or []
    raw_upcoming = api_bundle.get("upcoming") or []

    # Merge allotment items if present
    allotment_obj = api_bundle.get("allotment")
    if isinstance(allotment_obj, dict):
        allotment_items = allotment_obj.get("items") or []
        for a_item in allotment_items:
            raw_upcoming.append(a_item)

    rejects_log: List[dict] = []

    api_gmp_rows = clean_and_dedup_api_rows(raw_gmp, is_gmp_bucket=True, exclusions=exclusions, today_ist=today_ist, rejects=rejects_log, register=register, links=links)
    api_ipo_rows = clean_and_dedup_api_rows(raw_upcoming, is_gmp_bucket=False, exclusions=exclusions, today_ist=today_ist, rejects=rejects_log, register=register, links=links)

    if record_rejects and rejects_log:
        write_rejected_rows_log(rejects_log)

    gmp_by_key = {company_match_key(r["name"]): r for r in api_gmp_rows}
    ipo_by_key = {company_match_key(r["name"]): r for r in api_ipo_rows}

    # Cross-populate: ensure any company with a GMP row is also present and enriched in IPOs bucket
    for key, g_row in gmp_by_key.items():
        if key not in ipo_by_key:
            ipo_copy = dict(g_row)
            ipo_copy["gmp"] = None
            ipo_copy["gmp_percent"] = None
            ipo_copy["gmp_updated"] = ""
            ipo_copy["sources_n"] = 0
            ipo_by_key[key] = ipo_copy
        else:
            merged, _ = _merge_two_rows(ipo_by_key[key], g_row)
            merged["gmp"] = None
            merged["gmp_percent"] = None
            merged["gmp_updated"] = ""
            merged["sources_n"] = 0
            ipo_by_key[key] = merged

    # Bridge data fallback: preserve every valid live bridge row
    if bridge_data and isinstance(bridge_data, dict):
        for b_row in bridge_data.get("ipos", []):
            if not isinstance(b_row, dict) or not b_row.get("name"):
                continue
            name = b_row["name"]
            valid, reason = is_valid_company_name(name)
            if not valid:
                if record_rejects:
                    rejects_log.append({"name": name, "bucket": "bridge_ipos", "reason": reason})
                continue
            b_key = company_match_key(name)
            if b_key in ipo_by_key:
                merged, _ = _merge_two_rows(ipo_by_key[b_key], b_row)
                ipo_by_key[b_key] = merged
            else:
                ipo_by_key[b_key] = dict(b_row)

        for b_row in bridge_data.get("gmp", []):
            if not isinstance(b_row, dict) or not b_row.get("name"):
                continue
            name = b_row["name"]
            valid, reason = is_valid_company_name(name)
            if not valid:
                if record_rejects:
                    rejects_log.append({"name": name, "bucket": "bridge_gmp", "reason": reason})
                continue
            b_key = company_match_key(name)
            if b_key in gmp_by_key:
                merged, _ = _merge_two_rows(gmp_by_key[b_key], b_row)
                gmp_by_key[b_key] = merged
            else:
                gmp_by_key[b_key] = dict(b_row)

    # /api/v1/ipos enrichment: enrich existing rows and add missing valid non-test rows
    if all_ipos and isinstance(all_ipos.get("data"), list):
        for item in all_ipos["data"]:
            if not isinstance(item, dict):
                continue
            raw_name = item.get("ipo_name") or item.get("name") or ""
            valid, reason = is_valid_company_name(raw_name)
            if not valid or TEST_NAME_PATTERNS.search(raw_name):
                if record_rejects and raw_name:
                    rejects_log.append({"name": raw_name, "bucket": "all_ipos", "reason": reason or "test pattern match"})
                continue
            k = company_match_key(raw_name)
            if k in ipo_by_key:
                target = ipo_by_key[k]
                if not target.get("exchange") and item.get("exchange"):
                    target["exchange"] = item["exchange"]
                if not target.get("open_date") and item.get("open_date"):
                    target["open_date"] = item["open_date"]
                if not target.get("close_date") and item.get("close_date"):
                    target["close_date"] = item["close_date"]
                if not target.get("allotment_date") and item.get("allotment_date"):
                    target["allotment_date"] = item["allotment_date"]
                if not target.get("listing_date") and item.get("listing_date"):
                    target["listing_date"] = item["listing_date"]
                if target.get("issue_price") is None:
                    price = item.get("price_band_high") or item.get("price_band_low")
                    if price is not None:
                        target["issue_price"] = price
            else:
                status = item.get("status") or derive_status(item.get("open_date"), item.get("close_date"), item.get("listing_date"), today_ist)
                if status in ("upcoming", "open", "bidding", "closed", "listed"):
                    price = item.get("price_band_high") or item.get("price_band_low")
                    new_row = {
                        "name": raw_name,
                        "status": "bidding" if status == "open" else status,
                        "exchange": item.get("exchange") or "",
                        "open_date": item.get("open_date") or "",
                        "close_date": item.get("close_date") or "",
                        "allotment_date": item.get("allotment_date") or "",
                        "listing_date": item.get("listing_date") or "",
                        "allotment_date_expected": None,
                        "listing_date_expected": None,
                        "issue_price": price,
                        "lot_size": item.get("lot_size"),
                        "issue_size_cr": item.get("issue_size_cr"),
                        "source": "api_ipos",
                    }
                    ipo_by_key[k] = new_row

    any_cache_merged = False

    # Cache fallback
    cache_gmp = [_gmp_row(r, register, links) for r in (cache.get("gmp") or []) if isinstance(r, dict)]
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
            c_row["source"] = "ipoguru"
            gmp_by_key[key] = c_row
            any_cache_merged = True

    cache_ipos = [_ipo_row(r, register, links) for r in (cache.get("ipos") or []) if isinstance(r, dict)]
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
            ipo_by_key[key] = c_row
            any_cache_merged = True

    # Final enrichment pass across all rows
    for key in list(ipo_by_key.keys()):
        ipo_by_key[key] = _enrich_single_row(ipo_by_key[key], register, links)
    for key in list(gmp_by_key.keys()):
        gmp_by_key[key] = _enrich_single_row(gmp_by_key[key], register, links)

    # Subscriptions
    subs: Dict[str, dict] = {}
    if api_bundle.get("allotment") and isinstance(api_bundle["allotment"], dict):
        for item in api_bundle["allotment"].get("items") or []:
            if isinstance(item, dict) and item.get("slug"):
                slug = str(item["slug"])
                sub_val = _num(item.get("subscribed_times") or item.get("subscription"))
                if sub_val is not None:
                    subs[slug] = {"name": clean_company_name(item.get("ipo_name") or ""), "slug": slug, "subscription": sub_val, "source": "api"}

    for slug, row in (cache.get("subscriptions") or {}).items():
        if isinstance(row, dict) and str(slug) not in subs:
            subs[str(slug)] = {"name": row.get("name") or "", "slug": str(slug), "subscription": _num(row.get("times_subscribed") or row.get("subscription")), "source": "ipoguru"}

    # Track record
    track_record = None
    if accuracy and isinstance(accuracy, dict):
        track_record = {
            "ipos_measured": accuracy.get("ipos_measured", 0),
            "within_5_pct": accuracy.get("within_5_pct", 0),
            "within_10_pct": accuracy.get("within_10_pct", 0),
            "within_10_count": accuracy.get("within_10_count", 0),
        }

    final_gmp = dedup_near_duplicate_rows(list(gmp_by_key.values()))[:MAX_ROWS]
    final_ipos = dedup_near_duplicate_rows(list(ipo_by_key.values()))[:MAX_ROWS]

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

    api_bundle = ipob_api_client.fetch_site_bundle()
    all_ipos = ipob_api_client.fetch_all_ipos()
    accuracy = ipob_api_client.fetch_accuracy()
    current_bridge = fetch_current_bridge()

    if api_bundle is not None:
        print("[IPO DATA] API online: building payload from API with cache fallback")
        payload = merge_api_and_cache(api_bundle, cache, accuracy=accuracy, bridge_data=current_bridge, all_ipos=all_ipos)
    else:
        print("[IPO DATA] API unavailable: falling back to IPOGuru cache")
        payload = build_payload_from_cache_only(cache)

    gmp_rows = payload.get("gmp", [])
    ipo_rows = payload.get("ipos", [])

    if not gmp_rows and not ipo_rows:
        print("[IPO DATA] Both API and cache have no gmp or ipos rows; nothing sent")
        return 0

    print(
        f"[IPO DATA] payload: {len(gmp_rows)} gmp rows, {len(ipo_rows)} ipo rows, "
        f"{len(payload.get('subscriptions', {}))} subscriptions, "
        f"source_note={payload.get('source_note')}"
    )

    # Detailed field counts
    fields = [
        "issue_price", "exchange", "allotment_date_expected", "listing_date_expected",
        "open_date", "close_date", "allotment_date", "listing_date",
        "listing_open", "listing_close", "listing_gain_pct"
    ]
    print(f"\n--- Field Fill Counts across {len(ipo_rows)} IPO rows ---")
    for f in fields:
        cnt = sum(1 for r in ipo_rows if r.get(f) not in (None, ""))
        print(f"  {f:25}: {cnt}/{len(ipo_rows)}")

    print(f"\nFirst 3 IPO rows:")
    for i, r in enumerate(ipo_rows[:3]):
        print(f"[{i+1}] {r.get('name')}: issue_price={r.get('issue_price')}, exchange={r.get('exchange')}, status={r.get('status')}, allot_exp={r.get('allotment_date_expected')}, list_exp={r.get('listing_date_expected')}")

    if args.dry_run:
        print("\n[IPO DATA] --dry-run specified: skipping network post")
        return 0

    url = os.getenv("WORDPRESS_URL")
    user = os.getenv("WORDPRESS_USERNAME")
    password = os.getenv("WORDPRESS_APP_PASSWORD")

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
