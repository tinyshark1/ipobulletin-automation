"""
Posts-per-run pacing under a hard daily cap (DAILY_POST_CAP, default 10 per IST day).

The cap is spread across the hourly publish schedule: daytime hours (08:00-20:59 IST) carry twice the weight of
night hours, and a run may publish what is due by the end of its hour minus what is already out today (at most
MAX_CATCHUP_PER_RUN, so a missed run is caught up gently). Once the cap is reached the run publishes nothing
(publish.yml then skips generation entirely). Every post still goes through the quality gate, the 48-hour
same-company rule, the primary-source rule and the text / image budgets in run_pipeline.py; this only sets the
ceiling, it never forces a post. There is no automatic breaking-news exception: publish_now.py (manual) is
the only way past the cap.

Today's count comes from data/published.db (published_at is UTC, written by content.dedup.record_published),
which the publish workflow commits after every run.

    python -m content.publish_pace          # prints the number of posts for this run (used by publish.yml)
"""
from __future__ import annotations

import datetime as _dt
import math
import os
import sqlite3
import sys
from pathlib import Path

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
DB = Path(__file__).resolve().parent.parent / "data" / "published.db"
MAX_CATCHUP_PER_RUN = 3


def daily_cap() -> int:
    try:
        return max(0, int(os.getenv("DAILY_POST_CAP") or 10))
    except ValueError:
        return 10


def hour_weight(hour: int) -> int:
    return 2 if 8 <= hour <= 20 else 1


DAY_WEIGHT = sum(hour_weight(h) for h in range(24))


def due_by_end_of_hour(now_ist: _dt.datetime, cap: int) -> int:
    """Share of the daily cap due by the end of the current IST hour (weighted, rounded up)."""
    done_weight = sum(hour_weight(h) for h in range(now_ist.hour + 1))
    return min(cap, math.ceil(cap * done_weight / DAY_WEIGHT))


def posts_today(now_ist: _dt.datetime, db: Path = DB) -> int:
    start_utc = now_ist.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(_dt.timezone.utc)
    try:
        con = sqlite3.connect(str(db))
        try:
            row = con.execute("SELECT COUNT(*) FROM published_articles WHERE published_at >= ?",
                              (start_utc.strftime("%Y-%m-%d %H:%M:%S"),)).fetchone()
        finally:
            con.close()
        return int(row[0] or 0)
    except Exception:
        return -1                                     # unknown


def posts_for_run(now: _dt.datetime = None, db: Path = DB) -> tuple:
    """(posts allowed this run, explanation)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    cap = daily_cap()
    done = posts_today(now_ist, db)
    if done < 0:
        n = 1 if cap else 0
        return n, f"IST {now_ist:%H:%M}: post count unavailable -> {n} (cap {cap}/day)"
    due = due_by_end_of_hour(now_ist, cap)
    n = max(0, min(MAX_CATCHUP_PER_RUN, due - done, cap - done))
    note = f"IST {now_ist:%H:%M}: {done} posted today, {due} due by {now_ist.hour:02d}:59 (cap {cap}/day) -> {n}"
    return n, note + (" (daily cap reached)" if done >= cap else "")


if __name__ == "__main__":
    n, why = posts_for_run()
    print(why, file=sys.stderr)
    print(n)
