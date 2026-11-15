"""Catch-up pacing (content/publish_pace.py) and the "Publisher stalled" issue (tools/publisher_health.py)."""
import datetime as _dt
import pathlib
import sqlite3

import pytest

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
def at(h, m=7, day=2):
    return _dt.datetime(2026, 10, day, h, m, tzinfo=IST)


def utc(dt):
    return dt.astimezone(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@pytest.fixture(autouse=True)
def pace_env(monkeypatch, tmp_path):
    for k in ("DAILY_POST_CAP", "CAP_EXEMPT_PER_DAY", "MIN_GAP_MINUTES", "PUBLISH_START_HOUR", "PUBLISH_END_HOUR",
              "PUBLISH_STALE_HOURS", "GITHUB_EVENT_NAME", "FORCE_PUBLISH"):
        monkeypatch.delenv(k, raising=False)
    # This file pins the original single-post timetable (14 slots, nothing after 20:30). Dual slots
    # (20,21,22,23 -> update + new post) are covered by tests/test_dual_slot.py.
    monkeypatch.setenv("DUAL_SLOT_HOURS", "off")
    monkeypatch.setattr(pace, "PUBLISH_LOG", tmp_path / "publish_log.jsonl")


def test_only_inside_the_ist_window(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    db = db_with(tmp_path, [])
    assert pace.posts_for_run(at(6, 59), db)[0] == 0 and "outside the publishing window" in pace.posts_for_run(at(6, 59), db)[1]
    assert pace.posts_for_run(at(7, 7), db)[0] == 1
    assert pace.posts_for_run(at(20, 7), db)[0] == 1
    assert pace.posts_for_run(at(20, 31), db)[0] == 0
    assert pace.posts_for_run(at(21, 7), db)[0] == 0


def test_about_an_hour_between_posts_one_per_run(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    db = db_with(tmp_path, [utc(at(9, 7))])
    n, why = pace.posts_for_run(at(9, 50), db)
    assert n == 0 and "min gap 55" in why
    assert pace.posts_for_run(at(10, 7), db)[0] == 1                      # the next hourly run (~60 min)
    assert pace.posts_for_run(at(10, 2), db)[0] == 1                      # a slightly early run (55 min) too


def test_fourteen_slots_spread_over_the_day_never_by_noon(tmp_path, monkeypatch):
    """Simulate the hourly runs at :07 from midnight: posts only 07:07-20:07, one per run, 14 in total."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    monkeypatch.setenv("DAILY_POST_CAP", "14")
    db = db_with(tmp_path, [])
    times = []
    for h in range(24):
        now = at(h)
        if pace.slot(now, db)[0] in ("regular", "update"):
            con = sqlite3.connect(str(db))
            con.execute("INSERT INTO published_articles (published_at) VALUES (?)", (utc(now),))
            con.commit()
            con.close()
            times.append(h)
    assert len(times) == 14 and times[0] == 7 and times[-1] == 20
    assert pace.slot(at(20, 31), db)[0] == ""                             # after 20:30 IST: blocked
    assert pace.slot(at(21), db)[0] == ""                                # after window: blocked
    assert sum(1 for h in times if h < 12) == 5                           # not used up by noon (7, 8, 9, 10, 11)


def test_timetable_slot_types():
    new_slots = [h for h, info in pace.SLOT_TIMETABLE.items() if info["type"] == "new"]
    update_slots = [h for h, info in pace.SLOT_TIMETABLE.items() if info["type"] == "update"]
    assert len(new_slots) == 8
    assert len(update_slots) == 6
    assert len(pace.SLOT_TIMETABLE) == 14
    assert 7 in new_slots and 8 in new_slots and 9 in new_slots
    assert 10 in update_slots and 11 in update_slots
    assert 20 in update_slots


def test_daily_post_cap_defaults_to_fourteen(monkeypatch):
    monkeypatch.delenv("DAILY_POST_CAP", raising=False)
    assert pace.daily_cap() == 14


def test_default_daily_cap_fourteen_enforces_fourteen_regular_slots(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    monkeypatch.delenv("DAILY_POST_CAP", raising=False)
    db = db_with(tmp_path, [])
    times = []
    for h in range(24):
        now = at(h)
        if pace.slot(now, db)[0] in ("regular", "update"):
            con = sqlite3.connect(str(db))
            con.execute("INSERT INTO published_articles (published_at) VALUES (?)", (utc(now),))
            con.commit()
            con.close()
            times.append(h)
    assert len(times) == 14 and times[0] == 7 and times[-1] == 20
    assert pace.slot(at(20, 31), db)[0] == ""


def test_simulated_day_produces_at_most_eight_new_posts(tmp_path, monkeypatch):
    """Simulated day 07:07->20:07 produces <= 8 new posts and 6 update slots (14 slots total)."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    monkeypatch.setenv("DAILY_POST_CAP", "14")
    monkeypatch.setenv("MAX_NEW_POSTS", "8")
    log_file = tmp_path / "publish_log.jsonl"
    monkeypatch.setattr(pace, "PUBLISH_LOG", log_file)
    db = db_with(tmp_path, [])

    new_slots = []
    update_slots = []
    for h in range(24):
        now = at(h)
        mode, why = pace.slot(now, db, log=log_file)
        if mode == "regular":
            new_slots.append(h)
            pace.log_published(f"New Post {h}", h, "regular", log=log_file, now=now)
            con = sqlite3.connect(str(db))
            con.execute("INSERT INTO published_articles (published_at) VALUES (?)", (utc(now),))
            con.commit()
            con.close()
        elif mode == "update":
            update_slots.append(h)
            pace.log_published(f"Living Update {h}", h, "living-update", log=log_file, now=now)
            con = sqlite3.connect(str(db))
            con.execute("INSERT INTO published_articles (published_at) VALUES (?)", (utc(now),))
            con.commit()
            con.close()

    assert len(new_slots) == 8
    assert len(update_slots) == 6
    assert len(new_slots) + len(update_slots) == 14
    assert new_slots == [7, 8, 9, 12, 13, 17, 18, 19]
    assert update_slots == [10, 11, 14, 15, 16, 20]


def test_update_slots_never_create_a_new_post(tmp_path, monkeypatch):
    """Update slots (hours 10, 11, 14, 15, 16, 20) return mode 'update', never 'regular'."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    log_file = tmp_path / "publish_log.jsonl"
    monkeypatch.setattr(pace, "PUBLISH_LOG", log_file)
    db = db_with(tmp_path, [])

    update_hours = [10, 11, 14, 15, 16, 20]
    for h in update_hours:
        mode, why = pace.slot(at(h), db, log=log_file)
        assert mode == "update", f"Hour {h} returned mode {mode} instead of 'update'"
        assert "update slot" in why


def test_twenty_one_run_does_nothing(tmp_path, monkeypatch):
    """The 21:00 IST run does nothing (0 posts, outside window)."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    db = db_with(tmp_path, [])
    n, why = pace.posts_for_run(at(21, 0), db)
    assert n == 0
    assert "outside the publishing window" in why
    n_cutoff, why_cutoff = pace.posts_for_run(at(20, 31), db)
    assert n_cutoff == 0
    assert "outside the publishing window" in why_cutoff


def test_catchup_mode_cannot_exceed_eight_new(tmp_path, monkeypatch):
    """Catch-up mode can never exceed 8 new articles even if enabled."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    monkeypatch.delenv("FORCE_PUBLISH", raising=False)
    monkeypatch.setenv("CATCHUP_POSTS", "on")
    monkeypatch.setenv("MAX_NEW_POSTS", "8")
    monkeypatch.setenv("DAILY_POST_CAP", "14")
    log_file = tmp_path / "publish_log.jsonl"
    monkeypatch.setattr(pace, "PUBLISH_LOG", log_file)
    db = db_with(tmp_path, [])

    # Pre-populate 7 new posts
    for i in range(7):
        pace.log_published(f"Post {i}", i, "regular", log=log_file, now=at(7 + i))

    # At hour 17 (a new slot), with 7 new already, remaining new = 1 (< 2).
    # Catch-up mode must NOT allow 2!
    n, why = pace.posts_for_run(at(17), db, log=log_file)
    assert n <= 1, f"Catch-up returned {n} when only 1 new post was remaining under cap"

    # In an update slot (hour 10), with 2 posts so far (hour 7 & 8), catch-up mode must NEVER return 2
    log_up = tmp_path / "log_up.jsonl"
    pace.log_published("Post 7", 7, "regular", log=log_up, now=at(7))
    pace.log_published("Post 8", 8, "regular", log=log_up, now=at(8))
    n_up, why_up = pace.posts_for_run(at(10), db, log=log_up)
    assert n_up == 1, f"Update slot returned {n_up} instead of 1"
    assert "update" in why_up


def test_living_article_active_ipo_update(tmp_path, monkeypatch):
    """Verify finding active IPO and updating canonical living post."""
    from publisher import living_article as la
    monkeypatch.setattr(la, "DATA_DIR", tmp_path)
    monkeypatch.setattr(la, "DB_FILE", tmp_path / "published.db")

    con = sqlite3.connect(str(tmp_path / "published.db"))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, wp_post_id INTEGER, title TEXT, source_url TEXT, published_at TIMESTAMP, category TEXT, entity TEXT, status TEXT DEFAULT 'publish')")
    con.execute("INSERT INTO published_articles (wp_post_id, title, source_url, published_at, category, entity) VALUES (?, ?, ?, ?, ?, ?)",
                (4242, "Apex Solar SME IPO: GMP, Subscription & Review", "https://ipobulletin.com/apex-solar-sme-ipo/",
                 utc(at(8)), "SME IPO", "Apex Solar"))
    con.commit()
    con.close()

    mock_calendar = [{
        "companyName": "Apex Solar Limited",
        "issueStartDate": "2026-10-01",
        "issueEndDate": "2026-10-03",
        "listingDate": "2026-10-02",
        "priceBand": "115-120",
        "issueSize": "45"
    }]

    target = la.find_active_ipo_due_for_update(at(10), calendar_data=mock_calendar)
    assert target is not None
    assert target["entity"] == "Apex Solar Limited"
    assert target["canonical"]["id"] == 4242
    assert target["milestone"] == "listing-day"

    updates_done = []
    def mock_getter(wp_id):
        return "<p>Apex Solar is an emerging solar cell manufacturer in Gujarat with solid financials.</p>"
    def mock_updater(post_id, updated_content, **kw):
        updates_done.append((post_id, updated_content))
        return True

    res = la.refresh_active_ipo_living_article(at(10), calendar_data=mock_calendar, content_getter=mock_getter, post_updater=mock_updater)
    assert res is not None
    assert res["id"] == 4242
    assert len(updates_done) == 1
    assert "Live IPO Lifecycle Update" in updates_done[0][1]
    assert "Listing debut today" in updates_done[0][1]




def test_cap_is_per_ist_calendar_day_not_utc(tmp_path):
    # 14 posts on 2 Oct IST, the last at 20:07 IST; IST midnight resets, UTC midnight (05:30 IST) does not
    db = db_with(tmp_path, [utc(at(8))] * 13 + [utc(at(20))])
    assert pace.posts_today(at(20, 15), db) == 14
    assert pace.posts_today(at(7, 7, day=3), db) == 0
    assert pace.posts_for_run(at(7, 7, day=3), db)[0] == 1


def test_cap_then_two_cap_exempt_slots(tmp_path, monkeypatch):
    monkeypatch.setenv("DAILY_POST_CAP", "14")
    db = db_with(tmp_path, [utc(at(8))] * 14)
    mode, why = pace.slot(at(15), db)
    assert mode == "cap-exempt" and "daily cap 14 reached; breaking news only (0/2" in why
    pace.log_published("Acme IPO allotment out", 1, "cap-exempt", "new hard fact: allotment", now=at(15))
    pace.log_published("Beta IPO lists at 12% premium", 2, "cap-exempt", "new hard fact: listing", now=at(17))
    pace.log_published("Gamma IPO preview", 3, "regular", now=at(17))
    assert pace.exempt_today(at(18)) == 2 and pace.exempt_today(at(8, day=3)) == 0
    con = sqlite3.connect(str(db))
    con.executemany("INSERT INTO published_articles (published_at) VALUES (?)", [(utc(at(15)),), (utc(at(17)),)])
    con.commit()
    con.close()
    mode, why = pace.slot(at(19), db)
    assert mode == "" and "daily cap 14 + 2 cap-exempt reached" in why


def test_counts_only_today_in_ist(tmp_path):
    # IST midnight 1 Oct = 18:30 UTC 30 Sep: 18:00 UTC is yesterday (IST), 19:00 UTC is today.
    db = db_with(tmp_path, ["2026-09-30 18:00:00", "2026-09-30 19:00:00", "2026-10-01 01:00:00"])
    assert pace.posts_today(_dt.datetime(2026, 10, 1, 9, 0, tzinfo=IST), db) == 2


def test_missing_db_means_normal_pace(tmp_path):
    n, why = pace.posts_for_run(_dt.datetime(2026, 10, 1, 20, 7, tzinfo=IST), tmp_path / "none.db")
    assert n == 1 and "unavailable" in why


def test_cap_is_configurable(tmp_path, monkeypatch):
    monkeypatch.setenv("DAILY_POST_CAP", "4")
    monkeypatch.setenv("CAP_EXEMPT_PER_DAY", "0")
    n, why = pace.posts_for_run(at(20), db_with(tmp_path, [utc(at(8))] * 4))
    assert n == 0, why


# ---- health ------------------------------------------------------------------------------------------------
def runs(*conclusions):
    return [{"conclusion": c, "url": f"https://github.com/x/actions/runs/{i}", "number": 100 - i}
            for i, c in enumerate(conclusions)]


def test_two_failures_in_a_row_is_stalled():
    a = health.assess(runs("failure", "failure", "success"), post=(4525, "https://ipobulletin.com/p", 2.5))
    assert a["stalled"] and a["fails"] == 2 and len(a["failed_runs"]) == 2
    one = health.assess(runs("failure", "success"), post=(1, "u", 0.5))
    assert not one["stalled"]


def test_gap_over_three_hours_inside_the_window_is_stalled():
    a = health.assess(runs("success"), post=(1, "u", 3.4), now=at(15))
    assert a["stalled"] and "no post for 3.4 h inside 07:00-21:00 IST" in a["reasons"][0] and not a["recovered"]


def test_night_gap_and_up_to_16_a_day_are_healthy():
    assert not health.assess(runs("success"), post=(1, "u", 1.0), now=at(15), today=8)["stalled"]
    assert not health.assess(runs("success"), post=(1, "u", 2.9), now=at(15), today=14)["stalled"]  # cap reached
    assert not health.assess(runs("success"), post=(1, "u", 9.0), now=at(5))["stalled"]        # night: not counted
    assert not health.assess(runs("success"), post=(1, "u", 9.5), now=at(8, 10))["stalled"]   # only 70 min of window
    assert health.assess(runs("success"), post=(1, "u", 9.5), now=at(10, 30))["stalled"]
    assert not health.assess(runs("success"), post=(1, "u", 0.5), now=at(15), today=16)["stalled"]
    a = health.assess(runs("success"), post=(1, "u", 0.5), now=at(15), today=17)
    assert a["stalled"] and "17 posts today (IST), more than the 16 allowed" in a["reasons"][0]


def test_missed_slot_alert_after_90_minutes_under_the_cap(monkeypatch):
    monkeypatch.delenv("MISSED_SLOT_MINUTES", raising=False)
    a = health.assess(runs("success"), post=(1, "u", 1.6), now=at(15), today=6)
    assert a["stalled"] and "missed slot: no post for 96 min" in a["reasons"][0] and not a["recovered"]
    assert not health.assess(runs("success"), post=(1, "u", 1.4), now=at(15), today=6)["stalled"]
    assert not health.assess(runs("success"), post=(1, "u", 1.6), now=at(21, 30), today=6)["stalled"]  # after window / 20:30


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
    assert health.main([], gh=gh, post_fn=post, count_fn=lambda s: None) == 0
    assert [c[0] for c in gh.calls] == ["create"] and "actions/runs/0" in gh.calls[0][1]
    health.main([], gh=gh, post_fn=post, count_fn=lambda s: None)
    assert [c[0] for c in gh.calls] == ["create", "update"]


def test_closes_on_recovery(monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_NUMBER", "999")
    gh = FakeGH(runs("failure", "failure"), issue={"number": 7})
    health.main(["--current", "success"], gh=gh, post_fn=lambda s: (1, "u", 0.1), count_fn=lambda s: None)
    assert gh.calls == [("comment", 7), ("close", 7)]


def test_nothing_to_do_when_healthy_and_no_issue():
    gh = FakeGH(runs("success", "failure"))
    health.main([], gh=gh, post_fn=lambda s: (1, "u", 0.5), count_fn=lambda s: None)
    assert gh.calls == []


def test_errors_never_fail_the_job():
    class Broken(FakeGH):
        def runs(self, n=5):
            raise RuntimeError("api down")
    assert health.main([], gh=Broken([]), post_fn=lambda s: None, count_fn=lambda s: None) == 0


# ---- workflows ---------------------------------------------------------------------------------------------
def test_workflows_pin_ubuntu_and_publish_does_not_stack():
    wf = ROOT / ".github" / "workflows"
    for f in wf.glob("*.yml"):
        assert "ubuntu-latest" not in f.read_text(encoding="utf-8"), f.name
    pub = (wf / "publish.yml").read_text(encoding="utf-8")
    assert "concurrency:" in pub and "group: publish" in pub and "timeout-minutes:" in pub
    assert "python -m content.publish_pace" in pub and "tools/publisher_health.py" in pub
    mon = (wf / "publish-monitor.yml").read_text(encoding="utf-8")
    assert "ubuntu-24.04" in mon and "*/2" in mon and "issues: write" in mon


def test_drafts_held_for_review_dont_use_a_slot(tmp_path):
    """8 Oct: a draft held by the quality gate at 09:21 IST counted as the hour's post, so 09:51 skipped."""
    db = tmp_path / "published.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, published_at TIMESTAMP, status TEXT DEFAULT 'publish')")
    con.executemany("INSERT INTO published_articles (published_at, status) VALUES (?, ?)",
                    [(utc(at(7, 9)), "publish"), (utc(at(8, 18)), "publish"), (utc(at(9, 21)), "draft")])
    con.commit()
    con.close()
    assert pace.posts_today(at(9, 51), db) == 2
    assert pace.last_post_at(db) == at(8, 18).astimezone(_dt.timezone.utc).replace(second=0)
    assert pace.posts_for_run(at(9, 51), db)[0] == 1


def test_record_published_marks_drafts(tmp_path, monkeypatch):
    from content import dedup
    monkeypatch.setattr(dedup, "DB_PATH", tmp_path / "p.db")
    dedup.record_published("https://x/a", "A real story", 1, "IPO News & Analysis")
    dedup.record_published("https://x/b", "A held story", 2, "IPO News & Analysis", status="draft")
    con = sqlite3.connect(str(tmp_path / "p.db"))
    assert con.execute("SELECT wp_post_id, status FROM published_articles ORDER BY id").fetchall() == [(1, "publish"), (2, "draft")]
    con.close()
    assert pace.posts_today(_dt.datetime.now(IST), tmp_path / "p.db") == 1


def test_pipeline_skips_stale_stories_before_generating_and_drafts_dont_end_the_run():
    src = (ROOT / "run_pipeline.py").read_text(encoding="utf-8")
    assert "[SKIP STALE]" in src and src.index("[SKIP STALE]") < src.index("article_data = generate_article(item")
    draft = src.index('if post_result and post_status == "draft":')
    assert 'status="draft")' in src[draft:draft + 900] and "continue" in src[draft:draft + 900]


def test_watchdog_never_sends_a_topic_and_pipeline_ignores_the_old_one():
    php = (ROOT / "wp-plugin" / "ipob-publisher" / "ipob-publisher.php").read_text(encoding="utf-8")
    assert "Watchdog Auto-Recovery" not in php
    src = (ROOT / "run_pipeline.py").read_text(encoding="utf-8")
    assert "Ignoring watchdog status text as a topic" in src
    import re as _re
    rx = _re.compile(r"(?i)watchdog\b|auto-?recovery\b")
    assert rx.match("Watchdog Auto-Recovery: missed hourly slot") and not rx.match("HD Fire Protect IPO")


# ---- 9 Oct stall: stale first story, evergreen topics retried, today's date held as an IPO date ----------------
def test_stale_stories_are_dropped_while_the_queue_is_built():
    """A stale first story must not fill the run's only slot (the 9 Oct 07:09-09:xx IST stall)."""
    src = (ROOT / "run_pipeline.py").read_text(encoding="utf-8")
    loop = src[src.index("for item in all_items:"):src.index("print(f\"[VERIFIED]")]
    assert "stale_reason(item)" in loop and loop.index("stale_reason(item)") < loop.index("verify_and_ground_topic")


def test_stale_reason(monkeypatch):
    import run_pipeline as rp
    old = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=43)).isoformat()
    new = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=2)).isoformat()
    assert "43 hours old" in rp.stale_reason({"title": "SEBI pauses Inox Clean Energy IPO", "published_at": old})
    assert rp.stale_reason({"title": "HD Fire Protect IPO opens", "published_at": new}) == ""


def test_cap_exempt_slot_never_writes_a_fallback_topic():
    import run_pipeline as rp
    item = {"source": "IPO Bulletin Research Bureau", "title": "SEBI T+3 IPO Listing Cycle Explained: Allotment Timelines",
            "url": "https://ipobulletin.com/research-desk/sebi-t+3-listing-cycle-20261009"}
    assert rp.is_fallback_item(item) and not rp.is_fallback_item({"source": "Livemint", "url": "https://x.example/a"})
    src = (ROOT / "run_pipeline.py").read_text(encoding="utf-8")
    assert 'pace_mode == "cap-exempt" and (is_fallback_item(item)' in src


def test_fallback_skips_topics_covered_in_the_window(monkeypatch):
    from research import fallback_topics as fb
    from quality import publish_rules as rules
    monkeypatch.setattr(rules, "same_company_hours", lambda: 48)
    monkeypatch.setattr(rules, "recent_site_posts", lambda hours, get=None: [
        {"id": 5001, "title": "SEBI T+3: Faster Allotment & Listing Boosts Investor Liquidity"},
        {"id": 4996, "title": "Grey Market Premium: Navigating Informal IPO Market Risks"},
        {"id": 4900, "title": "Anchor Investor Lock-In Expiry: What Changes for Post-IPO Shares"},
    ])
    assert fb.covered_recently("SEBI T+3 Listing Cycle", "SEBI T+3 IPO Listing Cycle Explained")
    assert fb.covered_recently("Grey Market Premium Mechanics", "How Grey Market Premium (GMP) Works")
    assert fb.covered_recently("Anchor Investor Lock-In", "Anchor Investor Lock-In Rules: 30-Day vs 90-Day")
    assert not fb.covered_recently("SME IPO Migration Rules", "SME to Mainboard Migration Explained")
    monkeypatch.setattr(fb, "is_duplicate", lambda *a, **k: False)
    assert fb.get_fallback_topics(3) == []


def test_evergreen_explainer_may_state_todays_date():
    from quality import publish_rules as rules
    today = _dt.datetime.now(rules.IST).date()
    html = f"<p>As of {today.day} {today.strftime('%b')}, SEBI's T+3 rule means listing happens three days after closing.</p>"
    title = "SEBI T+3 IPO Listing Cycle Explained"
    ok, why = rules.check_dates_grounded(title, html, "IPO Guides", item={"source": "IPO Bulletin Research Bureau"})
    assert ok, why
    ok, why = rules.check_dates_grounded("HD Fire Protect IPO opens", html.replace("SEBI's T+3 rule means", "HD Fire Protect IPO"),
                                         "IPO News & Analysis", item={"source": "Livemint"}, links={})
    assert not ok and "not found" in why


def test_l1_finalize_and_cap_reached_report_to_wordpress(tmp_path, monkeypatch):
    from content import run_outcome as ro, slot_control as sc
    monkeypatch.setattr(ro, "TRACKER", tmp_path / "tracker.json")
    monkeypatch.setenv("GITHUB_RUN_ID", "run-42")
    monkeypatch.setenv("GITHUB_RUN_NUMBER", "42")
    monkeypatch.delenv("SLOT_REPORTS", raising=False)
    sent = []
    monkeypatch.setattr(sc, "report", lambda outcome, reason="", **kw: (sent.append((outcome, reason, kw)), True)[1])

    # Neutral pace outcome ('not_due') is recorded locally but not sent to WordPress
    assert ro.main(["record", "--from-pace", "--outcome", "not_due", "--reason", "last post 12 min ago"]) == 0
    assert sent == []

    # Non-neutral pace outcome ('cap_reached') IS sent to WordPress
    monkeypatch.setenv("GITHUB_RUN_ID", "run-43")
    assert ro.main(["record", "--from-pace", "--outcome", "not_due", "--reason", "daily cap 10 reached"]) == 0
    assert len(sent) == 1 and sent[0][0] == "cap_reached"

    # Crash / timeout ('finalize') on a run that didn't record an outcome IS sent to WordPress as 'failed'
    monkeypatch.setenv("GITHUB_RUN_ID", "run-44")
    assert ro.main(["finalize", "--status", "failure"]) == 0
    assert len(sent) == 2 and sent[1][0] == "failed" and "failure" in sent[1][1]


def test_living_article_unchanged_facts_no_update_no_indexnow(tmp_path, monkeypatch):
    """Verifies that when an IPO's facts have not changed, no update is made and IndexNow is never called."""
    from publisher import living_article as la
    monkeypatch.setattr(la, "DATA_DIR", tmp_path)
    monkeypatch.setattr(la, "DB_FILE", tmp_path / "published.db")
    monkeypatch.setattr(la, "FACTS_FILE", tmp_path / "living_article_facts.json")

    con = sqlite3.connect(str(tmp_path / "published.db"))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, wp_post_id INTEGER, title TEXT, source_url TEXT, published_at TIMESTAMP, category TEXT, entity TEXT, status TEXT DEFAULT 'publish')")
    con.execute("INSERT INTO published_articles (wp_post_id, title, source_url, published_at, category, entity) VALUES (?, ?, ?, ?, ?, ?)",
                (5501, "Sathya Auto IPO Review & Subscription", "https://ipobulletin.com/sathya-auto-ipo/",
                 utc(at(8)), "Mainboard IPO", "Sathya Auto"))
    con.commit()
    con.close()

    mock_calendar = [{
        "companyName": "Sathya Auto Components Limited",
        "issueStartDate": "2026-10-01",
        "issueEndDate": "2026-10-05",
        "subscription": {
            "timesSubscribed": "2.40",
            "categories": {"retail": "4.20", "qib": "1.10", "nii": "3.50"}
        },
        "gmp": "45"
    }]

    updates_made = []
    indexnow_calls = []

    def mock_getter(wp_id):
        return "<p>Sathya Auto is a leading automotive components manufacturer.</p>"

    def mock_updater(post_id, updated_content, facts_changed=False, **kw):
        updates_made.append((post_id, updated_content, facts_changed))
        return True

    import seo.indexnow_client as inc
    monkeypatch.setattr(inc, "submit_to_indexnow", lambda urls: indexnow_calls.append(urls))

    # 1. First run: facts are new -> update should succeed and record facts hash
    res1 = la.refresh_active_ipo_living_article(
        at(10),
        calendar_data=mock_calendar,
        content_getter=mock_getter,
        post_updater=mock_updater
    )
    assert res1 is not None
    assert res1["id"] == 5501
    assert len(updates_made) == 1
    assert updates_made[0][2] is True

    # 2. Second run: identical facts -> MUST skip update! Returns None, no updater call, no IndexNow call
    updates_made.clear()
    indexnow_calls.clear()

    res2 = la.refresh_active_ipo_living_article(
        at(12),
        calendar_data=mock_calendar,
        content_getter=mock_getter,
        post_updater=mock_updater
    )
    assert res2 is None, f"Expected None on unchanged facts, got: {res2}"
    assert len(updates_made) == 0, "Post updater was called despite unchanged facts!"
    assert len(indexnow_calls) == 0, "IndexNow was pinged despite unchanged facts!"


def test_living_article_changed_subscription_replaces_box():
    """Verifies that multiple updates replace the top .ipob-update box in-place (never stacked) and new numbers appear."""
    import re
    from publisher import living_article as la

    initial_html = "<p>Intro paragraph of the canonical article.</p><p>Second paragraph.</p>"

    # Update 1: Day 1 subscription (Retail 1.20x, Total 0.80x)
    facts_day1 = {
        "milestone": "subscription-update",
        "total_sub": "0.80x",
        "retail_sub": "1.20x",
        "unofficial_gmp": "₹35",
    }
    t1 = at(11)
    box1_html = la.build_lifecycle_update_html("Sathya Auto", "subscription-update", facts_day1, t1)
    html_after_u1 = la.build_living_article_update(initial_html, box1_html, update_time=t1, milestone="subscription-update")

    # Update 2: Day 2 subscription changes to (Retail 4.20x, Total 2.40x)
    facts_day2 = {
        "milestone": "subscription-update",
        "total_sub": "2.40x",
        "retail_sub": "4.20x",
        "unofficial_gmp": "₹45",
    }
    t2 = at(15)
    box2_html = la.build_lifecycle_update_html("Sathya Auto", "subscription-update", facts_day2, t2)
    html_after_u2 = la.build_living_article_update(html_after_u1, box2_html, update_time=t2, milestone="subscription-update")

    # Verify: Exactly ONE top box in HTML (replaced, not stacked)
    top_boxes = re.findall(r'<div class="ipob-update ipob-whatchanged"', html_after_u2)
    assert len(top_boxes) == 1, f"Expected exactly 1 top update box, found {len(top_boxes)}"

    # Verify: New numbers are present
    assert "4.20x" in html_after_u2
    assert "2.40x" in html_after_u2
    assert "Unofficial GMP:" in html_after_u2
    assert "₹45" in html_after_u2

    # Verify: Old top box numbers are replaced in the active box
    top_box_range = la._extract_top_box_range(html_after_u2)
    assert top_box_range is not None
    top_box_str = html_after_u2[top_box_range[0]:top_box_range[1]]
    assert "4.20x" in top_box_str
    assert "1.20x" not in top_box_str

    # Verify: CSS classes only, no inline style= attribute anywhere in the update box
    assert 'style="' not in top_box_str
    assert "style='" not in top_box_str
    assert "This canonical coverage updates in-place" not in html_after_u2


def test_living_article_max_one_timeline_line_per_milestone_per_day():
    """Verifies that multiple updates for the same milestone on the same day maintain at most 1 timeline line in history."""
    import re
    from publisher import living_article as la

    article_html = "<p>Opening paragraph.</p><p>Key details.</p>"

    # 3 updates on the SAME DAY (2026-10-02) for milestone "subscription-update"
    day1_times = [at(10, day=2), at(13, day=2), at(16, day=2)]
    subs = ["1.10x", "2.30x", "3.80x"]

    current_html = article_html
    for t, sub in zip(day1_times, subs):
        facts = {"milestone": "subscription-update", "total_sub": sub, "retail_sub": f"{float(sub[:-1])*1.5:.2f}x"}
        u_html = la.build_lifecycle_update_html("Apex Solar", "subscription-update", facts, t)
        current_html = la.build_living_article_update(
            current_html,
            u_html,
            update_time=t,
            milestone="subscription-update",
            milestone_line=f"Subscription updated (Total: {sub})"
        )

    # Verify after 3 same-day updates: exactly 1 top box and at most 1 timeline history line for Day 2
    top_boxes = re.findall(r'<div class="ipob-update ipob-whatchanged"', current_html)
    assert len(top_boxes) == 1, f"Expected 1 top box, got {len(top_boxes)}"

    day1_items = re.findall(r'<li class="ipob-timeline-item"[^>]*data-day="2026-10-02"', current_html)
    assert len(day1_items) == 1, f"Expected exactly 1 timeline line for 2026-10-02, got {len(day1_items)}"
    assert "3.80x" in current_html

    # Now an update on the NEXT DAY (2026-10-03) for milestone "allotment-day"
    t_day2 = at(11, day=3)
    facts_day2 = {"milestone": "allotment-day", "allotment_date": "2026-10-03", "registrar": "Link Intime"}
    u_html2 = la.build_lifecycle_update_html("Apex Solar", "allotment-day", facts_day2, t_day2)
    current_html = la.build_living_article_update(
        current_html,
        u_html2,
        update_time=t_day2,
        milestone="allotment-day",
        milestone_line="Allotment finalized today"
    )

    # Verify: still exactly 1 top box (now allotment)
    top_boxes = re.findall(r'<div class="ipob-update ipob-whatchanged"', current_html)
    assert len(top_boxes) == 1
    top_box_range = la._extract_top_box_range(current_html)
    assert top_box_range is not None
    assert "allotment-day" in current_html[top_box_range[0]:top_box_range[1]]

    # Prior Day 2 subscription is preserved in timeline history (1 item for Day 2)
    day1_hist = re.findall(r'<li class="ipob-timeline-item"[^>]*data-day="2026-10-02"', current_html)
    assert len(day1_hist) == 1

    # Now an update on Day 4 (2026-10-04) for milestone "listing-day"
    t_day3 = at(10, day=4)
    facts_day3 = {"milestone": "listing-day", "listing_price": "₹150", "issue_price": "₹120", "listing_gain_pct": "+25.0%"}
    u_html3 = la.build_lifecycle_update_html("Apex Solar", "listing-day", facts_day3, t_day3)
    current_html = la.build_living_article_update(
        current_html,
        u_html3,
        update_time=t_day3,
        milestone="listing-day",
        milestone_line="Shares listed at ₹150 (+25%)"
    )

    # Verify: exactly 1 top box (now listing)
    top_boxes = re.findall(r'<div class="ipob-update ipob-whatchanged"', current_html)
    assert len(top_boxes) == 1
    top_box_range = la._extract_top_box_range(current_html)
    assert top_box_range is not None
    assert "listing-day" in current_html[top_box_range[0]:top_box_range[1]]

    # Verify: timeline history now has 2 lines: Day 2 subscription and Day 3 allotment
    all_items = re.findall(r'<li class="ipob-timeline-item"', current_html)
    assert len(all_items) == 2, f"Expected 2 timeline items across prior milestones, got {len(all_items)}"


