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


def _assert_no_split_words(original: str, repaired: str):
    """Every word in the repaired title must be a complete word of the original."""
    orig_words = set(original.replace(":", " ").replace("—", " ").replace("–", " ").split())
    for word in repaired.replace(":", " ").replace("—", " ").replace("–", " ").split():
        assert word in orig_words, f"word '{word}' was cut or invented (repaired: '{repaired}')"


def test_long_entity_before_separator_is_not_cut_mid_word():
    # 52-char entity + separator: the old code did entity_part[:max_title_len],
    # which sliced "Financial Servi" mid-word.
    title = "Tata Capital Financial Services NBFC Lending Arm IPO: Valuation Benchmark and Peer Comparison"
    repaired = repair_title_seo(title, max_total_chars=65, site_suffix=" - IPO Bulletin")
    _assert_no_split_words(title, repaired)
    assert len(repaired) + len(" - IPO Bulletin") <= 68, repaired


def test_long_title_without_separator_is_not_cut_mid_word():
    title = "Explaining the complete allotment and refund timeline for retail investors applying to SME issues"
    repaired = repair_title_seo(title, max_total_chars=65, site_suffix=" - IPO Bulletin")
    _assert_no_split_words(title, repaired)
    assert len(repaired) + len(" - IPO Bulletin") <= 68, repaired


def test_repaired_title_never_ends_with_dangling_separator():
    title = "IPO Refund Process: UPI Mandate Unblock, T+3 Timeline, Registrar Delays and What Investors Should Expect"
    repaired = repair_title_seo(title, max_total_chars=65, site_suffix=" - IPO Bulletin")
    assert not repaired.endswith((",", ":", "—", "–", "-")), repaired
    _assert_no_split_words(title, repaired)
