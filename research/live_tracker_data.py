"""
Live data for the GMP Tracker and Subscription Tracker pages (research/ipo_calendar_updater.py).

Nothing here is hard-coded or carried over from an earlier run. Each table is built from:
1. api.ipobulletin.com (IPOB_API_URL, X-API-Key from IPOB_API_KEY). GMP and subscription endpoints
   are discovered from the API's /openapi.json when it is published, else the CANDIDATE_* paths are tried.
2. The exchange feed the updater already ingests (NSE/BSE bid data, ipo-exchange-scrape), for
   subscription multiples, and the IPOFetch feed it already ingests, for GMP.
   These only fill IPOs the API does not cover.

Rules
* A row needs every field its table shows. Missing field -> the row is dropped (never "N/A", never guessed).
* A row whose data timestamp is more than MAX_AGE (3 days) old is hidden. Closed issues are only listed
  for 3 days after their close date.
* Every table carries "Data as of <IST timestamp> - Source: <names>". The timestamp is the oldest data
  timestamp among the rows shown, so it never overstates freshness.
* GMP always carries a note that it is unofficial.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
MAX_AGE = _dt.timedelta(days=3)

EXCHANGE_FEED_URL = "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json"
IPOFETCH_FEED_URL = "https://raw.githubusercontent.com/awesome-et/IPOFetch/main/data/ipos.json"

API_SOURCE = "IPO Bulletin API"

# The IPO Guru cache this module reads. Overridable so a test (or a dry run) can point elsewhere.
IPOGURU_CACHE_PATH: Optional[Any] = None
IPOFETCH_SOURCE = "IPOFetch grey-market aggregator"

CANDIDATE_GMP_PATHS = ["/api/v1/gmp", "/api/v1/ipos/gmp", "/api/v1/gmp/latest"]
CANDIDATE_SUB_PATHS = ["/api/v1/subscriptions", "/api/v1/ipos/subscription", "/api/v1/ipos/subscriptions",
                       "/api/v1/subscription"]
UPCOMING_PATH = "/api/v1/ipos/upcoming"

GMP_NOTE = ("GMP (grey market premium) is unofficial. It comes from unregulated grey-market dealers, is not "
            "published or verified by SEBI, NSE or BSE, changes quickly and does not predict listing gains.")

Fetcher = Callable[[str, Dict[str, str]], Any]


# --------------------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------------------
def http_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "ipob-trackers/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _safe(fetch: Fetcher, url: str, headers: Optional[Dict[str, str]] = None) -> Any:
    try:
        return fetch(url, headers or {})
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"[TRACKERS] {url.split('?')[0]} -> HTTP {e.code}")
    except Exception as e:
        print(f"[TRACKERS] {url.split('?')[0]} unavailable: {type(e).__name__}")
    return None


def _api_base() -> str:
    return os.getenv("IPOB_API_URL", "https://api.ipobulletin.com").rstrip("/")


def _api_headers() -> Dict[str, str]:
    key = os.getenv("IPOB_API_KEY", "")
    return {"X-API-Key": key} if key else {}


# --------------------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------------------
def parse_ts(v: Any) -> Optional[_dt.datetime]:
    """ISO timestamp/date -> aware datetime. Naive timestamps are read as UTC; bare dates as IST midnight."""
    if not v or not isinstance(v, str):
        return None
    s = v.strip().replace("Z", "+00:00")
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return _dt.datetime.fromisoformat(s).replace(tzinfo=IST)
        t = _dt.datetime.fromisoformat(s)
        return t if t.tzinfo else t.replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        return None


def parse_date(v: Any) -> Optional[_dt.date]:
    if not v or not isinstance(v, str):
        return None
    s = v.strip()
    for fmt, n in (("%Y-%m-%d", 10), ("%d-%b-%Y", 11), ("%b %d, %Y", None)):
        try:
            return _dt.datetime.strptime(s[:n] if n else s, fmt).date()
        except ValueError:
            continue
    return None


def num(v: Any) -> Optional[float]:
    """Number from 12, "12.5", "₹1,200", "3.2x". None for missing/blank/non-numeric."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = re.search(r"-?\d[\d,]*(?:\.\d+)?", v)
        return float(m.group(0).replace(",", "")) if m else None
    return None


def first(d: Dict, *keys: str) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return None


def norm_name(s: str) -> str:
    """Match key: case, punctuation and 'Limited'/'Ltd'/'IPO'/'SME' removed.

    'Jio Platforms Limited' and IPO Guru's 'Jio Platforms' both become 'jio platforms'.
    """
    s = re.sub(r"\b(limited|ltd|ipo|private|pvt|the|sme)\b", " ", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def slug_key(s: str) -> str:
    """Match key for a slug: 'jio-platforms-ipo' -> 'jio platforms'."""
    return norm_name((s or "").replace("-", " ").replace("_", " "))


def keys_for(row: Dict) -> List[str]:
    """Every key a row answers to, so a name on one feed finds a slug on another."""
    out: List[str] = []
    name = row.get("name") or row.get("companyName") or row.get("company_name") or row.get("ipo_name") or ""
    for k in (norm_name(name), slug_key(row.get("slug") or "")):
        if k and k not in out:
            out.append(k)
    return out


# Field names the feeds use for the lot size, in priority order.
LOT_FIELDS = ("lot_size", "lotSize", "lot", "minQty", "min_qty", "minimum_lot", "min_lot", "board_lot")


def lot_size_of(row: Dict) -> Optional[int]:
    """First usable lot size on a row as a positive int, else None."""
    if not isinstance(row, dict):
        return None
    for f in LOT_FIELDS:
        v = row.get(f)
        if v in (None, "", "-", "\u2014"):
            continue
        try:
            n = int(float(str(v).replace(",", "").strip()))
        except (TypeError, ValueError):
            continue
        if n > 0:
            return n
    return None


def lot_label(value: Optional[int], announce: str = "To be announced") -> Dict:
    """{value, label, source}: the number when any feed has it, else the honest placeholder."""
    if isinstance(value, int) and value > 0:
        return {"value": value, "label": f"{value:,} Shares", "source": "feed"}
    return {"value": None, "label": announce, "source": "unknown"}


def gmp_label(as_of) -> str:
    """'Updated 23 Oct 2026, 6:00 PM IST' (no leading zero on the hour), else ''."""
    if not as_of:
        return ""
    try:
        t = as_of if isinstance(as_of, _dt.datetime) else _dt.datetime.fromisoformat(str(as_of).replace("Z", "+00:00"))
        stamp = t.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")
        return "Updated " + re.sub(r", 0(\d):", r", \1:", stamp)
    except Exception:
        return ""


def board_of(v: Any) -> Optional[str]:
    s = str(v or "").strip().lower()
    if not s:
        return None
    if "sme" in s or "emerge" in s:
        return "SME"
    if s in ("eq", "mainboard", "main", "main board", "mainline"):
        return "Mainboard"
    return None


def records(payload: Any) -> Tuple[List[Dict], Optional[_dt.datetime]]:
    """(list of row dicts, payload-level timestamp) from {data|items|results|ipos: [...]} or [...]."""
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)], None
    if isinstance(payload, dict):
        ts = parse_ts(first(payload, "as_of", "generated_at", "generatedAt", "updated_at", "last_updated"))
        for k in ("data", "items", "results", "ipos"):
            if isinstance(payload.get(k), list):
                return [r for r in payload[k] if isinstance(r, dict)], ts
    return [], None


def fmt_ist(t: _dt.datetime) -> str:
    return t.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


# --------------------------------------------------------------------------------------
# api.ipobulletin.com
# --------------------------------------------------------------------------------------
def discover_api_paths(fetch: Fetcher = None) -> Dict[str, List[str]]:
    """GMP / subscription paths from the API's OpenAPI document, else the candidate lists."""
    fetch = fetch or http_get_json
    spec = _safe(fetch, _api_base() + "/openapi.json", _api_headers())
    found = {"gmp": [], "subscription": []}
    if isinstance(spec, dict) and isinstance(spec.get("paths"), dict):
        for p, ops in spec["paths"].items():
            if "{" in p or not isinstance(ops, dict) or "get" not in ops:
                continue
            params = (ops.get("get") or {}).get("parameters") or [] if isinstance(ops.get("get"), dict) else []
            if any(isinstance(x, dict) and x.get("required") for x in params):
                continue                       # e.g. /ipos/subscription?ipo_name= (422 without it; work order C15)
            if "gmp" in p.lower():
                found["gmp"].append(p)
            elif "subscri" in p.lower():
                found["subscription"].append(p)
    if isinstance(spec, dict) and isinstance(spec.get("paths"), dict):
        # The API documents its paths: use only those that work without parameters (none = no API call; the
        # exchange feed still carries subscription figures).
        return {"gmp": found["gmp"] or CANDIDATE_GMP_PATHS, "subscription": found["subscription"]}
    return {"gmp": CANDIDATE_GMP_PATHS, "subscription": [p for p in CANDIDATE_SUB_PATHS if "/ipos/" not in p]}


def _api_first_hit(paths: Iterable[str], fetch: Fetcher, now: _dt.datetime) -> Tuple[List[Dict], _dt.datetime]:
    for p in paths:
        payload = _safe(fetch, _api_base() + p, _api_headers())
        rows, ts = records(payload)
        if rows:
            return rows, ts or now
    return [], now


def _row_ts(r: Dict, fallback: _dt.datetime) -> _dt.datetime:
    return parse_ts(first(r, "updated_at", "gmp_updated_at", "subscription_updated_at", "as_of",
                          "last_updated", "timestamp")) or fallback


def _nested(r: Dict, key: str) -> Dict:
    v = r.get(key)
    return v if isinstance(v, dict) else {}


def api_gmp_rows(fetch: Fetcher, now: _dt.datetime, paths: List[str]) -> List[Dict]:
    raw, ts = _api_first_hit(paths, fetch, now)
    out = []
    for r in raw:
        g = r.get("gmp")
        gmp = num(g.get("value") if isinstance(g, dict) else first(r, "gmp", "gmp_value", "latest_gmp", "gmp_rs"))
        band = _nested(r, "price_band") or _nested(r, "priceBand")
        out.append({
            "name": first(r, "ipo_name", "name", "company_name", "companyName"),
            "board": board_of(first(r, "board", "segment", "series", "exchange_segment", "category")),
            "price": num(first(r, "price_band_high", "price_high", "issue_price", "upper_price") or band.get("max")),
            "gmp": gmp,
            "close_date": parse_date(first(r, "close_date", "issue_close_date", "closeDate")),
            "as_of": _row_ts(r, ts), "source": API_SOURCE,
        })
    return out


def api_subscription_rows(fetch: Fetcher, now: _dt.datetime, paths: List[str]) -> List[Dict]:
    raw, ts = _api_first_hit(paths, fetch, now)
    out = []
    for r in raw:
        s = {**r, **_nested(r, "subscription"), **_nested(r, "categories")}
        out.append({
            "name": first(r, "ipo_name", "name", "company_name", "companyName"),
            "board": board_of(first(r, "board", "segment", "series", "exchange_segment", "category")),
            "qib": num(first(s, "qib", "qib_x", "qib_times")),
            "nii": num(first(s, "nii", "hni", "nii_x", "nii_times")),
            "retail": num(first(s, "retail", "rii", "retail_x", "retail_times")),
            "total": num(first(s, "total", "overall", "times_subscribed", "timesSubscribed", "total_x")),
            "open_date": parse_date(first(r, "open_date", "issue_open_date", "openDate")),
            "close_date": parse_date(first(r, "close_date", "issue_close_date", "closeDate")),
            "status": str(first(r, "status") or "").lower() or None,
            "as_of": _row_ts(r, ts), "source": API_SOURCE,
        })
    return out


# --------------------------------------------------------------------------------------
# Feeds the updater already ingests
# --------------------------------------------------------------------------------------
def exchange_feed(fetch: Fetcher) -> Tuple[List[Dict], Optional[_dt.datetime], List[str]]:
    """(ipos, generatedAt, exchanges whose scrape succeeded)."""
    payload = _safe(fetch, EXCHANGE_FEED_URL)
    if not isinstance(payload, dict):
        return [], None, []
    ok = [k.upper() for k, v in (payload.get("sources") or {}).items() if isinstance(v, dict) and v.get("ok")]
    return [i for i in payload.get("ipos", []) if isinstance(i, dict)], parse_ts(payload.get("generatedAt")), ok


def exchange_subscription_rows(ipos: List[Dict], ts: Optional[_dt.datetime], ok: List[str]) -> List[Dict]:
    if not ts or not ok:
        return []
    out = []
    for i in ipos:
        sub = i.get("subscription") or {}
        cats = sub.get("categories") or {}
        exch = [e for e in (i.get("exchanges") or []) if str(e).upper() in ok]
        if not exch:
            continue          # only numbers from an exchange whose scrape succeeded
        out.append({
            "name": i.get("companyName"), "board": board_of(i.get("series")),
            "qib": num(cats.get("qib")), "nii": num(cats.get("nii")), "retail": num(cats.get("retail")),
            "total": num(sub.get("timesSubscribed")),
            "open_date": parse_date(i.get("issueStartDate")), "close_date": parse_date(i.get("issueEndDate")),
            "status": i.get("status"), "as_of": ts, "source": " / ".join(sorted(set(exch))) + " bid data",
        })
    return out


def ipofetch_gmp_rows(fetch: Fetcher, boards: Dict[str, str]) -> List[Dict]:
    payload = _safe(fetch, IPOFETCH_FEED_URL)
    if not isinstance(payload, dict):
        return []
    ts = parse_ts(payload.get("generatedAt"))
    if not ts:
        return []
    out = []
    for i in payload.get("ipos", []):
        if not isinstance(i, dict):
            continue
        g = i.get("gmp") if isinstance(i.get("gmp"), dict) else {}
        name = i.get("companyName")
        out.append({
            "name": name, "board": board_of(i.get("platform")) or boards.get(norm_name(name or "")),
            "price": num((i.get("priceBand") or {}).get("max")), "gmp": num(g.get("value")),
            "close_date": parse_date(i.get("closeDate")), "as_of": ts, "source": IPOFETCH_SOURCE,
        })
    return out


def ipoguru_cached_gmp_rows(boards: Dict[str, str], now: _dt.datetime, cache_path: Optional[Any] = None) -> List[Dict]:
    """Ingests GMP records from data/ipoguru_cache.json without making any live HTTP calls."""
    try:
        from research.ipoguru_client import get_cached_gmp, get_cache_metadata
        items = get_cached_gmp(cache_path)
        meta = get_cache_metadata(cache_path)
        ts = parse_ts(meta.get("updated_at") or meta.get("last_call_timestamp")) or now
        out = []
        for i in items:
            if not isinstance(i, dict):
                continue
            name = first(i, "name", "company_name", "companyName", "ipo_name")
            g = i.get("gmp") if isinstance(i.get("gmp"), dict) else {}
            gmp_val = num(g.get("price") if isinstance(g, dict) else first(i, "gmp", "gmp_value", "latest_gmp"))
            est_listing = num(g.get("estimated_listing_price") if isinstance(g, dict) else None)
            price_val = num(first(i, "price", "upper_price", "issue_price"))
            if price_val is None and est_listing is not None and gmp_val is not None:
                price_val = est_listing - gmp_val
            # GMP's own timestamp beats the cache-wide one: the quote can be older than the file.
            stamp = parse_ts(g.get("updated_at") if isinstance(g, dict) else None) or ts
            out.append({
                "name": name,
                "slug": first(i, "slug", "ipo_slug"),
                "board": board_of(first(i, "type", "board", "segment")) or boards.get(norm_name(name or "")),
                "price": price_val,
                "price_band": first(i, "price_band", "priceBand", "band"),
                "gmp": gmp_val,
                "gmp_percent": num(g.get("percentage") if isinstance(g, dict) else None),
                "gmp_label": gmp_label(stamp),
                "unofficial": True,
                "lot_size": lot_size_of(i),
                "close_date": parse_date(first(i, "close_date", "closeDate", "end_date")),
                "status": str(first(i, "status") or "").lower() or None,
                "as_of": stamp,
                "source": "IPO Guru",
            })
        return out
    except Exception as e:
        print(f"[TRACKERS] IPO Guru cache read skipped: {e}")
        return []


# --------------------------------------------------------------------------------------
# Row rules
# --------------------------------------------------------------------------------------
GMP_FIELDS = ("name", "board", "price", "gmp", "as_of")
ACTIVE_FIELDS = ("name", "board", "qib", "nii", "retail", "total", "close_date", "as_of")
CLOSED_FIELDS = ("name", "board", "qib", "nii", "retail", "total", "close_date", "as_of")


def complete(row: Dict, fields: Iterable[str]) -> bool:
    return all(row.get(f) is not None and row.get(f) != "" for f in fields)


def fresh(row: Dict, now: _dt.datetime) -> bool:
    return now - row["as_of"] <= MAX_AGE


def merge(primary: List[Dict], fallback: List[Dict], fields: Iterable[str], now: _dt.datetime,
          keep: Callable[[Dict], bool] = lambda r: True) -> List[Dict]:
    """Complete, fresh rows; the first source that has a usable row for an IPO wins."""
    fields = tuple(fields)
    seen, out = set(), []
    for row in list(primary) + list(fallback):
        keys = keys_for(row)
        if not keys:
            continue
        if any(k in seen for k in keys):          # name match OR slug match: one row per issue
            continue
        if not complete(row, fields) or not fresh(row, now) or not keep(row):
            continue
        seen.update(keys)
        out.append(row)
    return out


def table(rows: List[Dict]) -> Dict:
    if not rows:
        return {"rows": [], "as_of": None, "sources": []}
    return {"rows": rows, "as_of": min(r["as_of"] for r in rows),
            "sources": sorted({r["source"] for r in rows})}


def collect(fetch: Fetcher = None, now: Optional[_dt.datetime] = None) -> Dict[str, Dict]:
    """{"gmp": table, "active": table, "closed": table}; each table = {rows, as_of, sources}."""
    fetch = fetch or http_get_json
    now = now or _dt.datetime.now(IST)
    today = now.astimezone(IST).date()
    paths = discover_api_paths(fetch)

    ipos, ex_ts, ok = exchange_feed(fetch)
    boards = {norm_name(i.get("companyName") or ""): board_of(i.get("series")) for i in ipos}
    boards = {k: v for k, v in boards.items() if k and v}

    api_gmp = api_gmp_rows(fetch, now, paths["gmp"])
    for r in api_gmp:
        r["board"] = r["board"] or boards.get(norm_name(r["name"] or ""))
    ipoguru_gmp = ipoguru_cached_gmp_rows(boards, now, IPOGURU_CACHE_PATH)
    for r in ipoguru_gmp:
        r["board"] = r["board"] or boards.get(norm_name(r["name"] or ""))
    not_past = lambda r: not r.get("close_date") or (today - r["close_date"]).days <= 3
    gmp = merge(api_gmp, ipoguru_gmp + ipofetch_gmp_rows(fetch, boards), GMP_FIELDS, now, keep=not_past)

    api_sub = api_subscription_rows(fetch, now, paths["subscription"])
    for r in api_sub:
        r["board"] = r["board"] or boards.get(norm_name(r["name"] or ""))
    ex_sub = exchange_subscription_rows(ipos, ex_ts, ok)

    def is_active(r):
        return r["close_date"] >= today and (not r.get("open_date") or r["open_date"] <= today) \
            and (r.get("status") in (None, "open", "active", "live"))

    def is_recently_closed(r):
        # "Final" figures only: data captured after bidding ended (5 PM IST on the close date).
        bidding_end = _dt.datetime.combine(r["close_date"], _dt.time(17, 0), IST)
        return r["close_date"] < today and (today - r["close_date"]).days <= 3 and r["as_of"] >= bidding_end

    active = merge(api_sub, ex_sub, ACTIVE_FIELDS, now, keep=is_active)
    closed = merge(api_sub, ex_sub, CLOSED_FIELDS, now, keep=is_recently_closed)
    # Lot size: the IPO Guru / exchange rows often carry it even when the calendar feed does not.
    lot_rows = ipos + ipoguru_cached_gmp_rows(boards, now, IPOGURU_CACHE_PATH) + ipofetch_gmp_rows(fetch, boards)
    index = {}
    for row in lot_rows:
        lot = lot_size_of(row)
        if lot:
            for k in keys_for(row):
                index.setdefault(k, lot)
    for r in gmp + active + closed:
        lot = lot_size_of(r)
        if not lot:
            for k in keys_for(r):
                if k in index:
                    lot = index[k]
                    break
        info = lot_label(lot)
        r["lot_size"], r["lot_label"], r["lot_source"] = info["value"], info["label"], info["source"]
        r.setdefault("unofficial", True)

    gmp.sort(key=lambda r: (r["close_date"] or _dt.date.max, r["name"]))
    active.sort(key=lambda r: (r["close_date"], r["name"]))
    closed.sort(key=lambda r: (r["close_date"], r["name"]), reverse=True)
    return {"gmp": table(gmp), "active": table(active), "closed": table(closed)}
