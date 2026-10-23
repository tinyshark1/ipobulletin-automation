"""
Unit tests for title length (~60 chars with brand suffix) and meta description (150-160 chars) (ORDERS H3).
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quality.seo_element_gate import (
    validate_title_seo,
    repair_title_seo,
    validate_meta_description,
    repair_meta_description
)


def test_title_validation_and_repair_with_suffix():
    # Long title: 78 chars + suffix -> truncated around ~60-65 chars total
    long_title = "Tata Capital Financial Services IPO: Valuation Benchmark, NBFC Peer Comparison & Comprehensive Long Term Outlook"
    repaired = repair_title_seo(long_title, max_total_chars=65, site_suffix=" - IPO Bulletin")
    total_len = len(repaired) + len(" - IPO Bulletin")
    assert total_len <= 68, f"Repaired title too long with suffix: {total_len} chars ('{repaired}')"

    ok, issues = validate_title_seo(repaired, site_suffix=" - IPO Bulletin")
    assert ok or not any("too long" in i for i in issues), f"Validation failed for repaired title: {issues}"


def test_meta_description_validation_and_repair():
    # Overly long description (220 chars)
    long_meta = "Tata Capital IPO opens for subscription with strong institutional backing from parent Tata Sons. Investors should carefully evaluate NBFC asset quality, net interest margins, and peer valuations before committing capital."
    repaired = repair_meta_description(long_meta)
    assert 145 <= len(repaired) <= 160, f"Expected 145-160 chars, got {len(repaired)}: '{repaired}'"
    ok, issues = validate_meta_description(repaired)
    assert ok, f"Validation failed on repaired meta: {issues}"


def test_meta_description_short_never_padded():
    short_meta = "Brief overview of Tata Capital public offering."
    repaired = repair_meta_description(short_meta)
    # Editorial rule: never pad boilerplate
    assert repaired == short_meta or repaired == short_meta + "."
