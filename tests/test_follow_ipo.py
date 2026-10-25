"""Follow this IPO: follow lists, board choice and per-reader IPO alerts (ipob-mail 1.3.0)."""
import json

import pytest

import brief_fixture as fx
from mailer import event_alerts as ea
from mailer import links, send, subscribers
from tools import ipo_alerts as runner

SECRET = "unit-secret"
_ORIG_COLLECT = ea.collect
A, B, F, G, X = "all@example.com", "sme.only@example.com", "follower@example.com", "gone@example.com", "both@example.com"


def wp(routes):
    def get(path):
        v = routes[path]
        if isinstance(v, Exception):
            raise v
        return v
    return get


def payload():
    h = links.email_hash
    return {
        "ipob/v1/subscribers": {"subscribers": [{"email": A}, {"email": B}, {"email": X}]},
        "ipob/v1/mail-suppressions": {"hashes": [h(G)]},
        "ipob/v1/mail-prefs": {"defaults": {"brief": True, "alerts": False, "weekly": False}, "prefs": {
            h(A): {"brief": True, "alerts": True, "weekly": False, "board": "all"},
            h(B): {"brief": True, "alerts": True, "weekly": False, "board": "sme"},
            h(F): {"brief": False, "alerts": False, "weekly": True, "board": "all"}}},
        "ipob/v1/mail-follows": {"follows": [
            {"email": F, "ipos": ["oura-technologies-ipo", "not a slug"]},
            {"email": G, "ipos": ["delta-foods-ipo"]},                       # bounced / unsubscribed: dropped
            {"email": "Both@Example.com", "ipos": ["acme-smart-rings-ipo"]},  # subscriber without alerts, follows one
            {"email": "bad", "ipos": ["delta-foods-ipo"]}]},
    }


def test_parsers_ignore_junk():
    follows = subscribers.parse_follows(payload()["ipob/v1/mail-follows"])
    assert follows == {F: {"oura-technologies-ipo"}, G: {"delta-foods-ipo"}, X: {"acme-smart-rings-ipo"}}
    boards = subscribers.parse_boards(payload()["ipob/v1/mail-prefs"])
    assert boards == {links.email_hash(B): "sme"}
    assert subscribers.parse_boards(None) == {} and subscribers.parse_follows([]) == {}


def test_alert_targets_and_opt_in_audience(monkeypatch, capsys):
    monkeypatch.setattr(subscribers, "_get_json", wp(payload()))
    readers, followers = subscribers.alert_targets()
    assert readers == {A: "all", B: "sme"}
    assert followers == {F: {"oura-technologies-ipo"}, X: {"acme-smart-rings-ipo"}}
    # a follow-only reader gets the Sunday roundup only because they ticked it themselves; never the brief by default
    assert subscribers.audience("weekly") == [F]
    assert F not in subscribers.audience("brief")
    assert "@example.com" not in capsys.readouterr().out


def test_old_plugin_without_follows_still_sends_alerts(monkeypatch):
    routes = payload()
    routes["ipob/v1/mail-follows"] = OSError("404")
    monkeypatch.setattr(subscribers, "_get_json", wp(routes))
    readers, followers = subscribers.alert_targets()
    assert readers == {A: "all", B: "sme"} and followers == {}


def test_plan_board_and_follows():
    alert = ea.collect(["opens", "allotment", "listing"], fx.NOW, fx.make_fetch())
    names = lambda evs: [(e["name"], e["event"]) for e in evs]   # noqa: E731
    per = ea.plan(alert["events"], {A: "all", B: "sme"}, {F: {"oura-technologies-ipo"}, A: {"delta-foods-ipo"}})
    assert names(per[A]) == names(alert["events"])                                   # all events, Delta once
    assert all(ea.event_board(e) in ("sme", "") for e in per[B]) and ("Delta Foods", "Opens") in names(per[B])
    assert ("Nimbus Cables", "Opens") not in names(per[B])                            # Mainboard filtered out
    assert names(per[F]) == [("Oura Technologies", "Allotment")]                      # only what they follow
    assert ea.plan(alert["events"], {}, {"x@example.com": {"unknown-ipo"}}) == {}


def test_follower_email_says_why():
    alert = ea.collect(["allotment"], fx.NOW, fx.make_fetch())
    subj, html_out, text_out = ea.render_alert(alert, alert["events"], F, SECRET, followed={"oura-technologies-ipo"})
    assert subj == "Oura Technologies IPO allotment out"
    assert "because you follow Oura Technologies" in html_out and "Unfollow or change what you receive" in text_out
    assert "because you chose IPO alerts" in ea.render_alert(alert, alert["events"], A, SECRET)[1]


@pytest.fixture
def live(monkeypatch, tmp_path):
    monkeypatch.setattr(ea, "collect", lambda kinds, now=None, fetch=None: _ORIG_COLLECT(kinds, fx.NOW, fx.make_fetch()))
    for k in ("DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.setenv("DIGEST_LIVE", "true")
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    state = {"log": {"events": set(), "counts": {}, "limit": 3}, "writes": []}
    monkeypatch.setattr(ea, "read_log", lambda date: state["log"])
    monkeypatch.setattr(ea, "write_log", lambda date, keys, hashes: state["writes"].append((keys, hashes)) or True)
    monkeypatch.setattr(subscribers, "_get_json", wp(payload()))
    return tmp_path, box, state


def test_live_run_sends_each_reader_their_own_events_under_the_cap(live, capsys):
    out, box, state = live
    state["log"]["counts"] = {links.email_hash(X): 3}                  # X already had 3 alerts today
    assert runner.main(["--kinds", "opens,allotment,listing", "--out", str(out), "--send"]) == 0
    by = {m.to: m for m in box.sent}
    assert set(by) == {A, B, F}
    assert "Oura Technologies" in by[F].subject and "Delta Foods" not in by[F].html
    assert "Nimbus Cables" in by[A].html and "Nimbus Cables" not in by[B].html
    s = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert s["sent"] == 3 and s["over_daily_limit"] == 1 and s["followers"] == 1
    keys, hashes = state["writes"][0]
    assert sorted(hashes) == sorted(links.email_hash(e) for e in (A, B, F))
    assert "@example.com" not in capsys.readouterr().out


def test_events_already_sent_today_are_not_repeated_to_followers(live):
    out, box, state = live
    state["log"]["events"] = {"2026-10-01:allotment:oura-technologies-ipo"}
    assert runner.main(["--kinds", "allotment", "--out", str(out), "--send"]) == 0
    assert box.sent == []
