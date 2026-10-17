"""
Even pacing under a daily cap per IST calendar day (Asia/Kolkata midnight to midnight; owner approved).

  * DAILY_POST_CAP (default 14) regular posts per IST day across 14 hourly slots (07:07-20:07 IST).
  * MAX_NEW_POSTS (default 8) brand-new articles at peak reader times; remaining slots dedicated to
    living-article updates (or evergreen explainers if no update is due).
  * Publishing window PUBLISH_START_HOUR..PUBLISH_END_HOUR IST (default 07:00-21:00); strict cutoff:
    zero posts after 20:30 IST per Raj & Claude orders.
  * At most one post per run and at least MIN_GAP_MINUTES (default 55, i.e. ~1 hourly run) since the last
    published post, so the slots spread across the day instead of being used up by noon.
  * Breaking-news allowance: up to CAP_EXEMPT_PER_DAY (default 2) extra posts per IST day once the cap is
    reached, only for an IPO article with a new hard fact (allotment out, listing result, final subscription,
    price band announced; quality/publish_rules.py). They are logged as "cap-exempt" in data/publish_log.jsonl.

Every post still goes through the quality gate, the 48-hour same-company rule, the primary-source rule and the
text / image budgets in run_pipeline.py; pacing only sets the ceiling. Counts come from data/published.db
(published_at is UTC, written by content.dedup.record_published), which the publish workflow commits after
every run. Stdlib only, so publish.yml can run it before installing anything.

    python -m content.publish_pace          # prints 0 or 1: posts allowed this run (used by publish.yml)
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import sqlite3
import sys
from pathlib import Path

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "published.db"
PUBLISH_LOG = ROOT / "data" / "publish_log.jsonl"

# 14 hourly slots across 07:07–20:07 IST (8 NEW articles, 6 living-article updates)
SLOT_TIMETABLE = {
    7: {"type": "new", "desc": "Morning brief: IPOs opening/closing today, overnight global IPO news"},
    8: {"type": "new", "desc": "GMP + what to watch today (pre-market)"},
    9: {"type": "new", "desc": "Allotment status / listing today"},
    10: {"type": "update", "desc": "Listing-day opening price into living article"},
    11: {"type": "update", "desc": "Day-1/2 subscription so far"},
    12: {"type": "new", "desc": "Lunch read: IPO explainer or analysis (X-Ray style)"},
    13: {"type": "new", "desc": "Mid-day: fresh filings (DRHP/RHP), new price bands"},
    14: {"type": "update", "desc": "Subscription / GMP refresh"},
    15: {"type": "update", "desc": "Listing-day close vs issue price"},
    16: {"type": "update", "desc": "Anchor book / filings follow-up"},
    17: {"type": "new", "desc": "Final subscription numbers of the day"},
    18: {"type": "new", "desc": "Evening analysis: what today's numbers mean for you"},
    19: {"type": "new", "desc": "Tomorrow's IPO calendar + guide"},
    20: {"type": "update", "desc": "Last refresh; nothing after 20:30 IST"},
}


def get_slot_info(hour_ist: int) -> dict:
    """Returns the timetable slot spec for an IST hour (defaulting to 'new' if not mapped)."""
    return SLOT_TIMETABLE.get(hour_ist, {"type": "new", "desc": "General slot"})


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name) or default)
    except ValueError:
        return default


def daily_cap() -> int:
    return max(0, _int_env("DAILY_POST_CAP", 14))


def max_new_posts() -> int:
    return max(0, _int_env("MAX_NEW_POSTS", 8))


def cap_exempt_per_day() -> int:
    return max(0, _int_env("CAP_EXEMPT_PER_DAY", 2))


def min_gap_minutes() -> int:
    return max(0, _int_env("MIN_GAP_MINUTES", 55))


def window() -> tuple:
    return _int_env("PUBLISH_START_HOUR", 7), _int_env("PUBLISH_END_HOUR", 21)


def in_window(now_ist: _dt.datetime) -> bool:
    start, end = window()
    if not (start <= now_ist.hour < end):
        return False
    # Strict cutoff per Raj & Claude orders: nothing after 20:30 IST
    if end <= 21 and (now_ist.hour > 20 or (now_ist.hour == 20 and now_ist.minute > 30)):
        return False
    return True


def ist_day_start_utc(now_ist: _dt.datetime) -> str:
    start = now_ist.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _query(con, sql: str, args: tuple):
    """Runs sql over published posts only: drafts held for review (status "draft") don't count."""
    try:
        where = " AND " if " WHERE " in sql else " WHERE "
        return con.execute(sql + where + "COALESCE(status, 'publish') = 'publish'", args).fetchone()
    except sqlite3.OperationalError:                       # older database without the status column
        return con.execute(sql, args).fetchone()


def posts_today(now_ist: _dt.datetime, db: Path = DB) -> int:
    """Posts published since IST midnight (all of them, cap-exempt included); -1 when unknown."""
    try:
        con = sqlite3.connect(str(db))
        try:
            row = _query(con, "SELECT COUNT(*) FROM published_articles WHERE published_at >= ?",
                         (ist_day_start_utc(now_ist),))
        finally:
            con.close()
        return int(row[0] or 0)
    except Exception:
        return -1


def last_post_at(db: Path = DB):
    """UTC datetime of the newest published post, or None."""
    try:
        con = sqlite3.connect(str(db))
        try:
            row = _query(con, "SELECT MAX(published_at) FROM published_articles", ())
        finally:
            con.close()
        if row and row[0]:
            return _dt.datetime.fromisoformat(str(row[0])[:19]).replace(tzinfo=_dt.timezone.utc)
    except Exception:
        pass
    return None


def exempt_today(now_ist: _dt.datetime, log: Path = None) -> int:
    """Cap-exempt posts published this IST day (data/publish_log.jsonl)."""
    log = log or PUBLISH_LOG
    day = now_ist.astimezone(IST).date().isoformat()
    n = 0
    try:
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("status") == "cap-exempt" and str(row.get("at", "")).startswith(day):
                n += 1
    except OSError:
        pass
    return n


def new_posts_today(now_ist: _dt.datetime, log: Path = None, db: Path = None) -> int:
    """Counts brand-new articles published today (excluding living-article updates)."""
    log = log or PUBLISH_LOG
    day = now_ist.astimezone(IST).date().isoformat()
    n_updates = 0
    try:
        if log.exists():
            for line in log.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("status") == "living-update" and str(row.get("at", "")).startswith(day):
                    n_updates += 1
    except Exception:
        pass
    total = posts_today(now_ist, db or DB)
    if total < 0:
        return 0
    return max(0, total - n_updates)


def can_publish_new_post(now_ist: _dt.datetime, log: Path = None, db: Path = None) -> bool:
    """Returns True if under the MAX_NEW_POSTS cap (default 8 new articles/day)."""
    return new_posts_today(now_ist, log, db) < max_new_posts()


def log_published(title: str, wp_id, status: str, reason: str = "", log: Path = None,
                  now: _dt.datetime = None) -> None:
    """One line per published post: status "regular" or "cap-exempt" (with the hard fact that allowed it)."""
    log = log or PUBLISH_LOG
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        at = (now or _dt.datetime.now(IST)).astimezone(IST).isoformat(timespec="seconds")
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": at, "wp_id": wp_id, "title": title, "status": status, "reason": reason},
                               ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[PACE] could not write publish log: {type(e).__name__}")


def catchup_enabled() -> bool:
    return os.getenv("CATCHUP_POSTS", "off").lower() in ("1", "on", "true", "yes")


def slot(now: _dt.datetime = None, db: Path = None, log: Path = None, current_batch_count: int = 0) -> tuple:
    """(mode, explanation): mode is "regular", "cap-exempt" (breaking news only) or "" (nothing this run)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    db = db or DB
    start, end = window()
    is_manual = (os.getenv("FORCE_PUBLISH") == "1" or os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch") and os.getenv("WATCHDOG_TRIGGER") != "1" and os.getenv("FORCE_PUBLISH") != "0"
    if not is_manual and not in_window(now_ist):
        return "", f"IST {now_ist:%H:%M}: outside the publishing window {start:02d}:00-{end:02d}:00"
    if current_batch_count == 0:
        last = last_post_at(db)
        if last is not None:
            gap = (now_ist - last).total_seconds() / 60
            gap_threshold = 5 if is_manual else min_gap_minutes()
            if gap < gap_threshold:
                return "", f"IST {now_ist:%H:%M}: last post {gap:.0f} min ago (min gap {gap_threshold} min)"
    done = posts_today(now_ist, db)
    if done < 0:
        return "regular", f"IST {now_ist:%H:%M}: post count unavailable -> 1"
    exempt = exempt_today(now_ist, log)
    regular = done - exempt
    cap = daily_cap()
    if regular < cap:
        if not is_manual:
            max_allowed_by_hour = min(cap, max(0, now_ist.hour - start) + 1)
            if regular >= max_allowed_by_hour:
                return "", f"IST {now_ist:%H:%M}: on pace for hour {now_ist.hour:02d} ({regular}/{max_allowed_by_hour} allowed by this hour)"
        return "regular", f"IST {now_ist:%H:%M}: {regular}/{cap} regular posts today -> 1"
    if exempt < cap_exempt_per_day():
        return "cap-exempt", (f"IST {now_ist:%H:%M}: daily cap {cap} reached; breaking news only "
                              f"({exempt}/{cap_exempt_per_day()} cap-exempt used)")
    return "", f"IST {now_ist:%H:%M}: daily cap {cap} + {cap_exempt_per_day()} cap-exempt reached"


def posts_for_run(now: _dt.datetime = None, db: Path = None, log: Path = None) -> tuple:
    """(posts allowed this run: 0, 1, or 2, explanation)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    mode, why = slot(now_ist, db, log)
    if not mode:
        return 0, why + (f" [{mode}]" if mode else "")
    if catchup_enabled():
        cap = daily_cap()
        done = posts_today(now_ist, db or DB)
        exempt = exempt_today(now_ist, log or PUBLISH_LOG)
        regular = max(0, done - exempt)
        remaining = max(0, cap - regular)
        start, end = window()
        max_allowed_by_hour = min(cap, max(0, now_ist.hour - start) + 1)
        if remaining >= 2 and regular < max_allowed_by_hour - 1:
            return 2, why.replace("-> 1", f"-> 2 (catch-up: {regular}/{max_allowed_by_hour} by hour {now_ist.hour:02d})") + f" [{mode}]"
    return 1, why + (f" [{mode}]" if mode else "")


if __name__ == "__main__":
    n, why = posts_for_run()
    print(why, file=sys.stderr)
    print(n)
