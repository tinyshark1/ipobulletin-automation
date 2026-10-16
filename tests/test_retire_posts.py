"""Unit tests for tools/retire_posts.py target resolution."""

import pytest
from tools.retire_posts import resolve_specific_target


def test_resolve_specific_target_with_stock():
    d = {"symbol": "BAJAJHFL", "entity": "Bajaj Housing Finance Limited"}
    stock_slugs = {"bajajhfl": 5}
    ipo_slugs = {}
    target = resolve_specific_target(d, stock_slugs, ipo_slugs)
    assert target == "/stock/bajajhfl/"


def test_resolve_specific_target_with_normalized_ipo_hub():
    # Tests entity with "Limited" cleanly maps to existing "-ipo" hub slug
    d = {"symbol": "", "entity": "Swiggy Limited"}
    stock_slugs = {}
    ipo_slugs = {"swiggy-ipo": 3}
    target = resolve_specific_target(d, stock_slugs, ipo_slugs)
    assert target == "/ipo/swiggy-ipo/"


def test_resolve_specific_target_with_corporate_suffixes():
    # Tests Ather Energy, Afcons, NTPC Green, Hyundai Motor
    cases = [
        ("Ather Energy Limited", {"ather-energy-ipo": 2}, "/ipo/ather-energy-ipo/"),
        ("Afcons Infrastructure Limited", {"afcons-infrastructure-ipo": 4}, "/ipo/afcons-infrastructure-ipo/"),
        ("NTPC Green Energy Limited", {"ntpc-green-energy-ipo": 1}, "/ipo/ntpc-green-energy-ipo/"),
        ("Hyundai Motor India Limited", {"hyundai-motor-ipo": 5}, "/ipo/hyundai-motor-ipo/"),
    ]
    for entity, hubs, expected in cases:
        d = {"symbol": "", "entity": entity}
        assert resolve_specific_target(d, {}, hubs) == expected


def test_resolve_specific_target_fallback_to_listed_or_ipo():
    # If symbol exists but no stock/ipo hub, fallback to /listed-ipos/
    d_sym = {"symbol": "XYZ", "entity": "XYZ Ltd"}
    assert resolve_specific_target(d_sym, {}, {}) == "/listed-ipos/"

    # If neither symbol nor hub exists, fallback to /ipo/
    d_none = {"symbol": "", "entity": "Unknown Startup"}
    assert resolve_specific_target(d_none, {}, {}) == "/ipo/"


def test_resolve_specific_target_india_shelter_finance_raw_slug_priority():
    # Demonstrates that raw/semi-cleaned slug ("india-shelter-finance") takes precedence
    # over aggressively stripped slug ("shelter-finance")
    d = {"symbol": "", "entity": "India Shelter Finance Corporation Limited"}
    hubs = {
        "india-shelter-finance-ipo": 5,
        "shelter-finance-ipo": 2,
    }
    target = resolve_specific_target(d, {}, hubs)
    assert target == "/ipo/india-shelter-finance-ipo/", "Must prioritize raw entity slug over stripped token"


def test_retire_posts_pagination_cap_and_warning(capsys):
    from tools.retire_posts import main
    # Mock wp function that yields pages indefinitely
    calls = []
    def mock_wp(endpoint):
        calls.append(endpoint)
        if "wp/v2/stocks" in endpoint:
            return [{"slug": f"stock-{len(calls)}", "count": 1}] * 100
        if "wp/v2/ipos" in endpoint:
            return []
        if "wp/v2/posts/" in endpoint:
            return {"id": 1234, "status": "draft", "date": "2026-10-01", "title": {"rendered": "Test"}, "categories": [], "link": "https://ipobulletin.com/test/"}
        return []

    # Run with --ids 1234 --fix-retired-targets
    res = main(["--ids", "1234", "--fix-retired-targets"], wp=mock_wp)
    out, err = capsys.readouterr()
    assert "[WARN] Taxonomy pagination reached maximum page cap (50) for stocks" in out
    stock_page_calls = [c for c in calls if "wp/v2/stocks" in c]
    assert len(stock_page_calls) == 50  # exactly 50 pages requested

