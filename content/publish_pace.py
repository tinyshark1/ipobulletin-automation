"""
Posts-per-run pacing with catch-up after missed runs (e.g. a GitHub Actions outage).

Normal: 2 posts per run 08:00-20:59 IST, 1 otherwise. If the IST day is behind its pro-rata share of the daily
target (DAILY_POST_TARGET, default 24), the run may publish up to MAX_CATCHUP_PER_RUN (3). Every post still goes
through the quality gate, the near-duplicate check and the text / image budgets in run_pipeline.py; this only
raises the ceiling, it never forces a post.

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


def daily_target() -> int:
    try:
        return max(1, int(os.getenv("DAILY_POST_TARGET") or 24))
    except ValueError:
        return 24


def base_posts(now_ist: _dt.datetime) -> int:
    return 2 if 8 <= now_ist.hour <= 20 else 1


def expected_by_now(now_ist: _dt.datetime, target: int) -> int:
    """Pro-rata share of the daily target for the time of day (rounded down: no catch-up for a few minutes)."""
    minutes = now_ist.hour * 60 + now_ist.minute
    return math.floor(target * minutes / 1440)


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
        return -1                                     # unknown: no catch-up


def posts_for_run(now: _dt.datetime = None, db: Path = DB) -> tuple:
    """(posts allowed this run, explanation)."""
    now_ist = (now or _dt.datetime.now(IST)).astimezone(IST)
    base = base_posts(now_ist)
    done = posts_today(now_ist, db)
    target = daily_target()
    want = expected_by_now(now_ist, target)
    if done < 0:
        return base, f"IST {now_ist:%H:%M}: post count unavailable -> {base}"
    behind = want - done
    n = min(MAX_CATCHUP_PER_RUN, base + behind) if behind > 0 else base
    n = max(base, n)
    note = f"IST {now_ist:%H:%M}: {done} posted today, {want} expected by now (target {target}/day)"
    return n, note + (f", behind by {behind} -> catch-up {n}" if n > base else f" -> {n}")


if __name__ == "__main__":
    n, why = posts_for_run()
    print(why, file=sys.stderr)
    print(n)
