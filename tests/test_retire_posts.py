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
