"""N30 tests: Morning Brief send timing, 07:25-08:30 IST send window, idempotency by IST date, IST time in words, no naive datetime calls."""
import datetime as _dt
import json
import re
from pathlib import Path
import pytest

from mailer import brief as mb, send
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
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT", "MORNING_BRIEF_NOW"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    return tmp_path, box


def summary(out):
    return json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_window_before_0725_refuses_to_send(env):
    out, box = env
    # 07:20 IST (outside window)
    t = "2026-10-27T07:20:00+05:30"
    ret = runner.main(["--out", str(out), "--send", "--now", t])
    assert ret == 0
    assert box.sent == []
    s = summary(out)
    assert "outside window" in s["status"]
    assert "07:20 IST" in s["status"]


def test_window_at_0730_sends_successfully(env):
    out, box = env
    # 07:30 IST (in window)
    t = "2026-10-27T07:30:00+05:30"
    ret = runner.main(["--out", str(out), "--send", "--now", t])
    assert ret == 0
    assert len(box.sent) == 1
    s = summary(out)
    assert s["status"] == "sent"
    assert s["sent"] == 1


def test_window_after_0830_refuses_to_send(env):
    out, box = env
    # 08:35 IST (outside window)
    t = "2026-10-27T08:35:00+05:30"
    ret = runner.main(["--out", str(out), "--send", "--now", t])
    assert ret == 0
    assert box.sent == []
    s = summary(out)
    assert "outside window" in s["status"]
    assert "08:35 IST" in s["status"]


def test_window_at_1308_ist_refuses_to_send(env):
    out, box = env
    # 13:08 IST (delayed cron scenario)
    t = "2026-10-27T13:08:00+05:30"
    ret = runner.main(["--out", str(out), "--send", "--now", t])
    assert ret == 0
    assert box.sent == []
    s = summary(out)
    assert "outside window" in s["status"]
    assert "13:08 IST" in s["status"]


def test_idempotency_second_call_same_day_does_not_duplicate(env):
    out, box = env
    t1 = "2026-10-27T07:30:00+05:30"
    ret1 = runner.main(["--out", str(out), "--send", "--now", t1])
    assert ret1 == 0
    assert len(box.sent) == 1

    # Second call at 08:15 IST (e.g. retry cron 45 2 * * *)
    t2 = "2026-10-27T08:15:00+05:30"
    ret2 = runner.main(["--out", str(out), "--send", "--now", t2])
    assert ret2 == 0
    # No duplicate message sent
    assert len(box.sent) == 1
    s = summary(out)
    assert "already sent for 2026-10-27 IST" in s["status"]


def test_utc_rollover_at_2300_utc_maintains_correct_ist_date(env):
    out, box = env
    # 23:00 UTC on 2026-10-26 is 04:30 IST on 2026-10-27
    utc_t = _dt.datetime(2026, 10, 26, 23, 0, tzinfo=_dt.timezone.utc)
    ist_t = utc_t.astimezone(mb.IST)
    assert ist_t.date().isoformat() == "2026-10-27"
    assert ist_t.hour == 4 and ist_t.minute == 30

    # 02:00 UTC on 2026-10-27 is 07:30 IST on 2026-10-27
    send_utc = _dt.datetime(2026, 10, 27, 2, 0, tzinfo=_dt.timezone.utc)
    send_ist = send_utc.astimezone(mb.IST)
    assert send_ist.date().isoformat() == "2026-10-27"
    assert send_ist.hour == 7 and send_ist.minute == 30

    ret = runner.main(["--out", str(out), "--send", "--now", send_ist.isoformat()])
    assert ret == 0
    assert len(box.sent) == 1
    s = summary(out)
    assert s["date"] == "2026-10-27"
    assert s["status"] == "sent"


def test_email_body_includes_ist_time_in_words(env):
    out, box = env
    t = "2026-10-27T07:30:00+05:30"
    runner.main(["--out", str(out), "--send", "--now", t])
    html = (out / "morning-brief.html").read_text(encoding="utf-8")
    txt = (out / "morning-brief.txt").read_text(encoding="utf-8")
    assert "07:30 IST" in html or "7:30 AM IST" in html
    assert "07:30 IST" in txt or "7:30 AM IST" in txt


def test_grep_no_naive_datetime_in_send_path():
    root = Path(__file__).resolve().parent.parent
    files_to_check = [
        root / "tools" / "morning_brief.py",
        root / "mailer" / "brief.py",
        root / "mailer" / "send.py",
        root / "mailer" / "stats.py",
    ]
    naive_pattern = re.compile(r"\bdatetime\.now\(\s*\)|\bdate\.today\(\s*\)|\bdatetime\.utcnow\(\s*\)")
    violations = []
    for f in files_to_check:
        text = f.read_text(encoding="utf-8")
        for i, line in enumerate(text.splitlines(), start=1):
            if naive_pattern.search(line) and not line.strip().startswith("#"):
                violations.append(f"{f.name}:{i}: {line.strip()}")
    assert not violations, "Found naive datetime/date calls:\n" + "\n".join(violations)
