"""quality/publish_rules.py: 48-hour same-company rule, primary-source rule, skip log (owner-approved gate)."""
import json

import pytest

from quality import publish_rules as R

EARLIER = [{"id": 4561, "title": "Shah Investor's Home IPO: Price Band ₹210-222, Opens 3 October",
            "content": "<p>Price band ₹210 to ₹222. The issue opens on 3 October.</p>"},
           {"id": 4400, "title": "Nifty ends higher", "content": "<p>Markets rose.</p>"}]


@pytest.fixture(autouse=True)
def tmp_log(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "SKIP_LOG", tmp_path / "skipped_posts.jsonl")
    monkeypatch.setattr(R, "EXCHANGE_LINKS_FILE", tmp_path / "exchange_links.json")
    R._RECENT.clear()
    R._EXCHANGE.clear()
    return tmp_path


def test_same_company_without_new_fact_is_skipped():
    ok, why, d = R.check_same_company("Shah Investor's Home IPO: Key Dates and Price Band Explained",
                                      "<p>The price band is ₹210 to ₹222 and it opens on 3 October.</p>",
                                      "Shah Investor's Home", EARLIER)
    assert not ok and "4561" in why and "no new" in why and d["earlier_posts"] == [4561]


@pytest.mark.parametrize("body,fact", [
    ("<p>The GMP is ₹35 today.</p>", "gmp"),
    ("<p>The issue was subscribed 4.2 times on day 2.</p>", "subscription"),
    ("<p>Allotment status is out.</p>", "allotment"),
    ("<p>Shares listed at a premium of 12% on NSE.</p>", "listing"),
])
def test_same_company_with_new_fact_is_allowed(body, fact):
    ok, why, d = R.check_same_company("Shah Investor's Home IPO update", body, "Shah Investor's Home", EARLIER)
    assert ok and fact in d["new_facts"]


def test_other_company_is_not_affected():
    assert R.check_same_company("Acme Steel IPO opens", "<p>Price band ₹210 to ₹222.</p>", "Acme Steel", EARLIER)[0]


def test_primary_source_kept_added_or_missing():
    html = '<p>See the <a href="https://www.bseindia.com/markets/publicIssues/x.aspx">BSE issue page</a>.</p>'
    assert R.ensure_primary_source("Acme IPO opens", html)[1:] == (True, "has primary-source link")
    out, ok, note = R.ensure_primary_source("Acme IPO opens", "<p>Text.</p>",
                                            item={"url": "https://www.moneycontrol.com/news/acme"},
                                            dossier={"source_urls": ["https://www.sebi.gov.in/filings/acme-drhp.html"]})
    assert ok and "SEBI" in note and 'href="https://www.sebi.gov.in/filings/acme-drhp.html"' in out
    out, ok, note = R.ensure_primary_source("Acme IPO opens", "<p>Text.</p>",
                                            item={"url": "https://cdn.example.com/docs/ACME_RHP.pdf"})
    assert ok and "Offer document" in out
    out, ok, note = R.ensure_primary_source("Acme IPO opens", '<p><a href="https://www.livemint.com/x">Mint</a></p>',
                                            item={"url": "https://www.livemint.com/x"}, links={})
    assert not ok and "no primary-source link" in note and out.endswith("</p>")
    assert R.ensure_primary_source("Nifty ends higher", "<p>Text.</p>")[1:] == (True, "not an IPO article")


def test_skip_log_has_reason(tmp_path):
    R.log_skip("Acme IPO opens", "no primary-source link", "Acme", {"earlier_posts": [1]}, "https://x/y")
    row = json.loads((tmp_path / "skipped_posts.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["reason"] == "no primary-source link" and row["entity"] == "Acme" and row["details"] == {"earlier_posts": [1]}


def test_recent_posts_read_once_per_run():
    calls = []

    def get(url):
        calls.append(url)
        return [{"id": 1, "title": {"rendered": "A &amp; B IPO"}, "content": {"rendered": "<p>x</p>"}, "link": "l"}]
    assert R.recent_site_posts(48, get)[0]["title"] == "A & B IPO"
    R.recent_site_posts(48, get)
    assert len(calls) == 1 and "after=" in calls[0]


def test_rule_switch(monkeypatch):
    monkeypatch.setenv("PRIMARY_SOURCE_RULE", "draft")
    assert R.primary_source_rule() == "draft"
    monkeypatch.setenv("PRIMARY_SOURCE_RULE", "nonsense")
    assert R.primary_source_rule() == "skip"


def test_publish_workflow_wires_the_gate():
    from pathlib import Path
    pub = (Path(__file__).resolve().parents[1] / ".github/workflows/publish.yml").read_text(encoding="utf-8")
    assert "DAILY_POST_CAP: ${{ vars.DAILY_POST_CAP || '14' }}" in pub and 'if [ "$MAX_POSTS_PER_RUN" = "0" ]' in pub
    assert "id: pace" in pub and pub.count("if: steps.pace.outputs.n != '0'") == 5     # no installs without a slot
    src = (Path(__file__).resolve().parents[1] / "run_pipeline.py").read_text(encoding="utf-8")
    assert "rules.check_same_company(" in src and "rules.ensure_primary_source(" in src and src.count("rules.log_skip(") >= 5


def test_cap_exempt_needs_a_new_hard_ipo_fact():
    assert R.looks_like_hard_news({"title": "Acme IPO allotment status out"})
    assert not R.looks_like_hard_news({"title": "Acme IPO: valuation and peer analysis"})
    assert not R.looks_like_hard_news({"title": "Nifty ends higher", "summary": "listed stocks rose"})
    assert R.hard_new_facts("Acme IPO lists", "<p>Shares listed at a premium of 12%.</p>", "Acme", []) == ["listing"]
    assert R.hard_new_facts("Acme IPO GMP rises", "<p>The GMP is ₹40.</p>", "Acme", []) == []      # GMP is not hard
    earlier = [{"id": 9, "title": "Acme IPO allotment status out", "content": "<p>Allotment status is out.</p>"}]
    assert R.hard_new_facts("Acme IPO allotment out", "<p>Allotment status is out.</p>", "Acme", earlier) == []


FEED = [
    {"companyName": "Eventions Limited", "urls": {"nse": "https://www.nseindia.com/market-data/issue-information?symbol=EVENTIONS&series=SME&type=Active", "bse": None}},
    {"companyName": "Nityas Gems and Jewellery Limited", "urls": {"nse": "https://www.nseindia.com/market-data/issue-information?symbol=NITYAS&series=EQ&type=Active"}},
    {"companyName": "Bad Link Ltd", "urls": {"nse": "https://example.com/fake"}},
]


def test_exchange_issue_page_is_added_from_the_feed(tmp_path):
    links = R.exchange_links(fetch=lambda: FEED)
    assert "badlink" not in links                                     # only real nseindia / bseindia URLs
    out, ok, note = R.ensure_primary_source("Eventions SME IPO: ₹112-₹118 Price Band, ₹38.12 Cr Issue",
                                            "<p>Text.</p>", entity="Eventions")
    assert ok and note == "added primary-source link (NSE issue page)"
    assert 'href="https://www.nseindia.com/market-data/issue-information?symbol=EVENTIONS&amp;series=SME&amp;type=Active"' in out
    assert R.exchange_link_for("", "Nityas Gems IPO GMP today")[1] == "NSE"           # name from the headline
    assert R.exchange_link_for("Sarva Foam Industries", "Sarva Foam Industries IPO") is None
    assert json.loads((tmp_path / "exchange_links.json").read_text(encoding="utf-8"))                # last good copy saved


def test_exchange_feed_down_uses_last_good_copy(tmp_path):
    (tmp_path / "exchange_links.json").write_text(json.dumps(
        {"eventions": {"name": "Eventions Limited", "nse": "https://www.nseindia.com/x?symbol=EVENTIONS"}}), encoding="utf-8")
    def boom():
        raise OSError("down")
    assert R.exchange_links(fetch=boom)["eventions"]["nse"].startswith("https://www.nseindia.com/")


def test_pipeline_always_tries_to_add_a_link_and_off_still_publishes():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "run_pipeline.py").read_text(encoding="utf-8")
    i = src.index("rules.ensure_primary_source(")
    assert 'if rule != "off"' not in src[i - 300:i] and "published anyway (PRIMARY_SOURCE_RULE=off)" in src


def test_already_listed_companies_are_blocked_from_upcoming_ipo_articles():
    # Listed companies must be blocked if claiming upcoming IPO / DRHP
    ok, why = R.check_not_already_listed("Ather Energy IPO: Decoding Valuation", "", "Ather Energy", "IPO News & Analysis", reg={"companies": []})
    assert not ok and "already listed" in why

    ok, why = R.check_not_already_listed("NTPC Green Energy files DRHP with SEBI", "", "NTPC Green Energy", "Market Analysis", reg={"companies": []})
    assert not ok and "already listed" in why

    # Listed companies ARE allowed for listing day reviews or general market performance
    ok, why = R.check_not_already_listed("Ather Energy Post-Listing Audit: EV Market Share", "", "Ather Energy", "Listing Day Reviews", reg={"companies": []})
    assert ok and why == ""

    # HDB Financial listed on 2 Jul 2025 (the old hand list wrongly treated it as unlisted)
    ok, why = R.check_not_already_listed("HDB Financial Services IPO: ₹12,500 Cr Issue", "", "HDB Financial Services",
                                         "IPO News & Analysis", reg={"companies": []})
    assert not ok and "already listed" in why

    # Genuine unlisted pipeline companies are allowed
    ok, why = R.check_not_already_listed("Sarva Foam Industries IPO: Price Band", "", "Sarva Foam Industries",
                                         "IPO News & Analysis", reg={"companies": []})
    assert ok and why == ""


def test_tightened_allotment_fact_signal_rejects_pending_placeholders():
    from content import fact_signals as fs
    # Placeholder table row must NOT trigger allotment fact
    placeholder_text = "Basis of Allotment: Pending official announcement"
    assert "allotment" not in fs.facts(placeholder_text)

    # Actual declaration MUST trigger allotment fact
    actual_text = "Basis of Allotment is finalized by Link Intime"
    assert "allotment" in fs.facts(actual_text)


def test_manual_runs_follow_the_same_company_rule(monkeypatch):
    monkeypatch.setenv("FORCE_PUBLISH", "1")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.delenv("SAME_COMPANY_HOURS", raising=False)
    ok, why, _ = R.check_same_company("Shah Investor's Home IPO: Key Dates and Price Band Explained",
                                      "<p>The price band is ₹210 to ₹222 and it opens on 3 October.</p>",
                                      "Shah Investor's Home", EARLIER)
    assert not ok and "no new" in why


def test_publish_workflow_safe_defaults():
    from pathlib import Path
    pub = (Path(__file__).resolve().parents[1] / ".github/workflows/publish.yml").read_text(encoding="utf-8")
    assert "SAME_COMPANY_HOURS: ${{ vars.SAME_COMPANY_HOURS || '48' }}" in pub and "&& '0' ||" not in pub
    assert "CATCHUP_POSTS: ${{ vars.CATCHUP_POSTS || 'on' }}" not in pub and pub.count("|| 'off' }}") >= 2


def test_macro_cluster_and_48h_dedup(tmp_path, monkeypatch):
    from content import dedup
    monkeypatch.setattr(dedup, "DB_PATH", tmp_path / "pub.db")
    monkeypatch.setattr(dedup, "_WP_RECENT_TITLES_CACHE", [])
    monkeypatch.setattr(dedup, "_WP_CACHE_TIMESTAMP", 9999999999.0)

    assert dedup.extract_macro_cluster("Brent Crude Surges Above $82 Amid Middle East Tensions") == "crude_oil"
    assert dedup.extract_macro_cluster("US Fed Rate Cut Odds Shift After CPI Print") == "us_fed_cpi"
    assert dedup.extract_macro_cluster("Sarva Foam Industries IPO Opens Tomorrow") is None

    dedup.record_published(
        "https://example.com/oil-1",
        "Brent Crude Surges Above $82: What Oil Spike Means for Indian Equities",
        5001,
        "Market Analysis",
        entity="",
    )
    # A second crude oil story within 48h is caught by macro cluster dedup
    assert dedup.is_duplicate(
        "https://example.com/oil-2",
        "WTI Crude Prices Jump 3% as OPEC Tightens Supply",
        entity="",
    )
    # Unrelated IPO story is allowed
    assert not dedup.is_duplicate(
        "https://example.com/ipo-1",
        "Sarva Foam Industries IPO: Price Band ₹110-₹118",
        entity="Sarva Foam Industries",
    )


def test_contextual_internal_links_injection():
    from content import article_generator as ag
    cands = ag.get_internal_link_candidates(entity="Sarva Foam", category="IPO News & Analysis", title="Sarva Foam IPO")
    assert len(cands) >= 2
    assert all(c["url"].startswith("https://ipobulletin.com/") for c in cands)

    sample_html = (
        '<p style="text-align: left;"><strong>MUMBAI / NEW DELHI, OCTOBER 10, 2026</strong> — Lead paragraph.</p>'
        '<h2 style="text-align: left;">Frequently Asked Questions</h2>'
        '<p>Answer.</p>'
    )
    enriched = ag.inject_contextual_internal_links(sample_html, title="Sarva Foam IPO", entity="Sarva Foam", category="IPO News & Analysis")
    assert "https://ipobulletin.com/gmp-updates/" in enriched
    assert "https://ipobulletin.com/open-ipos/" in enriched
    # Idempotent when 2+ internal links already exist
    assert ag.inject_contextual_internal_links(enriched, title="Sarva Foam IPO") == enriched


def test_recent_site_posts_falls_back_to_local_db(tmp_path, monkeypatch):
    import sqlite3
    db_file = tmp_path / "published.db"
    con = sqlite3.connect(str(db_file))
    con.execute("CREATE TABLE published_articles (id INTEGER PRIMARY KEY, title TEXT, published_at TIMESTAMP)")
    con.execute("INSERT INTO published_articles (id, title, published_at) VALUES (5049, 'Fusion CX IPO: Price Band ₹275–₹289', datetime('now'))")
    con.commit()
    con.close()

    from content import publish_pace
    monkeypatch.setattr(publish_pace, "DB", db_file)

    def failing_get(url):
        raise OSError("WP REST down")

    posts = R.recent_site_posts(48, get=failing_get)
    assert len(posts) == 1
    assert posts[0]["id"] == 5049
    assert "Fusion CX" in posts[0]["title"]


def test_evergreen_repeats_blocked_by_topic_similarity_within_14_days():
    """Confirms that evergreen deduplication catches semantic topic repeats (not just exact titles)
    specifically covering #5578 (GMP/Kostak repeating #5377) and #5569 (anchor lock-in repeating #5388)."""
    from quality.prepublish_gate import near_duplicate
    from research import fallback_topics as fb

    # Post #5377 published 12 Oct: Grey Market Premium: Unofficial Mechanics, Kostak & Sauda Risks Explained
    t_5377 = "Grey Market Premium: Unofficial Mechanics, Kostak & Sauda Risks Explained"
    # Post #5578 published 15 Oct: Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics
    t_5578 = "Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics"

    # Post #5388 published 12 Oct: Anchor Investor Norms Impact: What Volatility Means for IPO Market
    t_5388 = "Anchor Investor Norms Impact: What Volatility Means for IPO Market"
    # Post #5569 published 15 Oct: Anchor Investor Lock-In: SEBI's 30/90-Day Rule & Post-Listing Volatility Impact
    t_5569 = "Anchor Investor Lock-In: SEBI's 30/90-Day Rule & Post-Listing Volatility Impact"

    # 1. Quality gate near_duplicate catches both semantic topic repeats
    dup_gmp = near_duplicate(t_5578, [t_5377])
    assert dup_gmp == t_5377, f"Expected {t_5578} to be blocked as near-duplicate of {t_5377}"

    dup_anchor = near_duplicate(t_5569, [t_5388])
    assert dup_anchor == t_5388, f"Expected {t_5569} to be blocked as near-duplicate of {t_5388}"

    # 2. Fallback topic covered_recently catches both under 14-day window
    def mock_recent_posts(hours, get=None):
        return [
            {"id": 5377, "title": t_5377},
            {"id": 5388, "title": t_5388},
        ]

    from quality import publish_rules as rules
    rules._RECENT.clear()
    rules._RECENT[str(14 * 24)] = [
        {"id": 5377, "title": t_5377},
        {"id": 5388, "title": t_5388},
    ]

    assert fb.covered_recently("Grey Market Premium Mechanics", t_5578)
    assert fb.covered_recently("Anchor Investor Lock-In", t_5569)

