"""Welcome series: stage windows, content, rollout (preview only until DIGEST_LIVE) and the first-run seed."""
import datetime as _dt
import json

import pytest

import brief_fixture as fx
from mailer import links, send, subscribers
from mailer import welcome as wl
from tools import welcome_series as runner

SECRET = "unit-secret"
D = _dt.date(2026, 10, 10)


def test_due_stage_windows_and_skips():
    first = lambda days: (D - _dt.timedelta(days=days)).isoformat()   # noqa: E731
    assert wl.due_stage(first(0), [], D) == 0 and wl.due_stage(first(1), [], D) == 0
    assert wl.due_stage(first(0), [0], D) is None
    assert wl.due_stage(first(3), [0], D) == 2
    assert wl.due_stage(first(3), [], D) == 0                       # no welcome yet: Day 0 always goes out, even late
    assert wl.due_stage(first(6), [0], D) == 5 and wl.due_stage(first(6), [0, 2, 5], D) is None
    assert wl.due_stage(first(12), [], D) == 0 and wl.due_stage("", [], D) is None   # "" = subscribed before the series
    assert wl.due_stage(first(3), [0, 2], D) is None and wl.due_stage(first(12), [0], D) is None
    assert wl.skipped_with_late_day0(first(0), D) == [] and wl.skipped_with_late_day0(first(3), D) == [2]
    assert wl.skipped_with_late_day0(first(6), D) == [2, 5]


def test_content_and_rendering(monkeypatch):
    monkeypatch.setattr(wl.settings, "SITE_URL", fx.SITE)
    fetch = fx.make_fetch()
    c0, c2, c5 = (wl.content(s, fetch) for s in wl.STAGES)
    s, h, t = wl.render_welcome(c0, "new@example.com", SECRET, fx.SITE)
    assert s == "Welcome to IPO Bulletin: here's what to expect"
    assert "Morning Brief, every day at about 07:30 IST" in h and "/email/preferences/?e=" in h and ">Unsubscribe</a>" in h
    assert "first of three short welcome emails" in t
    _, h2, _ = wl.render_welcome(c2, "new@example.com", SECRET, fx.SITE)
    urls = [g["url"].split("?")[0] for g in c2["guides"]]
    assert len(urls) == 3 and len(set(urls)) == 3                    # no explainer twice
    assert "Hover or tap the ticker" in h2 and 'utm_campaign=welcome"' in h2 and "Worth a read" in h2
    _, h5, _ = wl.render_welcome(c5, "new@example.com", SECRET, fx.SITE)
    assert "Follow an IPO" in h5 and "/ipo/?status=open" in h5 and "Sunday roundup" in h5
    assert all(len(x.encode()) < 100_000 for x in (h, h2, h5))
    assert "unofficial" in c2["guides"][1]["summary"] and "SME vs Mainboard" in json.dumps(c2)


class WP:
    def __init__(self, seeded=True, rows=None):
        self.state = {"seeded": seeded, "rows": rows or {}}
        self.writes = []

    def __call__(self, path, payload=None):
        if payload is None:
            return self.state
        if path.endswith("mail-settings"):
            self.settings = payload
            if getattr(self, "keep_settings", False):
                self.writes.append(payload)
            return payload
        self.writes.append(payload)
        return {"ok": True}


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(wl, "guides", lambda fetch=None, campaign="": [{"title": "G", "summary": "s", "url": "https://x/g"}])
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT", "EMAIL_MODE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    return tmp_path, box


def summary(out):
    return json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_preview_mode_never_mails_subscribers(env, monkeypatch):
    out, box = env
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: pytest.fail("subscriber list read in preview"))
    assert runner.main(["--out", str(out), "--send", "--now", "2026-10-10T08:53"]) == 0
    assert box.sent == [] and "preview mode" in summary(out)["status"]
    assert (out / "welcome-day0.html").exists() and (out / "welcome-day5.txt").exists()
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    assert runner.main(["--out", str(out), "--preview-send"]) == 0
    assert [m.to for m in box.sent] == ["owner@example.com"] * 3


def test_first_live_run_seeds_existing_subscribers_without_mail(env, monkeypatch):
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    wp = WP(seeded=False)
    monkeypatch.setattr(runner, "_wp", wp)
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: ["a@example.com", "b@example.com"])
    assert runner.main(["--out", str(out), "--send", "--now", "2026-10-10T08:53"]) == 0
    assert box.sent == [] and wp.writes == [{"seed": sorted(links.email_hash(e) for e in ("a@example.com", "b@example.com"))}]


def test_live_sends_due_stage_once_and_records_it(env, monkeypatch, capsys):
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    h = links.email_hash
    old, mid, late = "old@example.com", "mid@example.com", "late@example.com"
    wp = WP(rows={h(old): {"first": "", "sent": [0, 2, 5]},
                  h(mid): {"first": "2026-10-07", "sent": [0]},
                  h(late): {"first": "2026-10-04", "sent": [0, 2]}})
    monkeypatch.setattr(runner, "_wp", wp)
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: [old, mid, late, "new@example.com"])
    assert runner.main(["--out", str(out), "--send", "--now", "2026-10-10T08:53"]) == 0
    by = {m.to: m.subject for m in box.sent}
    assert by == {"new@example.com": wl.SUBJECTS[0], mid: wl.SUBJECTS[2], late: wl.SUBJECTS[5]}
    assert wp.writes[0] == {"first": {h("new@example.com"): "2026-10-10"}}
    assert wp.writes[1] == {"confirm": [h("new@example.com")]}                # referral confirmation for new sign-ups
    assert wp.writes[2] == {"sent": {h("new@example.com"): [0], h(mid): [2], h(late): [5]}}
    s = summary(out)
    assert s["sent"] == 3 and s["due"] == {"day0": 1, "day2": 1, "day5": 1} and s["new_subscribers"] == 1
    assert "@example.com" not in capsys.readouterr().out


def test_fallback_sends_day0_to_any_active_subscriber_never_welcomed(env, monkeypatch):
    """8 Oct live test: a sign-up whose instant welcome did not go out (row tracked, nothing sent) must get Day 0
    from the hourly run, even after the 0-1 day window; a reactivated address (row reset by ipob-mail 1.9.0) too.
    A late Day 0 also closes the Day 2 window that already started, so Day 2 doesn't follow within the hour."""
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    h = links.email_hash
    missed, revived, seeded = "missed@example.com", "revived@example.com", "seeded@example.com"
    wp = WP(rows={h(missed): {"first": "2026-10-07", "sent": []},
                  h(revived): {"first": "2026-10-10", "sent": []},
                  h(seeded): {"first": "", "sent": [0, 2, 5]}})
    monkeypatch.setattr(runner, "_wp", wp)
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: [missed, revived, seeded])
    assert runner.main(["--out", str(out), "--send", "--now", "2026-10-10T09:23"]) == 0
    assert sorted(m.to for m in box.sent) == [missed, revived] and all(m.subject == wl.SUBJECTS[0] for m in box.sent)
    assert wp.writes[-1] == {"sent": {h(missed): [0, 2], h(revived): [0]}}
    s = summary(out)
    assert s["new_subscribers"] == 0 and s["awaiting_day0"] == 2 and s["tracked_active"] == 3


def test_live_stops_without_state(env, monkeypatch):
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")

    def boom(path, payload=None):
        raise OSError("404")
    monkeypatch.setattr(runner, "_wp", boom)
    assert runner.main(["--out", str(out), "--send"]) == 1 and box.sent == []


def test_workflow_is_pinned_and_hourly():
    wf = (runner.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "welcome.yml").read_text(encoding="utf-8")
    assert "ubuntu-24.04" in wf and ("'30 2,8,14 * * *'" in wf or "'23 * * * *'" in wf) and "DIGEST_LIVE" in wf


def test_bundled_day0_template_matches_the_pipeline_template():
    """WordPress sends Day 0 from wp-plugin/ipob-mail/templates/welcome-day0.json: it must be today's rendering."""
    from tools import build_welcome_template as b
    bundled = b.OUT.read_text(encoding="utf-8")
    assert bundled == b.build(), "run: python3 tools/build_welcome_template.py"
    d = json.loads(bundled)
    assert d["subject"] == wl.SUBJECTS[0] and "%%UNSUBSCRIBE_URL%%" in d["html"] and "%%PREFERENCES_URL%%" in d["text"]
    import re
    assert {a for a in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", d["html"] + d["text"])} <= {"grievance@ipobulletin.com"}


def test_send_runs_mirror_digest_live_to_wordpress(env, monkeypatch):
    out, box = env
    wp = WP(seeded=True)
    wp.keep_settings = True
    monkeypatch.setattr(runner, "_wp", wp)
    runner.main(["--out", str(out), "--send"])
    assert wp.writes[0] == {"live": False}
    monkeypatch.setenv("DIGEST_LIVE", "true")
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: [])
    runner.main(["--out", str(out), "--send"])
    assert {"live": True} in wp.writes
