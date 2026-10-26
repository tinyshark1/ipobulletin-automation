"""Weekly email metrics: totals over the last 7 days, rates vs targets, counts only, appended once."""
import datetime as _dt

from mailer import stats
from tools import email_metrics as em

TODAY = _dt.date(2026, 10, 12)          # Monday: the week is 5-11 Oct


def stats_payload():
    return {"days": {
        "2026-10-04": {"sends": {"brief": 999}},                                  # outside the week
        "2026-10-05": {"sends": {"brief": 100, "ipo-alert": 20}, "u_opens": {"brief": 40, "ipo-alert": 9},
                       "u_clicks": {"brief": 6, "ipo-alert": 1}, "opens": {"brief": 70}},
        "2026-10-11": {"sends": {"brief": 100}, "u_opens": {"brief": 30}, "u_clicks": {"brief": 2},
                       "unsubscribes": {"all": 1}, "bounces": {"hard": 2, "soft": 1}, "keeps": {"winback": 3}},
    }, "paused": 4, "unsubscribed": 12, "bounced": 5}


def test_report_numbers_and_targets():
    md = em.report(stats_payload(), {"counts": {"abc": 2, "def": 1}, "pending": 1}, TODAY)
    assert md.startswith("## Week 2026-10-05 to 2026-10-11")
    assert "| Morning Brief | 200 | 70 | 35.0 % | 8 | 4.0 % |" in md
    assert "| IPO alerts | 20 | 9 | 45.0 % | 1 | 5.0 % |" in md
    assert "| **All** | **220** | **79** | **35.9 %** | **9** | **4.1 %** |" in md
    assert "Open rate 35.91 % (target > 35 %): on target" in md and "Unsubscribes per send 0.45 % (target < 0.3 %): off target" in md
    assert "Bounces: 2 hard, 1 soft" in md and "Win-back: 3 kept; 4 paused" in md and "Referrals (all time): 3, 1 pending" in md
    assert "not reported by IONOS" in md and "@" not in md


def test_no_sends_means_no_rates():
    md = em.report({"days": {}}, {}, TODAY)
    assert "no live sends this week" in md and "| **All** | **0** |" in md


def test_appends_once_and_writes_summary(tmp_path):
    out, summ = tmp_path / "EMAIL_METRICS.md", tmp_path / "summary.md"
    get = lambda path: stats_payload() if path.endswith("mail-stats") else {"counts": {}}   # noqa: E731
    assert em.main(["--out-md", str(out), "--summary", str(summ)], get=get, today=TODAY) == 0
    em.main(["--out-md", str(out)], get=get, today=TODAY)
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Email metrics") and text.count("## Week 2026-10-05") == 1
    assert "## Week 2026-10-05" in summ.read_text(encoding="utf-8")


def test_missing_plugin_writes_nothing(tmp_path):
    def boom(path):
        raise OSError("404")
    out = tmp_path / "m.md"
    assert em.main(["--out-md", str(out)], get=boom, today=TODAY) == 0 and not out.exists()


def test_live_sends_are_recorded_by_kind(monkeypatch, tmp_path):
    import brief_fixture as fx
    from mailer import brief as mb
    from mailer import send, subscribers
    from tools import morning_brief as runner
    orig = mb.collect
    monkeypatch.setattr(mb, "collect", lambda now=None, fetch=None, weekly=False: orig(fx.NOW, fx.make_fetch(), weekly=weekly))
    for k in ("DIGEST_PREVIEW_TO", "SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MAIL_LINK_SECRET", "s")
    monkeypatch.setenv("DIGEST_LIVE", "true")
    box = send.OutboxSender()
    monkeypatch.setattr(runner, "get_sender", lambda: box)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    monkeypatch.setattr(subscribers, "audience", lambda kind: ["a@example.com", "b@example.com"])
    assert runner.main(["--out", str(tmp_path), "--send", "--force"]) == 0
    assert stats.RECORDED == [("brief", 2)]


def test_workflow():
    wf = (em.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "email-metrics.yml").read_text(encoding="utf-8")
    assert "ubuntu-24.04" in wf and "'47 3 * * 1'" in wf and "GITHUB_STEP_SUMMARY" in wf and "pip install" not in wf
