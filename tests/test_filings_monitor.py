"""Hermetic unit tests for Official Filings Monitor & First-to-Publish SLA."""
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from research import filings_monitor as FM


def test_clean_company_name():
    assert FM.clean_company_name("Acme Solar Holdings Limited IPO DRHP") == "Acme Solar Holdings"
    assert FM.clean_company_name("Paramotor Digital Technology Ltd Files DRHP") == "Paramotor Digital Technology"
    assert FM.clean_company_name("Zomato Limited") == "Zomato"


def test_classify_filing():
    e1, b1 = FM.classify_filing("Acme Solar Holdings Ltd files Draft Red Herring Prospectus (DRHP) with SEBI")
    assert e1 == "drhp_filed"
    assert b1 == "Mainboard"

    e2, b2 = FM.classify_filing("Roongta Entertainment SME IPO: NSE Emerge Issue Price Band Fixed")
    assert e2 == "price_band_announced"
    assert b2 == "SME"

    e3, b3 = FM.classify_filing("SEBI issues observation letter for Avanse Financial Services IPO")
    assert e3 == "sebi_approval"
    assert b3 == "Mainboard"

    e4, b4 = FM.classify_filing("Link Intime finalizes Basis of Allotment for Acme IPO")
    assert e4 == "allotment_out"


def test_parse_sebi_feed():
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <title>SEBI Filings</title>
        <item>
          <title>Draft Offer Document of Hero Fincorp Limited</title>
          <link>https://www.sebi.gov.in/filings/public-issues/hero-fincorp.html</link>
          <pubDate>Sat, 17 Oct 2026 08:00:00 +0530</pubDate>
          <description>Hero Fincorp Limited has filed DRHP for a public issue of ₹4,000 crore.</description>
        </item>
        <item>
          <title>Order in the matter of ABC Trades</title>
          <link>https://www.sebi.gov.in/orders/abc.html</link>
          <pubDate>Sat, 17 Oct 2026 07:30:00 +0530</pubDate>
          <description>Adjudication order</description>
        </item>
      </channel>
    </rss>
    """
    items = FM.parse_sebi_feed(sample_xml)
    assert len(items) == 1
    assert items[0]["company"] == "Hero Fincorp"
    assert items[0]["event_type"] == "drhp_filed"
    assert items[0]["board"] == "Mainboard"
    assert items[0]["source"] == "SEBI"


def test_parse_nse_announcements():
    payload = {
        "data": [
            {
                "companyName": "Apex Solar Energy Limited",
                "symbol": "APEX",
                "series": "SM",
                "issuePrice": "115-122",
                "issueStartDate": "20-Oct-2026",
                "issueEndDate": "22-Oct-2026",
            },
            {
                "companyName": "Bajaj Housing Finance Ltd",
                "symbol": "BAJAJHFL",
                "series": "EQ",
                "issuePrice": "66-70",
                "issueStartDate": "09-Sep-2026",
                "issueEndDate": "11-Sep-2026",
            }
        ]
    }
    items = FM.parse_nse_announcements(payload)
    assert len(items) == 2
    assert items[0]["company"] == "Apex Solar Energy"
    assert items[0]["board"] == "SME"
    assert items[0]["event_type"] == "price_band_announced"

    assert items[1]["company"] == "Bajaj Housing Finance"
    assert items[1]["board"] == "Mainboard"


def test_compute_filing_hash_and_deduplication(tmp_path, monkeypatch):
    test_state_file = tmp_path / "test_filings_state.json"
    monkeypatch.setattr(FM, "STATE_FILE", test_state_file)

    h1 = FM.compute_filing_hash("Hero Fincorp Limited", "drhp_filed", "https://sebi.gov.in/hero.html")
    h2 = FM.compute_filing_hash("hero fincorp", "drhp_filed", "https://sebi.gov.in/hero.html")
    assert h1 == h2  # Case & entity normalization

    # Initial state empty
    state = FM.load_state()
    assert state["processed_filing_hashes"] == []

    # Mock official poll returning 1 item
    mock_item = {
        "company": "Hero Fincorp",
        "event_type": "drhp_filed",
        "board": "Mainboard",
        "title": "Hero Fincorp Files DRHP",
        "url": "https://sebi.gov.in/hero.html",
        "source": "SEBI",
        "source_timestamp": "2026-10-17T08:00:00+05:30",
        "summary": "Hero Fincorp filed DRHP.",
    }
    monkeypatch.setattr(FM, "poll_official_filings", lambda: [mock_item])

    fresh = FM.process_fresh_filings()
    assert len(fresh) == 1
    assert fresh[0]["filing_hash"] == h1

    # Second poll should deduplicate and return 0
    fresh_again = FM.process_fresh_filings()
    assert len(fresh_again) == 0


def test_first_to_publish_metrics(tmp_path, monkeypatch):
    log_file = tmp_path / "test_metrics.jsonl"
    monkeypatch.setattr(FM, "METRICS_LOG_FILE", log_file)

    now = FM._dt.datetime.now(FM.IST)
    # Event 1: Published in 8 minutes (was first)
    FM.log_first_to_publish_event(
        company="Alpha Solar",
        event_type="drhp_filed",
        source="SEBI",
        source_timestamp=(now - FM._dt.timedelta(minutes=8)).isoformat(),
        publish_timestamp=now.isoformat(),
        source_url="https://sebi.gov.in/alpha",
        was_first=True
    )
    # Event 2: Published in 12 minutes (was first)
    FM.log_first_to_publish_event(
        company="Beta Tech",
        event_type="price_band_announced",
        source="NSE",
        source_timestamp=(now - FM._dt.timedelta(minutes=12)).isoformat(),
        publish_timestamp=now.isoformat(),
        source_url="https://nseindia.com/beta",
        was_first=True
    )
    # Event 3: Published in 25 minutes (was second)
    FM.log_first_to_publish_event(
        company="Gamma Infra",
        event_type="sebi_approval",
        source="SEBI",
        source_timestamp=(now - FM._dt.timedelta(minutes=25)).isoformat(),
        publish_timestamp=now.isoformat(),
        source_url="https://sebi.gov.in/gamma",
        was_first=False
    )

    metrics = FM.get_first_to_publish_metrics(days=7)
    assert metrics["total_filings"] == 3
    assert metrics["first_to_publish_count"] == 2
    assert metrics["first_to_publish_pct"] == 66.7
    assert metrics["under_15_min_pct"] == 66.7
    assert metrics["median_latency_min"] == 12.0


def test_route_filing_to_pipeline_living_article(monkeypatch):
    # Mock find_canonical_ipo_post to simulate existing living article
    mock_post = {"id": 5123, "title": "Acme Solar IPO: Details", "url": "https://ipobulletin.com/ipo/acme-solar/"}
    monkeypatch.setattr("publisher.living_article.find_canonical_ipo_post", lambda c: mock_post)
    monkeypatch.setattr("publisher.living_article.update_living_ipo_article", lambda pid, txt: True)

    filing = {
        "company": "Acme Solar",
        "event_type": "price_band_announced",
        "source": "NSE",
        "url": "https://nseindia.com/notice/123",
        "summary": "Price band fixed at ₹275 to ₹289 per share.",
        "source_timestamp": "2026-10-17T08:00:00+05:30",
    }
    res = FM.route_filing_to_pipeline(filing)
    assert res["action"] == "updated_living_article"
    assert res["post_id"] == 5123
    assert res["success"] is True


def test_route_filing_to_pipeline_new_post(monkeypatch):
    # Mock find_canonical_ipo_post returning None (no existing article)
    monkeypatch.setattr("publisher.living_article.find_canonical_ipo_post", lambda c: None)

    filing = {
        "company": "Brand New Enterprise",
        "event_type": "drhp_filed",
        "board": "Mainboard",
        "source": "SEBI",
        "url": "https://sebi.gov.in/brandnew",
        "summary": "Brand New Enterprise filed DRHP for ₹1,200 crore issue.",
        "source_timestamp": "2026-10-17T08:00:00+05:30",
    }
    res = FM.route_filing_to_pipeline(filing)
    assert res["action"] == "candidate_for_publish"
    cand = res["candidate"]
    assert cand["company"] == "Brand New Enterprise"
    assert cand["priority"] == "breaking_filing"
    assert cand["is_breaking"] is True
