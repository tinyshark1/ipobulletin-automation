import datetime as _dt
import sqlite3
import pytest
from pathlib import Path

import quality.publish_rules as PR
import quality.prepublish_gate as QG
import publisher.living_article as LA


def test_has_original_element():
    # 1. Plain commodity article without table, quote, or analysis box
    plain_html = "<p>Company announced its IPO today. The market responded with optimism.</p>"
    ok, types = PR.has_original_element(plain_html)
    assert not ok
    assert len(types) == 0

    # 2. Article with valuation / KPI data table
    table_html = (
        "<p>Overview</p>"
        "<table><tr><th>Metric</th><th>Value</th></tr>"
        "<tr><td>P/E Ratio</td><td>24.5</td></tr>"
        "<tr><td>Lot Size</td><td>100</td></tr></table>"
    )
    ok, types = PR.has_original_element(table_html)
    assert ok
    assert "proprietary/calculated data table" in types

    # 3. Article with regulatory / RHP quote
    quote_html = (
        "<p>As stated in the Draft Red Herring Prospectus (DRHP) filed with SEBI:</p>"
        "<blockquote>Objects of the issue include debt repayment and general corporate purposes.</blockquote>"
    )
    ok, types = PR.has_original_element(quote_html)
    assert ok
    assert "regulatory/RHP filing citation or quote" in types

    # 4. Article with what-changed analysis callout
    box_html = (
        "<p>Market wrap</p>"
        "<div class=\"ipob-what-changed\"><p>What changed: Grey market premium rose 15% following anchor bidding.</p></div>"
    )
    ok, types = PR.has_original_element(box_html)
    assert ok
    assert "analytical delta / what-changed callout" in types


def test_build_living_article_update():
    # 1. Basic placement after intro paragraph
    existing = "<p>Initial coverage of Acme IPO with issue details.</p><p>Second paragraph.</p>"
    now = _dt.datetime(2026, 10, 16, 14, 30, tzinfo=LA.IST)
    updated = LA.build_living_article_update(
        existing,
        "Day 2 subscription reached 12.4x led by non-institutional investors.",
        update_time=now
    )
    assert 'class="ipob-update ipob-whatchanged"' in updated
    assert 'class="ipob-update-badge">Live Update</span>' in updated
    assert '16 Oct 2026, 02:30 PM IST' in updated
    assert "Day 2 subscription reached 12.4x" in updated
    assert "<p>Initial coverage" in updated

    # 2. Key Facts placement: update timeline must be placed BELOW Key Facts box
    html_with_key_facts = (
        '<div class="ipob-key-facts"><p>Price Band: â‚¹200-210</p></div>\n'
        '<p>Overview and details of the offering.</p>'
    )
    updated_kf = LA.build_living_article_update(
        html_with_key_facts,
        "Anchor book raised â‚¹300 crore.",
        update_time=now
    )
    kf_pos = updated_kf.find('<div class="ipob-key-facts">')
    update_pos = updated_kf.find('<div class="ipob-update-timeline"')
    p_pos = updated_kf.find('<p>Overview and details')
    assert kf_pos < update_pos < p_pos

    # 3. Subsequent update added to existing timeline at top (newest first)
    second_update = LA.build_living_article_update(
        updated_kf,
        "Day 1 bidding closed at 2.5x.",
        update_time=now + _dt.timedelta(hours=2)
    )
    first_u_pos = second_update.find("Day 1 bidding closed at 2.5x.")
    prev_u_pos = second_update.find("Anchor book raised â‚¹300 crore.")
    assert first_u_pos < prev_u_pos


def test_find_canonical_ipo_post(tmp_path, monkeypatch):
    db_file = tmp_path / "published.db"
    con = sqlite3.connect(db_file)
    cur = con.cursor()
    cur.execute(
        "CREATE TABLE published_articles (id INTEGER PRIMARY KEY, wp_post_id INT, title TEXT, source_url TEXT, published_at TEXT)"
    )
    now_iso = _dt.datetime.now(LA.IST).isoformat()
    cur.execute(
        "INSERT INTO published_articles (wp_post_id, title, source_url, published_at) VALUES (?, ?, ?, ?)",
        (5100, "Paras Healthcare IPO: Price Band, Dates & Details", "https://ipobulletin.com/paras/", now_iso)
    )
    con.commit()
    con.close()

    monkeypatch.setattr(LA, "DB_FILE", db_file)

    match = LA.find_canonical_ipo_post("Paras Healthcare", max_days=30)
    assert match is not None
    assert match["id"] == 5100
    assert "Paras Healthcare" in match["title"]

    # Unknown company returns None
    assert LA.find_canonical_ipo_post("Unknown Nonexistent Entity", max_days=30) is None


def test_check_same_entity_similarity_90d(tmp_path, monkeypatch):
    db_file = tmp_path / "published.db"
    con = sqlite3.connect(db_file)
    cur = con.cursor()
    cur.execute(
        "CREATE TABLE published_articles (id INTEGER PRIMARY KEY, wp_post_id INT, title TEXT, url TEXT, published_at TEXT)"
    )
    now_iso = _dt.datetime.now(LA.IST).isoformat()
    cur.execute(
        "INSERT INTO published_articles (wp_post_id, title, url, published_at) VALUES (?, ?, ?, ?)",
        (5200, "Tata Capital IPO: Price Band, Valuation & Peer Multiples", "https://ipobulletin.com/tata/", now_iso)
    )
    con.commit()
    con.close()

    monkeypatch.setattr(QG, "DATA_DIR", tmp_path)

    # Near duplicate title on same entity: blocks and reports matched post ID
    dup = QG.check_same_entity_similarity_90d(
        "Tata Capital IPO: Price Band, Valuation and Peer Multiples",
        entity="Tata Capital"
    )
    assert dup is not None
    assert "post #5200" in dup
    assert "Tata Capital" in dup

    # When checking against its own exact title with exclude_title, it does not self-block
    self_check = QG.check_same_entity_similarity_90d(
        "Tata Capital IPO: Price Band, Valuation & Peer Multiples",
        entity="Tata Capital",
        exclude_title="Tata Capital IPO: Price Band, Valuation & Peer Multiples"
    )
    assert self_check is None

    # Distinct story on same entity has lower similarity (< 0.65)
    distinct = QG.check_same_entity_similarity_90d(
        "Tata Capital Reports â‚¹1,200 Cr Annual Profit Ahead of Listing",
        entity="Tata Capital"
    )
    assert distinct is None


def test_get_post_content(monkeypatch):
    import urllib.request
    from io import BytesIO

    class MockResp:
        def __init__(self, data):
            self.data = data
        def read(self):
            return self.data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    def mock_urlopen(req, timeout=12):
        assert "posts/5200" in req.full_url
        payload = b'{"id": 5200, "content": {"raw": "<p>Existing body text.</p>"}}'
        return MockResp(payload)

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)
    content = LA.get_post_content(5200)
    assert content == "<p>Existing body text.</p>"


def test_substantive_word_count():
    html_sample = "<p>Hexaware Technologies filed its updated DRHP with SEBI for a â‚¹9,950 crore issue.</p>"
    count = LA.substantive_word_count(html_sample)
    assert count >= 10


def test_living_article_safety_guard_blocks_excessive_text_reduction(tmp_path, monkeypatch):
    monkeypatch.setattr(LA, "DATA_DIR", tmp_path)
    monkeypatch.setattr(LA, "_BLOCKED_LOG", tmp_path / "LIVING_BLOCKED.md")  # never write test entries into the real n18 log
    
    # 1. Existing post with 100 substantive words
    existing_text = "<p>" + " ".join([f"word{i}" for i in range(100)]) + "</p>"
    
    # 2. Updated content with only 50 substantive words (50% drop, > 20% threshold)
    shortened_update = "<p>" + " ".join([f"short{i}" for i in range(50)]) + "</p>"
    
    # Must be blocked by safety guard
    success = LA.update_living_post(
        post_id=999,
        updated_content=shortened_update,
        existing_content=existing_text,
        what_changed="Truncated test update"
    )
    assert success is False

    # Check jsonl log records the safety block
    log_file = tmp_path / "living_update_log.jsonl"
    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    import json
    entry = json.loads(lines[0])
    assert entry["skipped"] is True
    assert entry["post_id"] == 999
    assert "Safety block" in entry["reason"]


def test_living_article_safety_guard_allows_update_and_logs(tmp_path, monkeypatch):
    import urllib.request
    from io import BytesIO

    class MockResp:
        def __init__(self, data):
            self.data = data
            self.status = 200
        def read(self):
            return self.data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    def mock_urlopen(req, timeout=15):
        payload = b'{"id": 999, "link": "https://ipobulletin.com/hexaware-ipo/"}'
        return MockResp(payload)

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)
    monkeypatch.setattr(LA, "DATA_DIR", tmp_path)

    existing_text = "<p>" + " ".join([f"word{i}" for i in range(100)]) + "</p>"
    growing_update = "<p>" + " ".join([f"word{i}" for i in range(120)]) + "</p>"

    success = LA.update_living_post(
        post_id=999,
        updated_content=growing_update,
        existing_content=existing_text,
        what_changed="Subscription added",
        old_facts="Bidding opens",
        new_facts="Day 1 subscribed 2.5x"
    )
    assert success is True

    log_file = tmp_path / "living_update_log.jsonl"
    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    import json
    entry = json.loads(lines[0])
    assert entry["skipped"] is False
    assert entry["post_id"] == 999
    assert entry["what_changed"] == "Subscription added"
    assert entry["new_facts"] == "Day 1 subscribed 2.5x"


def test_living_article_update_never_overwrites_publish_date(tmp_path, monkeypatch):
    """Verifies living article updates never send date or date_gmt, preserving original publish date."""
    import urllib.request
    import json

    captured_payloads = []

    class MockResp:
        def __init__(self, data):
            self.data = data
            self.status = 200
        def read(self):
            return self.data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    def mock_urlopen(req, timeout=15):
        if req.data:
            captured_payloads.append(json.loads(req.data.decode("utf-8")))
        payload = b'{"id": 5702, "link": "https://ipobulletin.com/zetwerk-ipo/"}'
        return MockResp(payload)

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)
    monkeypatch.setattr(LA, "DATA_DIR", tmp_path)

    existing_text = "<p>" + " ".join([f"word{i}" for i in range(100)]) + "</p>"
    growing_update = "<p>" + " ".join([f"word{i}" for i in range(110)]) + "</p>"

    # Update with facts_changed=True
    success = LA.update_living_post(
        post_id=5702,
        updated_content=growing_update,
        existing_content=existing_text,
        facts_changed=True,
        what_changed="Day 2 subscription updated"
    )
    assert success is True
    assert len(captured_payloads) >= 1
    wp_payload = captured_payloads[0]

    # Crucial assertion: original publish date must NEVER be overwritten
    assert "date" not in wp_payload, "Living update must never overwrite publish date"
    assert "date_gmt" not in wp_payload, "Living update must never overwrite date_gmt"
    assert "content" in wp_payload

