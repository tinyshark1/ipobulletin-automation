"""Signed click / open tracking (mailer/track.py) and win-back selection + runner (mailer/winback.py, tools/winback.py)."""
import base64
import json
import time

import pytest

from mailer import links, send, subscribers, track
from mailer import winback as wb
from tools import winback as runner

SECRET = "unit-secret"
SITE = "https://ipobulletin.com"
DAY = 86400


def test_apply_rewrites_content_links_only_and_adds_pixel():
    html = ('<html><body><a href="https://ipobulletin.com/ipo/x/?utm_source=newsletter&amp;utm_campaign=b">Story</a>'
            '<a href="https://ipobulletin.com/email/unsubscribe/?e=abc&amp;t=1">Unsubscribe</a>'
            '<a href="https://ipobulletin.com/email/preferences/?e=abc&amp;t=1">Prefs</a>'
            '<a href="mailto:grievance@ipobulletin.com">mail</a></body></html>')
    out = track.apply(html, "Reader@Example.com", "Brief-2026-10-01", SECRET, SITE)
    assert out.count("/email/c/?") == 1 and "/email/unsubscribe/?e=abc" in out and "/email/preferences/?e=abc" in out
    assert 'href="mailto:grievance@ipobulletin.com"' in out and out.count("/email/o/?") == 1
    assert "reader" not in out.lower().replace("ipob", "")                       # address never in the HTML
    href = out.split('href="', 1)[1].split('"', 1)[0].replace("&amp;", "&")
    q = dict(p.split("=", 1) for p in href.split("?", 1)[1].split("&"))
    u = q["u"]
    target = base64.urlsafe_b64decode(u + "=" * (-len(u) % 4)).decode()
    assert target == "https://ipobulletin.com/ipo/x/?utm_source=newsletter&utm_campaign=b"
    assert q["r"] == links.email_hash("reader@example.com")[:24] and q["c"] == "brief-2026-10-01"
    assert q["s"] == track._sig(SECRET, "c", u, q["r"], q["c"]) and len(q["s"]) == 20


def test_tracking_needs_the_plugin_and_can_be_switched_off(monkeypatch):
    track._CACHE.clear()
    monkeypatch.setenv("MAIL_TRACKING", "off")
    assert track.enabled() is False
    monkeypatch.delenv("MAIL_TRACKING")
    monkeypatch.setattr(track.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    assert track.enabled() is False                                                # no plugin answer: links untouched


def test_select_rules():
    now = time.time()
    a, b, c, d, e = (f"{x}@example.com" for x in "abcde")
    h = links.email_hash
    activity = {"since": now - 90 * DAY, "last": {h(a)[:24]: now - 5 * DAY, h(b)[:24]: now - 70 * DAY}}
    welcome = {h(e): {"first": time.strftime("%Y-%m-%d", time.gmtime(now - 20 * DAY))}}   # joined 20 days ago
    state = {"sent": {h(c): now - 15 * DAY, h("x@example.com"): now - 3 * DAY}, "paused": {h(d): now - 1 * DAY}}
    send_to, pause = wb.select(now, [a, b, c, d, e], activity, welcome, state)
    assert send_to == [b]                      # a active, c already asked, d paused, e too new
    assert pause == [h(c)]                     # asked 15 days ago, nothing since; x only 3 days ago
    young = {"since": now - 30 * DAY, "last": {}}
    assert wb.select(now, [b], young, {}, {})[0] == []          # tracking younger than 60 days: nobody asked yet


def test_winback_email():
    s, html, text = wb.render_winback("r@example.com", SECRET, SITE)
    assert s == "Still want IPO Bulletin emails?"
    assert "/email/keep/?e=" in html and "Keep me subscribed" in text and "14 days" in html and ">Unsubscribe</a>" in html
    assert "Nothing is deleted" in text
    tracked = track.apply(html, "r@example.com", "winback", SECRET, SITE)
    assert "/email/keep/?e=" in tracked                       # the Keep link itself is not redirected


@pytest.fixture
def env(monkeypatch, tmp_path):
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    now = time.time()
    h = links.email_hash
    writes = []
    data = {"ipob/v1/mail-activity": {"since": now - 100 * DAY, "last": {h("fresh@example.com")[:24]: now - DAY}},
            "ipob/v1/mail-winback": {"sent": {h("asked@example.com"): now - 20 * DAY}, "paused": {}},
            "ipob/v1/mail-welcome": {"rows": {}}}

    def wp(path, payload=None):
        if payload is not None:
            writes.append((path, payload))
            return {"paused": len(payload.get("pause", []))}
        return data[path]
    monkeypatch.setattr(runner, "_wp", wp)
    monkeypatch.setattr(subscribers, "active_subscribers",
                        lambda: ["fresh@example.com", "quiet@example.com", "asked@example.com"])
    return tmp_path, box, writes, now


def summary(out):
    return json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_preview_mode_only_counts(env):
    out, box, writes, now = env
    assert runner.main(["--out", str(out), "--send"], now=now) == 0
    s = summary(out)
    assert box.sent == [] and writes == [] and s["eligible"] == 1 and s["to_pause"] == 1 and "preview mode" in s["status"]
    assert (out / "winback.html").exists()


def test_live_pauses_then_sends_and_records(env, monkeypatch, capsys):
    out, box, writes, now = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    assert runner.main(["--out", str(out), "--send"], now=now) == 0
    assert [m.to for m in box.sent] == ["quiet@example.com"]
    assert writes[0] == ("ipob/v1/mail-winback", {"pause": [links.email_hash("asked@example.com")]})
    assert writes[1] == ("ipob/v1/mail-winback", {"sent": [links.email_hash("quiet@example.com")]})
    assert summary(out)["paused"] == 1
    assert "@example.com" not in capsys.readouterr().out


def test_missing_plugin_changes_nothing(env, monkeypatch):
    out, box, writes, now = env
    monkeypatch.setenv("DIGEST_LIVE", "true")

    def boom(path, payload=None):
        raise OSError("404")
    monkeypatch.setattr(runner, "_wp", boom)
    assert runner.main(["--out", str(out), "--send"], now=now) == 0
    assert box.sent == [] and "ipob-mail 1.5.0" in summary(out)["status"]


