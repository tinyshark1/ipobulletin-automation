"""Dual slots (DUAL_SLOT_HOURS): designated evening hours publish one living update AND one new post."""
import datetime as _dt
import sqlite3

import pytest

from content import publish_pace as pace

IST = pace.IST


def db_with(tmp_path, utc_times=()):
    db = tmp_path / "published.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, published_at TIMESTAMP)")
    con.executemany("INSERT INTO published_articles (published_at) VALUES (?)", [(t,) for t in utc_times])
    con.commit()
    con.close()
    return db


def at(h, m=7, day=2):
    return _dt.datetime(2026, 11, day, h, m, tzinfo=IST)


def utc(dt):
    return dt.astimezone(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@pytest.fixture(autouse=True)
def pace_env(monkeypatch, tmp_path):
    for k in ("DAILY_POST_CAP", "CAP_EXEMPT_PER_DAY", "MIN_GAP_MINUTES", "PUBLISH_START_HOUR",
              "PUBLISH_END_HOUR", "GITHUB_EVENT_NAME", "FORCE_PUBLISH", "DUAL_SLOT_HOURS",
              "MAX_NEW_POSTS", "CATCHUP_POSTS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(pace, "PUBLISH_LOG", tmp_path / "publish_log.jsonl")


def test_dual_hours_parsing(monkeypatch):
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20, 21,22,23")
    assert pace.dual_hours() == {20, 21, 22, 23}
    monkeypatch.setenv("DUAL_SLOT_HOURS", "")
    assert pace.dual_hours() == set()
    monkeypatch.setenv("DUAL_SLOT_HOURS", "x,24,-1,7")
    assert pace.dual_hours() == {7}


def test_default_is_the_evening_block(monkeypatch):
    monkeypatch.delenv("DUAL_SLOT_HOURS", raising=False)
    assert pace.dual_hours() == {20, 21, 22, 23}


def test_off_disables_dual(tmp_path, monkeypatch):
    """DUAL_SLOT_HOURS=off restores the plain timetable: hour 20 is an update slot, 1 post/run."""
    monkeypatch.setenv("DUAL_SLOT_HOURS", "off")
    db = db_with(tmp_path)
    assert pace.dual_hours() == set()
    assert pace.slot(at(20), db)[0] == "update"
    assert pace.posts_for_run(at(20), db)[0] == 1


def test_evening_hours_return_dual(tmp_path, monkeypatch):
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20,21,22,23")
    monkeypatch.setenv("PUBLISH_END_HOUR", "24")
    monkeypatch.setenv("DAILY_POST_CAP", "21")
    monkeypatch.setenv("MAX_NEW_POSTS", "12")
    db = db_with(tmp_path)
    for h in (20, 21, 22, 23):
        mode, why = pace.slot(at(h), db)
        assert mode == "dual", f"hour {h} -> {mode}"
        assert pace.posts_for_run(at(h), db)[0] == 2


def test_second_half_is_a_new_post(tmp_path, monkeypatch):
    """After the update half, the same run's follow-up call returns 'regular' (the new post)."""
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20,21,22,23")
    monkeypatch.setenv("PUBLISH_END_HOUR", "24")
    monkeypatch.setenv("DAILY_POST_CAP", "21")
    monkeypatch.setenv("MAX_NEW_POSTS", "12")
    db = db_with(tmp_path)
    assert pace.slot(at(20), db, current_batch_count=0)[0] == "dual"
    mode, why = pace.slot(at(20), db, current_batch_count=1)
    assert mode == "regular", why
    assert "new-post half" in why


def test_2307_needs_the_window_extended(tmp_path, monkeypatch):
    db = db_with(tmp_path)
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20,21,22,23")
    monkeypatch.setenv("PUBLISH_END_HOUR", "23")
    assert pace.slot(at(23), db)[0] == ""
    monkeypatch.setenv("PUBLISH_END_HOUR", "24")
    assert pace.slot(at(23), db)[0] == "dual"


def test_non_dual_hours_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20,21,22,23")
    monkeypatch.setenv("PUBLISH_END_HOUR", "24")
    db = db_with(tmp_path)
    assert pace.slot(at(12), db)[0] == "regular"
    assert pace.slot(at(10), db)[0] == "update"


def test_dual_respects_new_post_cap(tmp_path, monkeypatch):
    monkeypatch.setenv("DUAL_SLOT_HOURS", "20,21,22,23")
    monkeypatch.setenv("PUBLISH_END_HOUR", "24")
    monkeypatch.setenv("MAX_NEW_POSTS", "1")
    monkeypatch.setenv("DAILY_POST_CAP", "21")
    log = pace.PUBLISH_LOG
    now = at(19)
    pace.log_published("prior new post", 1, "regular", log=log, now=now)
    db = db_with(tmp_path, [utc(now)])
    mode, why = pace.slot(at(20), db)
    assert mode == "update", why
