"""N18 Stage 5 tests: update-slot fallback to new-article in content/publish_pace.py.

Covers the four scenarios the order asked for:
  1. Update due (update slot, update_due=True)        -> "update" mode
  2. Update not due, under cap (update_due=False)     -> "regular" fallback
  3. Update not due, at cap (new posts maxed)         -> "" (nothing)
  4. After 20:30 IST cutoff                            -> "" (outside window)
"""
import datetime as _dt
import json
import sqlite3
from pathlib import Path

import pytest

from content import publish_pace as pace


IST = pace.IST


def at(h, m=7, day=24):
    """IST datetime helper.  Defaults to day 24 (N18 date) so log dates line up."""
    return _dt.datetime(2026, 10, day, h, m, tzinfo=IST)


def db_with(tmp_path, utc_times):
    db = tmp_path / "published.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, published_at TIMESTAMP)")
    con.executemany("INSERT INTO published_articles (published_at) VALUES (?)", [(t,) for t in utc_times])
    con.commit()
    con.close()
    return db


def _write_log(path, entries):
    """Write JSONL log entries: list of (at_str, status)."""
    lines = [json.dumps({"at": a, "wp_id": 1, "title": "t", "status": s}) for a, s in entries]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


@pytest.fixture(autouse=True)
def _pace_env(monkeypatch, tmp_path):
    """Clear publish env vars; point PUBLISH_LOG at a temp file."""
    for k in ("DAILY_POST_CAP", "CAP_EXEMPT_PER_DAY", "MIN_GAP_MINUTES",
              "PUBLISH_START_HOUR", "PUBLISH_END_HOUR", "GITHUB_EVENT_NAME",
              "FORCE_PUBLISH", "CATCHUP_POSTS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(pace, "PUBLISH_LOG", tmp_path / "publish_log.jsonl")


# ------------------------------------------------------------------
# slot() tests
# ------------------------------------------------------------------

def test_update_due_returns_update_mode(tmp_path):
    """Hour 14 (update slot), update due=True -> 'update' mode."""
    db = db_with(tmp_path, [])
    now = at(14, 0)
    mode, why = pace.slot(now, db=db, current_batch_count=1, update_due=True)
    assert mode == "update"
    assert "update slot" in why


def test_update_not_due_under_cap_returns_regular(tmp_path):
    """Hour 14 (update slot), update not due, under new-post cap -> falls back to 'regular'."""
    db = db_with(tmp_path, [])
    now = at(14, 0)
    mode, why = pace.slot(now, db=db, current_batch_count=1, update_due=False)
    assert mode == "regular"
    assert "new posts today" in why


def test_update_not_due_at_cap_returns_empty(tmp_path, monkeypatch):
    """Hour 14 (update slot), update not due, new-post cap reached -> nothing."""
    db = db_with(tmp_path, [])
    log = pace.PUBLISH_LOG
    _write_log(log, [("2026-10-24T10:00:00+05:30", "regular")])
    monkeypatch.setenv("MAX_NEW_POSTS", "1")
    monkeypatch.setenv("CAP_EXEMPT_PER_DAY", "0")
    now = at(14, 0)
    mode, why = pace.slot(now, db=db, current_batch_count=1, update_due=False)
    assert mode == ""
    assert "max new posts" in why.lower()


def test_after_2030_returns_empty(tmp_path):
    """20:31 IST — strict cutoff, nothing allowed."""
    db = db_with(tmp_path, [])
    now = at(20, 31)
    mode, why = pace.slot(now, db=db, current_batch_count=1)
    assert mode == ""
    assert "outside the publishing window" in why


# ------------------------------------------------------------------
# posts_for_run() tests
# ------------------------------------------------------------------

def test_posts_for_run_update_due(tmp_path):
    """Update slot, update due -> 1 post, 'update' mode."""
    db = db_with(tmp_path, [])
    now = at(14, 0)
    n, why = pace.posts_for_run(now, db=db, update_due=True)
    assert n == 1
    assert "[update]" in why


def test_posts_for_run_update_not_due_under_cap(tmp_path):
    """Update slot, no update due, under cap -> 1 post, 'regular' mode."""
    db = db_with(tmp_path, [])
    now = at(14, 0)
    n, why = pace.posts_for_run(now, db=db, update_due=False)
    assert n == 1
    assert "[regular]" in why


def test_posts_for_run_update_not_due_at_cap(tmp_path, monkeypatch):
    """Update slot, no update due, at cap -> 0 posts."""
    db = db_with(tmp_path, [])
    log = pace.PUBLISH_LOG
    _write_log(log, [("2026-10-24T10:00:00+05:30", "regular")])
    monkeypatch.setenv("MAX_NEW_POSTS", "1")
    monkeypatch.setenv("CAP_EXEMPT_PER_DAY", "0")
    now = at(14, 0)
    n, why = pace.posts_for_run(now, db=db, update_due=False)
    assert n == 0


def test_posts_for_run_after_2030(tmp_path):
    """After 20:30 IST -> 0 posts."""
    db = db_with(tmp_path, [])
    now = at(20, 31)
    n, why = pace.posts_for_run(now, db=db)
    assert n == 0
