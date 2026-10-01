"""Catch-up pacing (content/publish_pace.py) and the "Publisher stalled" issue (tools/publisher_health.py)."""
import datetime as _dt
import pathlib
import sqlite3

from content import publish_pace as pace
from tools import publisher_health as health

IST = pace.IST
ROOT = pathlib.Path(__file__).resolve().parents[1]


def db_with(tmp_path, utc_times):
    db = tmp_path / "published.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, published_at TIMESTAMP)")
    con.executemany("INSERT INTO published_articles (published_at) VALUES (?)", [(t,) for t in utc_times])
    con.commit()
    con.close()
    return db


# ---- pacing ------------------------------------------------------------------------------------------------
def test_on_track_keeps_normal_pace(tmp_path, monkeypatch):
    monkeypatch.delenv("DAILY_POST_TARGET", raising=False)
    now = _dt.datetime(2026, 10, 1, 12, 7, tzinfo=IST)                   # 12:07 IST -> 12 expected
    db = db_with(tmp_path, ["2026-10-01 05:00:00"] * 12)
    assert pace.posts_for_run(now, db)[0] == 2
    night = _dt.datetime(2026, 10, 1, 2, 7, tzinfo=IST)                 # 2 expected, 12 done -> 1 per run at night
    assert pace.posts_for_run(night, db)[0] == 1


def test_behind_after_outage_catches_up_but_never_more_than_3(tmp_path, monkeypatch):
    monkeypatch.delenv("DAILY_POST_TARGET", raising=False)
    now = _dt.datetime(2026, 10, 1, 21, 7, tzinfo=IST)                   # 21 expected, base 1 (after 20:59)
    db = db_with(tmp_path, ["2026-10-01 10:00:00"] * 17)                 # 17 done -> behind by 4
    n, why = pace.posts_for_run(now, db)
    assert n == 3 and "catch-up 3" in why
    (tmp_path / "b").mkdir()
    slightly = db_with(tmp_path / "b", ["2026-10-01 10:00:00"] * 20)
    assert pace.posts_for_run(now, slightly)[0] == 2                     # behind by 1 -> 1 + 1


def test_counts_only_today_in_ist(tmp_path):
    # IST midnight 1 Oct = 18:30 UTC 30 Sep: 18:00 UTC is yesterday (IST), 19:00 UTC is today.
    db = db_with(tmp_path, ["2026-09-30 18:00:00", "2026-09-30 19:00:00", "2026-10-01 01:00:00"])
    assert pace.posts_today(_dt.datetime(2026, 10, 1, 9, 0, tzinfo=IST), db) == 2


def test_missing_db_means_normal_pace(tmp_path):
    n, why = pace.posts_for_run(_dt.datetime(2026, 10, 1, 21, 7, tzinfo=IST), tmp_path / "none.db")
    assert n == 1 and "unavailable" in why


def test_target_is_configurable(tmp_path, monkeypatch):
    monkeypatch.setenv("DAILY_POST_TARGET", "36")
    now = _dt.datetime(2026, 10, 1, 12, 7, tzinfo=IST)                   # 18 expected
    assert pace.posts_for_run(now, db_with(tmp_path, ["2026-10-01 05:00:00"] * 15))[0] == 3


# ---- health ------------------------------------------------------------------------------------------------
def runs(*conclusions):
    return [{"conclusion": c, "url": f"https://github.com/x/actions/runs/{i}", "number": 100 - i}
            for i, c in enumerate(conclusions)]


def test_two_failures_in_a_row_is_stalled():
    a = health.assess(runs("failure", "failure", "success"), post=(4525, "https://ipobulletin.com/p", 2.5))
    assert a["stalled"] and a["fails"] == 2 and len(a["failed_runs"]) == 2
    one = health.assess(runs("failure", "success"), post=(1, "u", 0.5))
    assert not one["stalled"]


def test_stale_site_is_stalled_even_without_failures():
    a = health.assess(runs("success"), post=(1, "u", 3.4))
    assert a["stalled"] and "3.4 h old" in a["reasons"][0] and not a["recovered"]


def test_current_run_counts_first():
    a = health.assess(runs("failure", "success"), current="failure", run_url="https://run/now", post=(1, "u", 1.0))
    assert a["stalled"] and a["failed_runs"][0]["url"] == "https://run/now"
    ok = health.assess(runs("failure", "failure"), current="success", post=(1, "u", 0.2))
    assert ok["recovered"] and not ok["stalled"]


class FakeGH:
    def __init__(self, completed, issue=None):
        self.completed, self.issue, self.calls = completed, issue, []

    def runs(self, n=5):
        return self.completed

    def open_issue(self):
        return self.issue

    def create(self, body):
        self.calls.append(("create", body))
        self.issue = {"number": 7}
        return self.issue

    def update(self, num, body):
        self.calls.append(("update", num))

    def comment(self, num, text):
        self.calls.append(("comment", num))

    def close(self, num):
        self.calls.append(("close", num))


def test_opens_once_then_updates_never_duplicates(monkeypatch, capsys):
    gh = FakeGH(runs("failure", "failure"))
    post = lambda site: (4525, "https://ipobulletin.com/p", 4.0)
    assert health.main([], gh=gh, post_fn=post) == 0
    assert [c[0] for c in gh.calls] == ["create"] and "actions/runs/0" in gh.calls[0][1]
    health.main([], gh=gh, post_fn=post)
    assert [c[0] for c in gh.calls] == ["create", "update"]


def test_closes_on_recovery(monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_NUMBER", "999")
    gh = FakeGH(runs("failure", "failure"), issue={"number": 7})
    health.main(["--current", "success"], gh=gh, post_fn=lambda s: (1, "u", 0.1))
    assert gh.calls == [("comment", 7), ("close", 7)]


def test_nothing_to_do_when_healthy_and_no_issue():
    gh = FakeGH(runs("success", "failure"))
    health.main([], gh=gh, post_fn=lambda s: (1, "u", 0.5))
    assert gh.calls == []


def test_errors_never_fail_the_job():
    class Broken(FakeGH):
        def runs(self, n=5):
            raise RuntimeError("api down")
    assert health.main([], gh=Broken([]), post_fn=lambda s: None) == 0


# ---- workflows ---------------------------------------------------------------------------------------------
def test_workflows_pin_ubuntu_and_publish_does_not_stack():
    wf = ROOT / ".github" / "workflows"
    for f in wf.glob("*.yml"):
        assert "ubuntu-latest" not in f.read_text(), f.name
    pub = (wf / "publish.yml").read_text()
    assert "concurrency:" in pub and "group: publish" in pub and "timeout-minutes:" in pub
    assert "python -m content.publish_pace" in pub and "tools/publisher_health.py" in pub
    mon = (wf / "publish-monitor.yml").read_text()
    assert "ubuntu-24.04" in mon and "*/2" in mon and "issues: write" in mon
