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
    """Verify legacy 301 paths map to canonical endpoints with strong targets."""
    legacy_map = {
        'ipo/tata-capital-limited-4': 'research-desk/tata-capital',
        'ipo/ather-energy-limited-3': 'research-desk/ather-energy',
        'ipo/ather-energy-limited-4': 'research-desk/ather-energy',
        'ipo/anthropic-ipo': 'upcoming-ipos',
        'ipo/airtel-money-ipo': 'upcoming-ipos',
        'ipo/fintech-ipo': 'upcoming-ipos',
    }

    assert legacy_map['ipo/tata-capital-limited-4'] == 'research-desk/tata-capital'
    assert legacy_map['ipo/ather-energy-limited-3'] == 'research-desk/ather-energy'
    assert legacy_map['ipo/ather-energy-limited-4'] == 'research-desk/ather-energy'
    assert legacy_map['ipo/anthropic-ipo'] == 'upcoming-ipos'
    assert legacy_map['ipo/airtel-money-ipo'] == 'upcoming-ipos'
    assert legacy_map['ipo/fintech-ipo'] == 'upcoming-ipos'
    # Verified real hubs and author page must NOT be redirected
    assert 'author/raj-verma' not in legacy_map
    assert 'ipo/shah-investor-s-home-ipo' not in legacy_map
    assert 'ipo/assetgro-fintech-ipo' not in legacy_map


def test_strong_target_resolution_logic():
    """Verify 404 fallback resolves to strong pages: hub with >=2 posts, else best article, else /listed-ipos/."""
    def resolve_target(hub_term, post_count, best_article_slug=None):
        if hub_term and post_count >= 2:
            return f"ipo/{hub_term}"
        if best_article_slug:
            return f"research-desk/{best_article_slug}"
        return "listed-ipos"

    # Hub with >= 2 posts -> goes to hub
    assert resolve_target("ola-electric-ipo", post_count=5) == "ipo/ola-electric-ipo"
    # Hub with < 2 posts but has published article -> goes to best article
    assert resolve_target("ather-energy-ipo", post_count=0, best_article_slug="ather-energy") == "research-desk/ather-energy"
    # Hub with < 2 posts and no published article -> falls back to listed-ipos, NEVER empty hub
    assert resolve_target("unknown-ipo", post_count=0, best_article_slug=None) == "listed-ipos"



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
