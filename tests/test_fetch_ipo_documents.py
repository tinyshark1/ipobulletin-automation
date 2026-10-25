"""
Test official IPO document fetcher and verifier (N28 §11).
"""
import pytest
from tools.fetch_ipo_documents import (
    USER_AGENT,
    TIMEOUT,
    verify_document_url,
    fetch_documents_for_company,
    OFFICIAL_CANDIDATES,
)

def test_user_agent_and_timeout():
    assert USER_AGENT == "ipobulletin-docs/1"
    assert TIMEOUT == 10

def test_dead_link_dropped():
    # Simulated 404 dead link
    res = verify_document_url(
        "https://nsearchives.nseindia.com/content/ipo/dead_file.pdf",
        mock_mode=True,
        mock_status=404,
    )
    assert res is None, "Dead link (HTTP 404) must be dropped (return None)"

def test_valid_link_accepted():
    res = verify_document_url(
        "https://nsearchives.nseindia.com/content/ipo/valid_file.pdf",
        mock_mode=True,
        mock_status=200,
    )
    assert res is not None
    assert res["status"] == 200
    assert "pdf" in res["content_type"]

def test_fetch_documents_drops_dead_urls():
    mock_responses = {
        "https://nsearchives.nseindia.com/content/ipo/core4_rhp.pdf": 200,
        "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/core4_drhp.pdf": 404,  # Dead
    }
    docs = fetch_documents_for_company("core4", mock_mode=True, mock_responses=mock_responses)
    assert len(docs) == 1
    assert docs[0]["url"] == "https://nsearchives.nseindia.com/content/ipo/core4_rhp.pdf"
    assert "checked_on" in docs[0]
    assert docs[0]["verified"] is True

def test_all_six_companies_have_candidates():
    targets = ["core4", "eaaa", "bls polymers", "sfc environmental", "tonbo", "zetwerk"]
    for t in targets:
        assert t in OFFICIAL_CANDIDATES
        assert len(OFFICIAL_CANDIDATES[t]) >= 1
        for doc in OFFICIAL_CANDIDATES[t]:
            assert "name" in doc
            assert doc["url"].startswith("https://")
            assert doc["url"].endswith(".pdf")
            assert doc["source"] in ("SEBI", "NSE", "BSE", "Lead manager", "Registrar")
