"""PR C: preference audiences, opt-in IPO alerts (dedupe, daily cap, rollout) and the Sunday Roundup."""
import json

import pytest

import brief_fixture as fx
from mailer import brief as mb
from mailer import event_alerts as ea
from mailer import links, send, subscribers
from tools import ipo_alerts as runner
from tools import morning_brief as brief_runner

SECRET = "unit-secret"
_ORIG_EA_COLLECT = ea.collect
_ORIG_MB_COLLECT = mb.collect


# ---- preferences -------------------------------------------------------------------------------------------
def test_preferences_defaults_and_choices(monkeypatch):
    a, b, c = "a@example.com", "b@example.com", "c@example.com"
    payload = {"defaults": {"brief": True, "alerts": False, "weekly": False},
               "prefs": {links.email_hash(b): {"brief": False, "alerts": True, "weekly": True},
                         "not-a-hash": {"alerts": True}}}
    routes = {"ipob/v1/subscribers": {"subscribers": [{"email": a}, {"email": b}, {"email": c}]},
              "ipob/v1/mail-suppressions": {"hashes": [links.email_hash(c)]}, "ipob/v1/mail-prefs": payload,
              "ipob/v1/mail-follows": {"follows": []}}
    monkeypatch.setattr(subscribers, "_get_json", lambda path: routes[path])
    assert subscribers.audience("brief") == [a]
    assert subscribers.audience("alerts") == [b]
    assert subscribers.audience("weekly") == [b]


def test_preferences_endpoint_missing_means_brief_only(monkeypatch):
    def fake(path):
        if path.endswith("mail-prefs"):
            raise OSError("404")
        return {"subscribers": [{"email": "a@example.com"}]} if path.endswith("subscribers") else {"hashes": []}
    monkeypatch.setattr(subscribers, "_get_json", fake)
    assert subscribers.audience("brief") == ["a@example.com"]
    assert subscribers.audience("alerts") == [] and subscribers.audience("weekly") == []


# ---- alerts content ----------------------------------------------------------------------------------------
def test_alert_events_and_rendering():
    alert = ea.collect(["opens", "listing"], fx.NOW, fx.make_fetch())
    names = [(e["event"], e["name"]) for e in alert["events"]]
    assert ("Opens", "Delta Foods") in names and ("Lists", "Acme Smart Rings") in names
    assert all(e["event"] != "Allotment" for e in alert["events"])
    delta = next(e for e in alert["events"] if e["name"] == "Delta Foods")
    assert delta["key"] == "2026-10-01:opens:delta-foods-ipo"
    assert delta["url"].startswith(fx.SITE + "/ipo/delta-foods-ipo/?utm_source=newsletter")
    kavya = next(e for e in alert["events"] if e["name"] == "Kavya Organics")
    assert kavya["url"].startswith(fx.SITE + "/upcoming-ipos/")          # no hub yet -> calendar
    subj, html_out, text_out = ea.render_alert(alert, alert["events"], "r@example.com", SECRET)
    assert subj.startswith("IPO alert: Delta Foods opens today, Kavya Organics opens today and 2 more")
    assert "Delta Foods IPO opens for subscription today." in html_out and ">Unsubscribe</a>" in html_out
    assert "at most 3 a day" in text_out and len(html_out.encode()) < 100_000
    one = ea.render_alert(alert, [delta], "r@example.com", SECRET)[0]
    assert one == "Delta Foods IPO opens today"


def test_allotment_sentence_has_no_guesses():
    alert = ea.collect(["allotment"], fx.NOW, fx.make_fetch())
    assert [e["name"] for e in alert["events"]] == ["Oura Technologies"]
    assert alert["events"][0]["sentence"].startswith("Allotment for the Oura Technologies IPO is out today.")


# ---- runner ------------------------------------------------------------------------------------------------
@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(ea, "collect", lambda kinds, now=None, fetch=None: _ORIG_EA_COLLECT(kinds, fx.NOW, fx.make_fetch()))
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    state = {"log": {"events": set(), "counts": {}, "limit": 3}, "writes": []}
    monkeypatch.setattr(ea, "read_log", lambda date: state["log"])
    monkeypatch.setattr(ea, "write_log", lambda date, keys, hashes: state["writes"].append((keys, hashes)) or True)
    return tmp_path, box, state


def summary(out):
    return json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_live_sends_once_to_opted_in_readers_under_cap(env, monkeypatch, capsys):
    out, box, state = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    readers = ["a@example.com", "b@example.com", "c@example.com"]
    state["log"]["counts"] = {links.email_hash("c@example.com"): 3}
    state["log"]["events"] = {"2026-10-01:lists:acme-smart-rings-ipo"}
    monkeypatch.setattr(subscribers, "alert_targets", lambda: ({r: "all" for r in readers}, {}))
    assert runner.main(["--kinds", "opens,listing", "--out", str(out), "--send"]) == 0
    assert [m.to for m in box.sent] == ["a@example.com", "b@example.com"]           # c is at the daily limit
    assert "Acme Smart Rings" not in box.sent[0].html                                 # already sent today
    keys, hashes = state["writes"][0]
    assert "2026-10-01:opens:delta-foods-ipo" in keys and "2026-10-01:lists:acme-smart-rings-ipo" not in keys
    assert hashes == [links.email_hash("a@example.com"), links.email_hash("b@example.com")]
    s = summary(out)
    assert s["sent"] == 2 and s["over_daily_limit"] == 1
    assert "@example.com" not in capsys.readouterr().out


def test_nothing_new_sends_nothing(env, monkeypatch):
    out, box, state = env
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    state["log"]["events"] = {"2026-10-01:allotment:oura-technologies-ipo"}
    assert runner.main(["--kinds", "allotment", "--out", str(out), "--send"]) == 0
    assert box.sent == [] and summary(out)["status"] == "nothing new to send"


def test_live_stops_without_alert_log(env, monkeypatch):
    out, box, state = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    monkeypatch.setattr(ea, "read_log", lambda date: None)
    assert runner.main(["--kinds", "opens", "--out", str(out), "--send"]) == 1 and box.sent == []


def test_preview_only_and_unset_preview(env, monkeypatch):
    out, box, state = env
    assert runner.main(["--kinds", "opens", "--out", str(out), "--send"]) == 0
    assert box.sent == [] and (out / "ipo-alert.html").exists()
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    monkeypatch.setattr(subscribers, "alert_targets", lambda: pytest.fail("subscriber list read in preview"))
    assert runner.main(["--kinds", "opens", "--out", str(out), "--send"]) == 0
    assert [m.to for m in box.sent] == ["owner@example.com"]


# ---- Sunday Roundup ----------------------------------------------------------------------------------------
def test_weekly_roundup_spreads_days_and_skips_daily_sections():
    b = mb.collect(fx.NOW, fx.make_fetch(n_stories=9), weekly=True)
    assert b["events"] == [] and b["gmp"] is None and b["weekly"]
    days = [s["day"] for s in b["stories"]]
    assert len(b["stories"]) == 9 and days[0] >= days[-1]
    subj, html_out, text_out = mb.render_brief(b, "r@example.com", SECRET, fx.SITE)
    assert subj.startswith("Sunday Roundup · 1 Oct")
    assert ">Sunday Roundup</h1>" in html_out and "This week&#39;s top stories" in html_out
    assert "Today on Dalal Street" not in html_out and "GMP snapshot" not in html_out
    assert "25 Sep – 1 October 2026" in html_out and "IPO BULLETIN SUNDAY ROUNDUP" in text_out
    assert "utm_campaign=weekly" in html_out and "weekly-roundup" not in html_out


def test_weekly_runner_uses_weekly_audience(monkeypatch, tmp_path):
    monkeypatch.setattr(mb, "collect", lambda now=None, fetch=None, weekly=False: _ORIG_MB_COLLECT(fx.NOW, fx.make_fetch(), weekly=weekly))
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.setenv("DIGEST_LIVE", "true")
    box = send.OutboxSender()
    monkeypatch.setattr(brief_runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    monkeypatch.setattr(subscribers, "audience", lambda kind: ["w@example.com"] if kind == "weekly" else ["d@example.com"])
    assert brief_runner.main(["--weekly", "--out", str(tmp_path), "--send", "--force"]) == 0
    assert [m.to for m in box.sent] == ["w@example.com"] and (tmp_path / "sunday-roundup.html").exists()
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))["kind"] == "weekly"
