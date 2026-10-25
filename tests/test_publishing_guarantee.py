"""Publishing guarantee: run outcomes, recovery mode, evergreen bank, retries, slot lock client, one alert per gap."""
import datetime as _dt
import json
import urllib.error

import pytest

from content import retry as R
from content import run_outcome as O
from content import slot_control as SC
from research import evergreen_bank as E
from tools import publisher_health as health

IST = O.IST


def at(h, m=0, day=9):
    return _dt.datetime(2026, 10, day, h, m, tzinfo=IST)


@pytest.fixture(autouse=True)
def fresh_run(monkeypatch):
    O._reset()
    for k in ("RECOVERY_MODE", "PUBLISH_END_HOUR", "PUBLISH_START_HOUR", "GITHUB_RUN_ID", "SLOT_REPORTS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SLOT_REPORTS", "off")
    yield
    O._reset()


# ---- 1. structured outcomes ------------------------------------------------------------------------------------
def test_outcomes_are_classified_and_recorded_newest_first(tmp_path, monkeypatch):
    t = tmp_path / "tracker.json"
    t.write_text(json.dumps({"recent_publishes": [{"id": 1}]}))
    O.note_skip("source story is 43 hours old (limit 36)")
    O.note_skip("source story is 40 hours old (limit 36)")
    O.note_skip("quality gate: near-duplicate of recent post 'X'")
    row = O.finish(path=t, now=at(8, 40))
    assert row["outcome"] == "no_candidate" and "hours old (limit 36) (x2)" in row["reason"]
    O._reset()
    O.note_draft(5016, "IPO date(s) not found: 9 Oct")
    assert O.finish(path=t, now=at(9, 10))["outcome"] == "held"
    O._reset()
    O.note_published(5044, "Anthropic ...")
    assert O.finish(path=t, now=at(11, 17))["outcome"] == "published"
    data = json.loads(t.read_text(encoding="utf-8"))
    assert [r["outcome"] for r in data["run_outcomes"]] == ["published", "held", "no_candidate"]
    assert data["recent_publishes"] == [{"id": 1}]                     # other tracker keys untouched


def test_api_errors_cap_and_pace_outcomes():
    O.note_api_error("gemini-2.5-flash: ServerError 503 UNAVAILABLE")
    O.note_skip("AI generation returned no article")
    assert O.classify()[0] == "api_error"
    O._reset()
    O.note("pace", "IST 23:10: daily cap 15 + 2 cap-exempt reached")
    assert O.classify()[0] == "cap_reached"
    assert O.pace_outcome("IST 06:40: outside the publishing window 07:00-24:00") == "outside_window"
    assert O.pace_outcome("IST 09:20: last post 12 min ago (min gap 25 min)") == "not_due"


def test_finalize_records_failed_only_when_the_run_recorded_nothing(tmp_path, monkeypatch):
    t = tmp_path / "tracker.json"
    monkeypatch.setattr(O, "TRACKER", t)
    monkeypatch.setenv("GITHUB_RUN_ID", "777")
    O.main(["finalize", "--status", "failure"])
    assert O.outcomes(t)[0]["outcome"] == "failed"
    O.main(["finalize", "--status", "failure"])
    assert len(O.outcomes(t)) == 1                                       # one record per run
    O.main(["record", "--from-pace", "--outcome", "x", "--reason", "IST 09:20: last post 12 min ago"])
    assert O.outcomes(t)[0]["outcome"] == "not_due" and len(O.outcomes(t)) == 1   # same run id replaces


# ---- 2. recovery mode ------------------------------------------------------------------------------------------
def rows(*outs, start=at(9, 40)):
    return [{"at": (start - _dt.timedelta(minutes=30 * i)).isoformat(), "outcome": o} for i, o in enumerate(outs)]


def test_two_empty_runs_in_the_window_trigger_recovery(tmp_path, monkeypatch):
    t = tmp_path / "tracker.json"
    t.write_text(json.dumps({"run_outcomes": rows("no_candidate", "not_due", "held", "published")}))
    assert O.empty_streak(O.outcomes(t), now=at(10)) == 2
    assert O.recovery_due(now=at(10), path=t)
    assert not O.recovery_due(now=at(10), path=t, below_cap=False)        # cap reached: nothing is owed
    t.write_text(json.dumps({"run_outcomes": rows("no_candidate", "published")}))
    assert not O.recovery_due(now=at(10), path=t)
    t.write_text(json.dumps({"run_outcomes": rows("no_candidate", "api_error", start=at(6, 30))}))
    assert not O.recovery_due(now=at(6, 45), path=t)                      # outside 07:00-23:00
    monkeypatch.setenv("RECOVERY_MODE", "on")
    assert O.recovery_due(now=at(6, 45), path=t)                          # dispatched with recovery=true


def test_pipeline_recovery_widens_search_and_keeps_every_gate():
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "run_pipeline.py").read_text(encoding="utf-8")
    assert "run_outcome.recovery_due(" in src and "nse_upcoming_items()" in src and "_fresh_evergreen(" in src
    assert "verify_target = max(3, MAX_POSTS_PER_RUN) if recovery" in src
    loop = src[src.index("for item in all_items:"):src.index('print(f"[VERIFIED]')]
    assert "stale_reason(item)" in loop and "check_not_already_listed" in loop     # freshness + listed gate stay
    assert "rules.check_dates_grounded(" in src and "check_not_already_listed(title, content_html" in src
    assert "run_outcome.finish()" in src and "slot_control.acquire()" in src


# ---- evergreen bank ---------------------------------------------------------------------------------------------
def test_bank_has_60_plus_distinct_topics_and_safe_briefs():
    assert len(E.TOPICS) >= 60 and len({E.topic_id(t) for t, _ in E.TOPICS}) == len(E.TOPICS)
    it = E.item(*E.TOPICS[0], today=_dt.date(2026, 10, 9))
    assert it["evergreen"] and it["category"] == "IPO Guides" and "do not state calendar dates" in it["summary"]
    for _, headline in E.TOPICS:
        assert 30 <= len(headline) <= 90 and not any(c.isdigit() for c in headline.split(":")[0][-4:])


def test_bank_skips_topics_used_in_14_days_or_covered_by_a_recent_title():
    today = _dt.date(2026, 10, 9)
    # TOPIC 0 used 4 days ago (rejected), TOPIC 1 used 15 days ago (allowed after 14 days)
    used = {E.topic_id(E.TOPICS[0][0]): "2026-10-05", E.topic_id(E.TOPICS[1][0]): "2026-09-24"}
    titles = ["How to Check Your IPO Allotment Status Online"]               # covers "IPO Allotment Status Check"
    got = [c["company"] for c in E.candidates(80, titles, today=today, used=used)]
    assert E.TOPICS[0][0] not in got                                        # used 4 days ago
    assert E.TOPICS[1][0] in got                                            # used 15 days ago: allowed again (>14 days)
    assert "IPO Allotment Status Check" not in got
    assert got[-1] == E.TOPICS[1][0]                                         # least recently used first


def test_bank_usage_is_saved(tmp_path):
    f = tmp_path / "used.json"
    E.mark_used("ASBA Process", _dt.date(2026, 10, 9), path=f)
    assert json.loads(f.read_text(encoding="utf-8")) == {"asba-process": "2026-10-09"}


def test_evergreen_explainers_skip_single_issue_lot_checks():
    from content.article_generator import validate_article_facts
    body = ("<p><strong>MUMBAI / NEW DELHI, OCTOBER 09, 2026</strong> — How the grey market works.</p>"
            + "".join(f"<p>According to SEBI rules, point {i} explains how GMP quotes are informal and unregulated "
                      f"and research from exchanges shows why investors should treat them with care.</p>" for i in range(12))
            + "<p>SEBI Compliance &amp; Statutory Disclaimer: for education only. Sources: SEBI, NSE, BSE.</p>")
    art = {"title": "What GMP Really Tells You About an IPO", "content_html": body}
    ok, why = validate_article_facts(art, None, source_item={"title": "x", "evergreen": True})
    assert ok, why
    ok, why = validate_article_facts(art, None, source_item={"title": "x"})
    assert not ok and "lot-size" in why


# ---- 3. retries ---------------------------------------------------------------------------------------------------
def test_transient_errors_retry_then_succeed_and_permanent_ones_fail_fast():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.HTTPError("u", 503, "Service Unavailable", {}, None)
        return "ok"
    assert R.call(flaky, sleep=sleeps.append) == "ok" and len(calls) == 3 and sleeps == [2.0, 6.0]

    def denied():
        calls.append(1)
        raise urllib.error.HTTPError("u", 401, "Unauthorized", {}, None)
    calls.clear()
    with pytest.raises(urllib.error.HTTPError):
        R.call(denied, sleep=sleeps.append)
    assert len(calls) == 1
    assert R.is_transient(RuntimeError("503 UNAVAILABLE. The model is overloaded."))
    assert not R.is_transient(ValueError("invalid JSON"))


def test_backup_model_first_and_no_claude_by_default(monkeypatch):
    from content import article_generator as AG
    monkeypatch.setenv("MODEL_PREFERENCE", "backup")
    assert AG.backup_first(["gemini-2.5-flash", "gemini-2.0-flash"]) == ["gemini-2.0-flash", "gemini-2.5-flash"]
    monkeypatch.delenv("ALLOW_CLAUDE_FALLBACK", raising=False)
    assert not AG.claude_fallback_enabled()


def test_wordpress_retry_never_creates_a_second_post(monkeypatch):
    from publisher import wp_client as W
    monkeypatch.setattr(W, "get_or_create_category", lambda name: 7)
    monkeypatch.setattr(R, "DELAYS", (0.0, 0.0))
    monkeypatch.setattr(R.time, "sleep", lambda s: None)
    posts = []

    def urlopen(req, timeout=0):
        if req.get_method() == "POST":
            posts.append(1)
            raise TimeoutError("timed out")                 # created server-side, response lost
        raise AssertionError("unexpected GET")
    monkeypatch.setattr(W.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(W, "_find_post_by_title", lambda title, headers: {"id": 99, "link": "l", "status": "draft",
                                                                          "title": {"rendered": title}})
    res = W.publish_post("A title", "<p>x</p>", "IPO Guides", [], status="draft")
    assert res["id"] == 99 and len(posts) == 1


# ---- slot lock / outcome client -----------------------------------------------------------------------------------
def test_slot_lock_grants_refuses_and_fails_open():
    assert SC.slot_id(at(8, 25)) == "2026-10-09T08"
    sent = []
    assert SC.acquire("2026-10-09T08", "L1", post=lambda p, b: sent.append((p, b)) or {"granted": True})[0]
    assert sent[0] == ("slot-lock", {"slot": "2026-10-09T08", "layer": "L1", "ttl": 900})
    ok, why = SC.acquire("s", "L1", post=lambda p, b: {"granted": False, "holder": "L2"})
    assert not ok and "L2" in why

    def gone(p, b):
        raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)
    assert SC.acquire("s", "L1", post=gone)[0]                          # plugin < 1.4.0: publish as before
    assert not SC.report("held", "x", post=gone)


# ---- 4. escalation: one email per gap ------------------------------------------------------------------------------
class FakeGH:
    def __init__(self, issue=None):
        self.issue, self.made, self.updated = issue, [], []

    def runs(self, n):
        return [{"conclusion": "success", "url": "u", "number": 1}]

    def open_issue(self):
        return self.issue

    def create(self, body):
        self.issue = {"number": 70, "body": body}
        self.made.append(body)
        return self.issue

    def update(self, num, body):
        self.issue = {"number": num, "body": body}
        self.updated.append(body)


def test_gap_over_90_minutes_emails_the_owner_once(monkeypatch, tmp_path):
    t = tmp_path / "tracker.json"
    t.write_text(json.dumps({"run_outcomes": rows("no_candidate", "held", "api_error")}))
    monkeypatch.setattr(O, "TRACKER", t)
    monkeypatch.setattr(health, "window_age_hours", lambda age, now=None: age)
    mails = []
    monkeypatch.setattr(health, "send_owner_email", lambda subject, text: mails.append(text) or True)
    gh = FakeGH()
    post = lambda site: (5014, "https://ipobulletin.com/x/", 2.0)           # noqa: E731
    health.main([], gh=gh, post_fn=post, count_fn=lambda site: 1)
    assert len(mails) == 1 and "Last 3 publish runs:" in mails[0] and "no_candidate" in mails[0]
    assert gh.made and health.marker("5014") in gh.issue["body"]
    health.main([], gh=gh, post_fn=post, count_fn=lambda site: 1)          # same gap: issue updated, no email
    assert len(mails) == 1 and gh.updated
    health.main([], gh=gh, post_fn=lambda site: (5050, "u", 2.0), count_fn=lambda site: 2)   # a new gap
    assert len(mails) == 2


def test_owner_email_needs_configuration(monkeypatch):
    monkeypatch.delenv("OWNER_ALERT_TO", raising=False)
    monkeypatch.delenv("DIGEST_PREVIEW_TO", raising=False)
    assert health.send_owner_email("s", "t") is False
