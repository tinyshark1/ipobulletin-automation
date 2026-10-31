"""N35 tests: Morning Brief wait-until-ist with fake clock, durable remote guard, fresh post check, fail-open behavior."""
import datetime as _dt
import json
import urllib.error
from pathlib import Path
import pytest

from mailer import brief as mb, send, settings
import brief_fixture as fx
from tools import morning_brief as runner

SECRET = "unit-secret"
_ORIG_COLLECT = mb.collect


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(
        mb, "collect",
        lambda now=None, fetch=None, weekly=False: _ORIG_COLLECT(now or fx.NOW, fetch or fx.make_fetch(), weekly=weekly)
    )
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT", "MORNING_BRIEF_NOW", "BRIEF_SEND_AT_IST", "FORCE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    return tmp_path, box


def test_wait_until_ist_waits_then_sends():
    """Clock starts before target (07:25 IST); fake sleep advances time by 15s steps to 07:30 IST."""
    start_dt = _dt.datetime(2026, 10, 31, 7, 25, 0, tzinfo=mb.IST)
    current = [start_dt]
    sleeps = []

    def fake_now():
        return current[0]

    def fake_sleep(secs):
        sleeps.append(secs)
        current[0] += _dt.timedelta(seconds=secs)

    ok = runner.wait_until_ist("07:30", now_provider=fake_now, sleep_fn=fake_sleep)
    assert ok is True
    # 5 minutes = 300 seconds; 300 / 15 = 20 steps
    assert len(sleeps) == 20
    assert sum(sleeps) == 300
    assert current[0].hour == 7 and current[0].minute == 30


def test_wait_until_ist_already_past():
    """Clock starts after target (07:35 IST); wait_until_ist returns immediately with no sleep."""
    past_dt = _dt.datetime(2026, 10, 31, 7, 35, 0, tzinfo=mb.IST)
    sleeps = []

    ok = runner.wait_until_ist("07:30", now_provider=lambda: past_dt, sleep_fn=lambda s: sleeps.append(s))
    assert ok is True
    assert sleeps == []


def test_second_send_blocked_by_remote_guard(env, monkeypatch):
    """When remote stats shows brief already sent today, second send is blocked even with empty local file."""
    out, box = env
    now_str = "2026-10-31T07:30:00+05:30"
    ist_date = "2026-10-31"

    monkeypatch.setattr(runner, "check_remote_sent", lambda kind, d: (True, f"remote stats shows 1 '{kind}' sends for {d}"))

    ret = runner.main(["--out", str(out), "--send", "--now", now_str])
    assert ret == 0
    assert box.sent == []
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert "already sent for 2026-10-31 IST" in summary["status"]


def test_fail_open_on_remote_error(env, monkeypatch):
    """When remote stats endpoint is unreachable / returns error, guard fails open and sends."""
    out, box = env
    now_str = "2026-10-31T07:30:00+05:30"

    # Mock remote stats check to return None (failure)
    monkeypatch.setattr(runner, "check_remote_sent", lambda kind, d: (None, "HTTP 500 Internal Server Error"))
    # Mock fresh post check to avoid network call
    monkeypatch.setattr(runner, "ensure_fresh_post_first", lambda brief, now: None)

    ret = runner.main(["--out", str(out), "--send", "--now", now_str])
    assert ret == 0
    assert len(box.sent) == 1
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "sent"
    assert summary["sent"] == 1


def test_no_fresh_post_still_sends(env, monkeypatch):
    """When WP posts returns no fresh post from today, brief still sends with existing content."""
    out, box = env
    now_str = "2026-10-31T07:30:00+05:30"

    # Remote stats says not sent
    monkeypatch.setattr(runner, "check_remote_sent", lambda kind, d: (False, "remote stats shows 0 sends"))

    # WP posts returns only older posts (from yesterday)
    older_post = [{
        "id": 9999,
        "date": "2026-10-30T15:00:00",
        "date_gmt": "2026-10-30T09:30:00",
        "link": "https://ipobulletin.com/ipo-news-analysis/yesterday-post/",
        "title": {"rendered": "Yesterday Market Story"},
        "slug": "yesterday-post"
    }]
    orig_ensure = runner.ensure_fresh_post_first
    monkeypatch.setattr(runner, "ensure_fresh_post_first", lambda brief, now, fetch=None: orig_ensure(brief, now, fetch=lambda u, h: older_post))

    ret = runner.main(["--out", str(out), "--send", "--now", now_str])
    assert ret == 0
    assert len(box.sent) == 1
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "sent"


def test_fresh_post_today_prepended_to_stories(env, monkeypatch):
    """When WP posts returns a post from today IST, it is prepended to stories."""
    out, box = env
    now_dt = _dt.datetime(2026, 10, 31, 7, 30, 0, tzinfo=mb.IST)

    today_post = [{
        "id": 8888,
        "date": "2026-10-31T06:45:00",
        "date_gmt": "2026-10-31T01:15:00",
        "link": "https://ipobulletin.com/ipo-news-analysis/today-fresh-story/",
        "slug": "today-fresh-story",
        "title": {"rendered": "Fresh IPO Today Analysis"},
        "excerpt": {"rendered": "<p>Breaking news from this morning.</p>"},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "IPO News", "link": "https://ipobulletin.com/category/ipo-news/"}]]}
    }]

    brief = {
        "campaign": "morning-brief-2026-10-31",
        "stories": [
            {"id": 1111, "title": "Existing Story 1", "url": "https://ipobulletin.com/story-1/"},
            {"id": 2222, "title": "Existing Story 2", "url": "https://ipobulletin.com/story-2/"}
        ]
    }

    runner.ensure_fresh_post_first(brief, now_dt, fetch=lambda u, h: today_post)
    assert len(brief["stories"]) == 3
    assert brief["stories"][0]["id"] == 8888
    assert brief["stories"][0]["title"] == "Fresh IPO Today Analysis"
