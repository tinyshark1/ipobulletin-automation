"""Morning Brief: sections, omission rules, size, preheader, rollout (preview / live / skip)."""
import json
import re

import pytest

import brief_fixture as fx
from mailer import brief as mb
from mailer import send, subscribers
from tools import morning_brief as runner

SECRET = "unit-secret"
_ORIG_COLLECT = mb.collect


def build(**kw):
    return mb.collect(fx.NOW, fx.make_fetch(**kw))


def html_for(b, email="reader@example.com"):
    return mb.render_brief(b, email, SECRET, fx.SITE)


def test_sections_and_hub_links():
    b = build()
    events = [(e["event"], e["name"]) for e in b["events"]]
    assert events[:3] == [("Opens", "Delta Foods"), ("Opens", "Kavya Organics"), ("Opens", "Nimbus Cables")]
    assert ("Allotment", "Oura Technologies") in events and ("Lists", "Acme Smart Rings") in events
    assert "Only On BSE" not in [name for _, name in events]                      # failed exchange scrape ignored
    assert [e["name"] for e in b["events"]].count("Delta Foods") == 1             # API + exchange deduplicated
    delta = next(e for e in b["events"] if e["name"] == "Delta Foods")
    assert delta["hub_url"].startswith(fx.SITE + "/ipo/delta-foods-ipo/?utm_source=newsletter")
    assert next(e for e in b["events"] if e["name"] == "Kavya Organics")["hub_url"] is None
    assert 6 <= len(b["stories"]) <= 8 and b["learn"]["title"].startswith("What is GMP")


def test_rendered_brief_content():
    subj, html_out, text_out = html_for(build())
    assert subj.startswith("Morning Brief · 1 Oct · Oura IPO")
    for heading in ("Today on Dalal Street", "GMP snapshot (unofficial)", "Top stories", "Learn"):
        assert heading in html_out
    assert "Data as of 30 Sep 2026, 09:30 PM IST" in html_out and "unofficial" in html_out
    assert "-₹12" in html_out and "₹-12" not in html_out
    assert html_out.count('width="120"') == 8 and 'alt="Illustration for story 0"' in html_out
    assert "utm_source=newsletter" in html_out
    assert "All Oura Technologies IPO updates" in html_out
    assert "RBI policy &amp; auto" in html_out and "&amp;amp;" not in html_out
    assert "TODAY ON DALAL STREET" in text_out and "GMP Rs -12" not in text_out and "-Rs 12" in text_out
    assert len(html_out.encode()) < 100_000
    assert "Raj" not in html_out and "VERIFIED" not in html_out.upper()
    assert ">Unsubscribe</a>" in html_out and "Kenduadih, Dhanbad, Jharkhand 828116" in html_out


def test_preheader_is_hidden_first_text():
    _, html_out, _ = html_for(build())
    body = html_out.split("<body", 1)[1]
    pre = re.search(r"<div[^>]*display:none[^>]*>(.*?)&#847;", body, re.S).group(1)
    assert pre == "3 IPOs open today · 1 IPO closes today · Oura IPO: listing pushed to Monday after exchange review"
    assert body.index("display:none") < body.index('alt="IPO Bulletin"')


def test_missing_sections_are_omitted():
    b = build(events=False, gmp=False, hubs=False, learn=False)
    assert b["events"] == [] and b["gmp"] is None and b["learn"] is None
    _, html_out, text_out = html_for(b)
    assert "Today on Dalal Street" not in html_out and "GMP snapshot" not in html_out and "Learn</p>" not in html_out
    assert "N/A" not in html_out and "Top stories" in html_out
    assert all(s["hub"] for s in b["stories"] if s["title"].startswith("Oura"))   # story term links still work
    assert mb.preheader(b) == b["stories"][0]["title"]


def test_light_and_dark():
    _, html_out, _ = html_for(build())
    assert "background:#ffffff" in html_out and "@media (prefers-color-scheme: dark)" in html_out


# ---- runner / rollout --------------------------------------------------------------------------------------
@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(mb, "collect", lambda now=None, fetch=None, weekly=False: _ORIG_COLLECT(fx.NOW, fx.make_fetch(), weekly=weekly))
    for k in ("DIGEST_LIVE", "DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.setenv("MORNING_BRIEF_NOW", fx.NOW.isoformat())
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    return tmp_path, box



def summary(out):
    return json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_preview_unset_sends_nothing_but_writes_html(env, capsys):
    out, box = env
    assert runner.main(["--out", str(out), "--send"]) == 0
    assert box.sent == [] and (out / "morning-brief.html").exists() and (out / "morning-brief.txt").exists()
    assert "DIGEST_PREVIEW_TO is not set" in summary(out)["status"]


def test_preview_sends_only_to_preview_list(env, monkeypatch, capsys):
    out, box = env
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "Owner@Example.com, second@example.com;bad")
    monkeypatch.setattr(subscribers, "audience", lambda kind: pytest.fail("subscriber list read in preview"))
    assert runner.main(["--out", str(out), "--send"]) == 0
    assert [m.to for m in box.sent] == ["owner@example.com", "second@example.com"]
    assert box.sent[0].headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert "@example.com" not in capsys.readouterr().out
    assert summary(out)["audience"] == "preview" and summary(out)["sent"] == 2


def test_live_sends_to_active_subscribers(env, monkeypatch):
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    monkeypatch.setattr(subscribers, "audience", lambda kind: ["a@example.com", "b@example.com", "c@example.com"] if kind == "brief" else [])
    assert runner.main(["--out", str(out), "--send"]) == 0
    assert len(box.sent) == 3 and summary(out)["audience"] == "live"


def test_live_brief_links_are_tracked_once_the_plugin_supports_it(env, monkeypatch):
    from mailer import track
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    monkeypatch.setattr(subscribers, "audience", lambda kind: ["a@example.com"] if kind == "brief" else [])
    assert runner.main(["--out", str(out), "--send"]) == 0
    assert "/email/c/?" not in box.sent[0].html                       # plugin not confirmed: plain links
    track._CACHE["on"] = True
    assert runner.main(["--out", str(out), "--send", "--force"]) == 0
    html = box.sent[1].html
    assert "/email/c/?" in html and "/email/o/?" in html and "/email/unsubscribe/?" in html
    assert "/email/c/?" not in box.sent[1].text and "/email/c/?" not in (out / "morning-brief.html").read_text(encoding="utf-8")


def test_live_aborts_when_list_unavailable(env, monkeypatch):
    out, box = env
    monkeypatch.setenv("DIGEST_LIVE", "true")
    monkeypatch.setattr(subscribers, "audience", lambda kind: None)
    assert runner.main(["--out", str(out), "--send"]) == 1 and box.sent == []


def test_no_secret_no_send(env, monkeypatch):
    out, box = env
    monkeypatch.delenv("MAIL_LINK_SECRET")
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    assert runner.main(["--out", str(out), "--send"]) == 0 and box.sent == []
    assert "no link secret" in summary(out)["status"]


def test_render_only_without_send_flag(env, monkeypatch):
    out, box = env
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    assert runner.main(["--out", str(out)]) == 0 and box.sent == []


def test_skips_when_fewer_than_two_stories(env, monkeypatch):
    out, box = env
    monkeypatch.setattr(mb, "collect", lambda now=None, fetch=None, weekly=False: _ORIG_COLLECT(fx.NOW, fx.make_fetch(n_stories=1)))
    monkeypatch.setenv("DIGEST_PREVIEW_TO", "owner@example.com")
    assert runner.main(["--out", str(out), "--send"]) == 0
    assert box.sent == [] and not (out / "morning-brief.html").exists()
    assert summary(out)["status"].startswith("skipped: only 1 new stories")
