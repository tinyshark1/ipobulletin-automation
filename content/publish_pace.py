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


DEFAULT_DUAL_HOURS = "20,21,22,23"


def dual_hours() -> set:
    """IST hours that publish BOTH a living update and a new post in the same run.

    Defaults to the evening block 20,21,22,23 (owner instruction: "20.07 and update too, 21.07 post
    and update, 22.07 post and update, 23.07 must also be a publish and update"). Set the
    DUAL_SLOT_HOURS env var to change it, or to "off"/"none"/"-" to disable dual slots entirely.
    """
    raw = os.getenv("DUAL_SLOT_HOURS")
    if raw is None:
        raw = DEFAULT_DUAL_HOURS
    if raw.strip().lower() in ("off", "none", "-"):
        return set()
    hours = set()
    for part in raw.replace(" ", "").split(","):
        if part.isdigit() and 0 <= int(part) <= 23:
            hours.add(int(part))
    return hours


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


def count_logged_today(now_ist: _dt.datetime, log: Path = None) -> dict:
    """Counts entries in data/publish_log.jsonl for today (IST): living-update, regular, cap-exempt."""
    log = log or PUBLISH_LOG
    day = now_ist.astimezone(IST).date().isoformat()
    counts = {"living-update": 0, "regular": 0, "cap-exempt": 0}
    try:
        if log.exists():
            for line in log.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                st = row.get("status")
                at_val = str(row.get("at", ""))
                if at_val.startswith(day) and st in counts:
                    counts[st] += 1
    except OSError:
        pass
    counts["new_posts"] = counts["regular"] + counts["cap-exempt"]
    counts["total"] = counts["new_posts"] + counts["living-update"]
    return counts


def updates_today(now_ist: _dt.datetime, log: Path = None) -> int:
    """Living-article updates published this IST day directly from publish_log.jsonl."""
    return count_logged_today(now_ist, log)["living-update"]


def exempt_today(now_ist: _dt.datetime, log: Path = None) -> int:
    """Cap-exempt posts published this IST day directly from publish_log.jsonl."""
    return count_logged_today(now_ist, log)["cap-exempt"]


def new_posts_today(now_ist: _dt.datetime, log: Path = None, db: Path = None) -> int:
    """Counts brand-new articles published today (regular + cap-exempt).
    Counted directly from data/publish_log.jsonl so DB and log cannot drift.
    Falls back to published.db only when the log is missing or has 0 records today."""
    counts = count_logged_today(now_ist, log)
    if counts["total"] > 0:
        return counts["new_posts"]
    total = posts_today(now_ist, db or DB)
    return max(0, total) if total >= 0 else 0


def can_publish_new_post(now_ist: _dt.datetime, log: Path = None, db: Path = None) -> bool:
    """Returns True if under the MAX_NEW_POSTS cap (default 8 new articles/day)."""
    return new_posts_today(now_ist, log, db) < max_new_posts()


def log_published(title: str, wp_id, status: str, reason: str = "", log: Path = None,
                  now: _dt.datetime = None) -> None:
    """One line per published post: status "regular", "update", "living-update", or "cap-exempt"."""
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
    """(mode, explanation): mode is "regular", "update", "cap-exempt" (breaking news only) or "" (nothing this run)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    db = db or DB
    log = log or PUBLISH_LOG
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

    # Read slot timetable for this hour
    slot_info = get_slot_info(now_ist.hour)
    slot_type = slot_info.get("type", "new")
    slot_desc = slot_info.get("desc", "")

    # Total posts today across all types
    counts = count_logged_today(now_ist, log)
    db_done = posts_today(now_ist, db)
    if db_done < 0 and counts["total"] == 0:
        return ("update" if slot_type == "update" else "regular"), f"IST {now_ist:%H:%M}: post count unavailable -> 1"

    total_today = max(counts["total"], db_done) if db_done >= 0 else counts["total"]
    exempt = counts["cap-exempt"] if counts["total"] > 0 else exempt_today(now_ist, log)

    if counts["total"] > 0:
        new_today = counts["new_posts"]
    else:
        new_slots_elapsed = sum(1 for h in range(start, now_ist.hour) if get_slot_info(h).get("type") == "new")
        new_today = min(total_today, new_slots_elapsed)


    cap = daily_cap()
    if total_today >= cap:
        if exempt < cap_exempt_per_day():
            return "cap-exempt", f"IST {now_ist:%H:%M}: daily cap {cap} reached; breaking news only ({exempt}/{cap_exempt_per_day()} cap-exempt used)"
        return "", f"IST {now_ist:%H:%M}: daily cap {cap} + {cap_exempt_per_day()} cap-exempt reached"

    # Evening "post + update" hours (DUAL_SLOT_HOURS): the first call of a run returns "dual" so the
    # pipeline does one living update and then one new post; the follow-up call (current_batch_count >= 1)
    # returns the new-post half explicitly, because hours like 20 are timetable-typed "update".
    if now_ist.hour in dual_hours():
        if current_batch_count == 0:
            if new_today < max_new_posts():
                return "dual", f"IST {now_ist:%H:%M}: dual slot ({slot_desc}) -> update + 1 new post"
            return "update", f"IST {now_ist:%H:%M}: dual slot, update half only (new cap {max_new_posts()} reached)"
        if new_today < max_new_posts():
            return "regular", f"IST {now_ist:%H:%M}: dual slot new-post half ({slot_desc}) -> 1"
        return "", f"IST {now_ist:%H:%M}: dual slot new-post half skipped (new cap {max_new_posts()} reached)"

    # Slot type: "update" slot -> living article update only
    if slot_type == "update":
        return "update", f"IST {now_ist:%H:%M}: update slot ({slot_desc}) -> 1"

    # Slot type: "new" slot -> living-article updates must NOT consume new-post slots
    new_cap = max_new_posts()
    if not is_manual:
        # Pacing for new posts based on new-post slots elapsed
        new_slots_allowed = min(new_cap, sum(1 for h in range(start, now_ist.hour + 1) if get_slot_info(h).get("type") == "new"))
        if new_today >= new_slots_allowed:
            return "", f"IST {now_ist:%H:%M}: on pace for hour {now_ist.hour:02d} ({new_today}/{new_slots_allowed} new posts allowed by this hour)"

    if new_today < new_cap:
        return "regular", f"IST {now_ist:%H:%M}: {new_today}/{new_cap} new posts today (slot: {slot_desc}) -> 1"

    if exempt < cap_exempt_per_day():
        return "cap-exempt", f"IST {now_ist:%H:%M}: max new posts ({new_cap}) reached; breaking news only ({exempt}/{cap_exempt_per_day()} cap-exempt used)"

    return "", f"IST {now_ist:%H:%M}: max new posts ({new_cap}) reached for the day"




def posts_for_run(now: _dt.datetime = None, db: Path = None, log: Path = None) -> tuple:
    """(posts allowed this run: 0, 1, or 2, explanation)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    mode, why = slot(now_ist, db, log)
    if not mode:
        return 0, why + (f" [{mode}]" if mode else "")
    if mode == "update":
        # Update slots never run catch-up batching
        return 1, why + f" [{mode}]"
    if mode == "dual":
        # Dual slot: one living update followed by one new post in the same run
        return 2, why + f" [{mode}]"
    if catchup_enabled():
        cap = daily_cap()
        counts = count_logged_today(now_ist, log or PUBLISH_LOG)
        total_today = counts["total"] if counts["total"] > 0 else posts_today(now_ist, db or DB)
        new_today = new_posts_today(now_ist, log or PUBLISH_LOG, db or DB)
        new_remaining = max(0, max_new_posts() - new_today)
        total_remaining = max(0, cap - total_today)
        start, end = window()
        max_allowed_by_hour = min(cap, max(0, now_ist.hour - start) + 1)
        if total_remaining >= 2 and new_remaining >= 2 and total_today < max_allowed_by_hour - 1:
            return 2, why.replace("-> 1", f"-> 2 (catch-up: {total_today}/{max_allowed_by_hour} by hour {now_ist.hour:02d}, {new_today}/{max_new_posts()} new)") + f" [{mode}]"
    return 1, why + (f" [{mode}]" if mode else "")



if __name__ == "__main__":
    n, why = posts_for_run()
    print(why, file=sys.stderr)
    print(n)
