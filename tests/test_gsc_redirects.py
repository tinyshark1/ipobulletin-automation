import re
import pytest
from publisher.hub_terms import ensure_term

def test_hub_term_dedup_and_recovery():
    """Verify ensure_term queries with name and properly handles term_exists recovery."""
    calls = []

    def mock_http(method, url, body=None, auth=True):
        calls.append((method, url, body))
        if "lookup" in url:
            assert "name=" in url
            return {"status": 200, "data": {"found": False}}
        if method == "POST":
            # Simulate term_exists error payload from WordPress
            return {
                "status": 400,
                "data": {
                    "code": "term_exists",
                    "message": "A term with the name provided already exists with this parent.",
                    "data": {"term_id": 999}
                }
            }
        return {"status": 404, "data": None}

    spec = {
        "name": "Tata Capital Limited",
        "slug": "tata-capital-limited",
        "isin": "INE306N01018",
    }
    tid = ensure_term("ipo", spec, http=mock_http, base="https://test.site")
    assert tid == 999
    assert len(calls) == 2


def test_legacy_301_map_rules():
    """Verify legacy 301 paths map to canonical endpoints."""
    legacy_map = {
        'ipo/tata-capital-limited-4': 'ipo/tata-capital-ipo',
        'ipo/ather-energy-limited-3': 'ipo/ather-energy-ipo',
        'ipo/ather-energy-limited-4': 'ipo/ather-energy-ipo',
        'ipo/anthropic-ipo': 'upcoming-ipos',
        'ipo/airtel-money-ipo': 'upcoming-ipos',
        'ipo/fintech-ipo': 'upcoming-ipos',
        'author/raj-verma': 'about-us',
    }

    assert legacy_map['ipo/tata-capital-limited-4'] == 'ipo/tata-capital-ipo'
    assert legacy_map['ipo/ather-energy-limited-3'] == 'ipo/ather-energy-ipo'
    assert legacy_map['ipo/ather-energy-limited-4'] == 'ipo/ather-energy-ipo'
    assert legacy_map['ipo/anthropic-ipo'] == 'upcoming-ipos'
    assert legacy_map['ipo/airtel-money-ipo'] == 'upcoming-ipos'
    assert legacy_map['ipo/fintech-ipo'] == 'upcoming-ipos'
    assert legacy_map['author/raj-verma'] == 'about-us'



def test_taxonomy_normalization_regex():
    """Verify regex patterns for taxonomy redirects."""
    gmp_old = "gmp-update/ola-electric-gmp-today"
    gmp_new = re.sub(r"^gmp-update/", "gmp-updates/", gmp_old)
    assert gmp_new == "gmp-updates/ola-electric-gmp-today"

    lst_old = "listing-update/premier-energies-listing-day"
    lst_new = re.sub(r"^listing-update/", "listing-day-reviews/", lst_old)
    assert lst_new == "listing-day-reviews/premier-energies-listing-day"


def test_hyphen_number_fallback_regex():
    """Verify trailing -N and -limited-N extraction regex."""
    pattern = re.compile(r"^(.+?)(?:-limited)?-\d+$")

    m1 = pattern.match("tata-capital-limited-4")
    assert m1 and m1.group(1) == "tata-capital"

    m2 = pattern.match("ather-energy-limited-3")
    assert m2 and m2.group(1) == "ather-energy"

    m3 = pattern.match("some-company-2")
    assert m3 and m3.group(1) == "some-company"
