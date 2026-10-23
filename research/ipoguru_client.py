"""
IPO Guru Developer API (v2) Client & Local Cache Manager.
Documentation & Specs: https://www.ipoguru.in/api/v2

Hard Rules & Limits (Free Tier Evaluation Plan):
1. Maximum 10 requests/day, 1 request per minute, resets midnight IST.
2. Hard Code Guard: Hard limit of 8 calls/day (leaves 2-4 spare for safety/manual checks).
   Refuses any call if calls_today >= 8 or elapsed time < 60 seconds since last call.
3. Auth: X-API-KEY header from environment variable IPOGURU_API_KEY.
   NEVER print, log, or expose the API key in logs, exceptions, or payloads.
4. Offline Resilience: Publishing and frontend components read ONLY the local cache
   (data/ipoguru_cache.json). If the API fails, limit is reached, or key is missing,
   the pipeline transparently falls back to existing sources and never halts.
5. Primary Source Integrity: Exchange filings (NSE/BSE/SEBI/RHP) remain the canonical
   source for factual article generation. IPO Guru data is used for cross-checks,
   GMP tracking, and category subscription multiples.
6. Attribution: IPO Guru terms require proper attribution when utilizing API data
   (https://www.ipoguru.in/).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
BASE_URL = "https://www.ipoguru.in/api/v2"
DEFAULT_CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "ipoguru_cache.json"

DAILY_CALL_HARD_LIMIT = 8
MIN_GAP_SECONDS = 60

# --------------------------------------------------------------------------------------
# Cache Loading & Atomic Saving
# --------------------------------------------------------------------------------------
def empty_cache() -> Dict[str, Any]:
    return {
        "_meta": {
            "version": "1.0",
            "updated_at": None,
            "last_call_timestamp": None,
            "calls_today": 0,
            "call_date_ist": None,
            "daily_limit": DAILY_CALL_HARD_LIMIT,
            "min_gap_seconds": MIN_GAP_SECONDS,
            "calendar_date_ist": None,        # the day /ipos?status=open last gave us real rows
            "calendar_updated_at": None,
            "ipos_stale_since": None,         # set when a refresh returned nothing; old rows are kept
            "gmp_stale_since": None,
            "last_good_counts": {"gmp": 0, "ipos": 0},
            "source": "IPO Guru Developer API (v2)",
            "attribution_url": "https://www.ipoguru.in/",
            "attribution_notice": "Data cross-referenced with IPO Guru (https://www.ipoguru.in/)."
        },
        "gmp": [],
        "ipos": [],
        "subscriptions": {}
    }


def load_cache(cache_path: Optional[Path] = None) -> Dict[str, Any]:
    path = cache_path or DEFAULT_CACHE_PATH
    if not path.exists():
        return empty_cache()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict) or "_meta" not in data:
                return empty_cache()
            return data
    except Exception as e:
        print(f"[IPOGURU] Warning: failed to read cache ({e}), using default empty cache")
        return empty_cache()


def save_cache(cache_data: Dict[str, Any], cache_path: Optional[Path] = None) -> None:
    path = cache_path or DEFAULT_CACHE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, indent=2, ensure_ascii=False)
    tmp_path.replace(path)


# --------------------------------------------------------------------------------------
# Rate & Daily Budget Hard Guards
# --------------------------------------------------------------------------------------
def get_ist_now(now_dt: Optional[_dt.datetime] = None) -> _dt.datetime:
    if now_dt is not None:
        return now_dt if now_dt.tzinfo else now_dt.replace(tzinfo=IST)
    return _dt.datetime.now(IST)


def can_call_api(cache_data: Dict[str, Any], now_dt: Optional[_dt.datetime] = None) -> Tuple[bool, str]:
    """
    Evaluates whether an API call is permitted under the 8 calls/day and 60s gap guard.
    Resets counter automatically at midnight IST.
    """
    now = get_ist_now(now_dt)
    today_str = now.strftime("%Y-%m-%d")
    meta = cache_data.setdefault("_meta", {})
    
    last_date = meta.get("call_date_ist")
    calls_today = meta.get("calls_today", 0)

    # Midnight IST reset
    if last_date != today_str:
        meta["call_date_ist"] = today_str
        meta["calls_today"] = 0
        calls_today = 0

    if calls_today >= DAILY_CALL_HARD_LIMIT:
        return False, f"Daily limit reached ({calls_today}/{DAILY_CALL_HARD_LIMIT} calls used on {today_str})"

    last_ts_str = meta.get("last_call_timestamp")
    if last_ts_str:
        try:
            last_ts = _dt.datetime.fromisoformat(last_ts_str)
            elapsed = (now - last_ts).total_seconds()
            if elapsed < MIN_GAP_SECONDS:
                wait_time = int(MIN_GAP_SECONDS - elapsed)
                return False, f"Rate limit guard: wait {wait_time}s (< {MIN_GAP_SECONDS}s since last call)"
        except Exception:
            pass

    return True, "OK"


def record_call(cache_data: Dict[str, Any], now_dt: Optional[_dt.datetime] = None) -> None:
    now = get_ist_now(now_dt)
    meta = cache_data.setdefault("_meta", {})
    today_str = now.strftime("%Y-%m-%d")
    
    if meta.get("call_date_ist") != today_str:
        meta["call_date_ist"] = today_str
        meta["calls_today"] = 0

    meta["calls_today"] = meta.get("calls_today", 0) + 1
    meta["last_call_timestamp"] = now.isoformat()
    meta["updated_at"] = now.isoformat()


def _keep_rows(cache_data: Dict[str, Any], key: str, items: List[Dict[str, Any]], now: _dt.datetime) -> bool:
    """
    Store freshly fetched rows, but never let an empty answer wipe good data.

    Returns True when the cache changed. An empty result keeps the previous rows and stamps
    `<key>_stale_since`, so the site can say "as of …" instead of showing n/a.
    """
    meta = cache_data.setdefault("_meta", {})
    if items:
        cache_data[key] = items
        meta[key + "_stale_since"] = None
        meta.setdefault("last_good_counts", {})[key] = len(items)
        return True
    if cache_data.get(key):
        meta[key + "_stale_since"] = meta.get(key + "_stale_since") or now.isoformat()
        print(f"[IPOGURU] Empty /{key} answer: keeping {len(cache_data[key])} previous rows "
              f"(stale since {meta[key + '_stale_since']}).")
    else:
        meta[key + "_stale_since"] = meta.get(key + "_stale_since") or now.isoformat()
        print(f"[IPOGURU] Empty /{key} answer and nothing cached yet.")
    return False


# --------------------------------------------------------------------------------------
# HTTP Client with Secret Masking & Error Suppression
# --------------------------------------------------------------------------------------
def http_get_ipoguru(
    endpoint: str,
    api_key: str,
    timeout: int = 12,
    opener: Optional[Any] = None
) -> Optional[Dict[str, Any]]:
    """
    Performs a safe GET request to https://www.ipoguru.in/api/v2.
    NEVER logs or displays the api_key.
    """
    if not api_key or not api_key.strip():
        print("[IPOGURU] No API key provided; skipping API call.")
        return None

    url = f"{BASE_URL}/{endpoint.lstrip('/')}"
    headers = {
        "User-Agent": "IPO-Bulletin-Engine/1.0",
        "Accept": "application/json",
        "X-API-KEY": api_key.strip()
    }
    
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        if opener is not None:
            res = opener(req, timeout=timeout)
        else:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                content = response.read().decode("utf-8")
                return json.loads(content)
        if isinstance(res, (dict, list)):
            return res if isinstance(res, dict) else {"data": res}
        return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # Never print headers or query params
        safe_endpoint = endpoint.split("?")[0]
        if e.code == 429:
            print(f"[IPOGURU] HTTP 429 Rate Limited on /{safe_endpoint}. Using cache.")
        elif e.code == 402:
            print(f"[IPOGURU] HTTP 402 Plan Scope Limit on /{safe_endpoint}. Using cache.")
        elif e.code == 401 or e.code == 403:
            print(f"[IPOGURU] HTTP {e.code} Authentication Error on /{safe_endpoint}. Verify IPOGURU_API_KEY secret.")
        else:
            print(f"[IPOGURU] HTTP {e.code} on /{safe_endpoint}.")
        return None
    except Exception as e:
        safe_endpoint = endpoint.split("?")[0]
        print(f"[IPOGURU] Request failed for /{safe_endpoint}: {type(e).__name__}")
        return None


# --------------------------------------------------------------------------------------
# Orchestration: Synchronize Cache within Budget
# --------------------------------------------------------------------------------------
def sync_ipoguru(
    api_key: Optional[str] = None,
    cache_path: Optional[Path] = None,
    detail_slugs: Optional[List[str]] = None,
    now_dt: Optional[_dt.datetime] = None,
    opener: Optional[Any] = None,
    wait_between_calls: bool = False,
    sleeper: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Sync the IPO Guru cache within the 8 calls/day and 60 s guards.

    Order (2.0.0, N8): the calendar day's first call is /ipos?status=open — lot size, dates and
    issue size only exist there — and only then /gmp?status=open. An empty answer never replaces
    good rows; it stamps `<key>_stale_since` instead. `wait_between_calls` lets one scheduled run
    make both calls by sleeping out the 60 s guard rather than skipping the second.
    """
    cache = load_cache(cache_path)
    key = api_key or os.getenv("IPOGURU_API_KEY", "")

    if not key:
        print("[IPOGURU] Secret IPOGURU_API_KEY is unset. Retaining existing cache.")
        return cache

    meta = cache.setdefault("_meta", {})
    today = get_ist_now(now_dt).strftime("%Y-%m-%d")
    sleeper = sleeper or time.sleep
    clock = get_ist_now(now_dt)          # advances when we sleep, so the guard sees real time

    def allowed_now() -> Tuple[bool, str]:
        nonlocal clock
        allowed, reason = can_call_api(cache, clock)
        if allowed or not wait_between_calls or "wait" not in reason:
            return allowed, reason
        try:
            seconds = int(re.search(r"wait (\d+)s", reason).group(1)) + 2
        except Exception:
            return allowed, reason
        print(f"[IPOGURU] Waiting {seconds}s for the 60 s rate guard...")
        sleeper(seconds)
        clock = clock + _dt.timedelta(seconds=seconds)
        return can_call_api(cache, clock)

    # Step 1: the calendar, once per IST day, before the GMP-only refresh.
    if meta.get("calendar_date_ist") != today:
        allowed, reason = allowed_now()
        if not allowed:
            print(f"[IPOGURU] Deferred calendar fetch (first of the day): {reason}")
        else:
            print("[IPOGURU] Fetching open IPO listings (/ipos?status=open)...")
            ipos_res = http_get_ipoguru("ipos?status=open", key, opener=opener)
            if ipos_res and isinstance(ipos_res, dict):
                record_call(cache, clock)
                items = ipos_res.get("data") if isinstance(ipos_res.get("data"), list) else []
                if _keep_rows(cache, "ipos", items, clock):
                    meta["calendar_date_ist"] = today
                    meta["calendar_updated_at"] = clock.isoformat()
                    print(f"[IPOGURU] Successfully cached {len(items)} IPO listings.")
                save_cache(cache, cache_path)
    else:
        print(f"[IPOGURU] Calendar already fetched today ({meta.get('calendar_updated_at')}).")

    # Step 2: GMP, the highest-frequency number.
    allowed, reason = allowed_now()
    if not allowed:
        print(f"[IPOGURU] Skip GMP sync: {reason}")
        return cache

    print("[IPOGURU] Fetching live GMP data (/gmp?status=open)...")
    gmp_res = http_get_ipoguru("gmp?status=open", key, opener=opener)
    if gmp_res and isinstance(gmp_res, dict):
        record_call(cache, clock)
        items = gmp_res.get("data") if isinstance(gmp_res.get("data"), list) else []
        _keep_rows(cache, "gmp", items, clock)
        if items:
            print(f"[IPOGURU] Successfully cached {len(items)} GMP records.")
        save_cache(cache, cache_path)

    # Step 3: detail/subscription calls for specific slugs (max 3).
    if detail_slugs:
        subs = cache.setdefault("subscriptions", {})
        for slug in detail_slugs[:3]:
            allowed, reason = allowed_now()
            if not allowed:
                print(f"[IPOGURU] Halting detail calls for '{slug}': {reason}")
                break
            print(f"[IPOGURU] Fetching detail/subscription for '{slug}'...")
            detail_res = http_get_ipoguru(f"ipos/{slug}", key, opener=opener)
            if detail_res and isinstance(detail_res, dict):
                record_call(cache, clock)
                subs[slug] = detail_res.get("data", detail_res)
                save_cache(cache, cache_path)

    return cache

    meta = cache.setdefault("_meta", {})
    today = get_ist_now(now_dt).strftime("%Y-%m-%d")
    sleeper = sleeper or time.sleep

    # Step 1: the calendar FIRST, once per IST day, before the GMP-only refresh.
    #
    # Lot size, dates and issue size live on /ipos rows, and that call was the one being skipped
    # (the cache showed calls_today 2 with a GMP call only), so every card lost them. One calendar
    # call a day is enough: the rows carry the whole issue, not just today's numbers.
    if meta.get("calendar_date_ist") != today:
        allowed, reason = _wait_for_gap(cache, now_dt, wait_between_calls, sleeper)
        if not allowed:
            print(f"[IPOGURU] Deferred calendar fetch (first of the day): {reason}")
        else:
            print("[IPOGURU] Fetching open IPO listings (/ipos?status=open)...")
            ipos_res = http_get_ipoguru("ipos?status=open", key, opener=opener)
            if ipos_res and isinstance(ipos_res, dict):
                record_call(cache, now_dt)
                items = ipos_res.get("data") if isinstance(ipos_res.get("data"), list) else []
                if _keep_rows(cache, "ipos", items, get_ist_now(now_dt)):
                    meta["calendar_date_ist"] = today
                    meta["calendar_updated_at"] = get_ist_now(now_dt).isoformat()
                    print(f"[IPOGURU] Successfully cached {len(items)} IPO listings.")
                save_cache(cache, cache_path)
    else:
        print(f"[IPOGURU] Calendar already fetched today ({meta.get('calendar_updated_at')}).")

    # Step 2: GMP, the highest-frequency number.
    allowed, reason = _wait_for_gap(cache, now_dt, wait_between_calls, sleeper)
    if not allowed:
        print(f"[IPOGURU] Skip GMP sync: {reason}")
        return cache

    print("[IPOGURU] Fetching live GMP data (/gmp?status=open)...")
    gmp_res = http_get_ipoguru("gmp?status=open", key, opener=opener)
    if gmp_res and isinstance(gmp_res, dict):
        record_call(cache, now_dt)
        items = gmp_res.get("data") if isinstance(gmp_res.get("data"), list) else []
        _keep_rows(cache, "gmp", items, get_ist_now(now_dt))
        if items:
            print(f"[IPOGURU] Successfully cached {len(items)} GMP records.")
        save_cache(cache, cache_path)

    # Step 3: Detail/Subscription calls for specific slugs (up to max remaining budget)
    if detail_slugs:
        subs = cache.setdefault("subscriptions", {})
        for slug in detail_slugs[:3]:  # max 3 detail calls per instruction
            allowed, reason = can_call_api(cache, now_dt)
            if not allowed:
                print(f"[IPOGURU] Halting detail calls for '{slug}': {reason}")
                break
            print(f"[IPOGURU] Fetching detail/subscription for '{slug}'...")
            detail_res = http_get_ipoguru(f"ipos/{slug}", key, opener=opener)
            if detail_res and isinstance(detail_res, dict):
                record_call(cache, now_dt)
                subs[slug] = detail_res.get("data", detail_res)
                save_cache(cache, cache_path)

    return cache


# --------------------------------------------------------------------------------------
# Read-Only Helpers for Publishing & Live Trackers
# --------------------------------------------------------------------------------------
def get_cached_gmp(cache_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    cache = load_cache(cache_path)
    return cache.get("gmp", [])


def get_cached_ipos(cache_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    cache = load_cache(cache_path)
    return cache.get("ipos", [])


def get_cached_subscriptions(cache_path: Optional[Path] = None) -> Dict[str, Any]:
    cache = load_cache(cache_path)
    return cache.get("subscriptions", {})


def get_cache_metadata(cache_path: Optional[Path] = None) -> Dict[str, Any]:
    cache = load_cache(cache_path)
    return cache.get("_meta", {})
