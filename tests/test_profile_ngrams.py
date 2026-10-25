"""Tests for N27 §4: Company profile schema, field hiding, market cap math, and n-gram overlap."""
import json
import re
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "n27" / "examples"


def get_words(text: str) -> list[str]:
    """Tokenize text into lowercase words."""
    return re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())


def max_ngram_overlap(text1: str, text2: str) -> int:
    """Find the length of the longest consecutive word sequence shared between text1 and text2."""
    words1 = get_words(text1)
    words2 = get_words(text2)
    if not words1 or not words2:
        return 0

    set2_ngrams = {}
    max_len = 0
    # Check sequences from length 1 up to len(words1)
    for n in range(1, min(len(words1), len(words2)) + 1):
        ngrams2 = set(tuple(words2[i:i+n]) for i in range(len(words2) - n + 1))
        found = False
        for i in range(len(words1) - n + 1):
            if tuple(words1[i:i+n]) in ngrams2:
                found = True
                max_len = n
                break
        if not found:
            break
    return max_len


def test_worked_examples_exist():
    examples = list(EXAMPLES_DIR.glob("*_profile.json"))
    assert len(examples) >= 3, f"Expected 3 worked examples, found {len(examples)}"


@pytest.mark.parametrize("example_file", list(EXAMPLES_DIR.glob("*_profile.json")))
def test_worked_example_schema_and_math(example_file):
    data = json.loads(example_file.read_text(encoding="utf-8"))
    
    # Required root keys
    for req in ("company_name", "slug", "verified_on", "sources_line", "what_it_does"):
        assert req in data, f"Missing required root key {req} in {example_file.name}"

    # Confidence per section
    wid = data["what_it_does"]
    assert wid.get("confidence") in ("verified", "document")
    assert len(wid.get("text", "").split(".")) >= 2, "What it does should be 2 to 4 sentences"

    # Financials and Market Cap Math
    if "financials" in data:
        fin = data["financials"]
        assert fin.get("confidence") in ("verified", "document", "not_verified")
        if fin.get("confidence") == "verified":
            shares = fin.get("post_issue_shares_cr")
            price = fin.get("issue_price")
            mcap = fin.get("market_cap_cr")
            if shares and price and mcap:
                expected_mcap = round(shares * price, 2)
                # Allow minor rounding tolerance (within 1%)
                assert abs(expected_mcap - mcap) < 1.0, (
                    f"Market cap math mismatch: {shares} Cr shares * ₹{price} = {expected_mcap}, got {mcap}"
                )


@pytest.mark.parametrize("example_file", list(EXAMPLES_DIR.glob("*_profile.json")))
def test_no_zero_placeholders(example_file):
    data = json.loads(example_file.read_text(encoding="utf-8"))
    
    # Check that string fields are not "0" or "-"
    def check_clean(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, str):
                    assert v.strip() not in ("0", "-", "N/A", "null"), f"Found placeholder '{v}' in key '{k}'"
                elif isinstance(v, (dict, list)):
                    check_clean(v)
        elif isinstance(obj, list):
            for item in obj:
                check_clean(item)

    check_clean(data)


@pytest.mark.parametrize("example_file", list(EXAMPLES_DIR.glob("*_profile.json")))
def test_ngram_overlap_with_third_party(example_file):
    """Assert consecutive word overlap with known aggregator boilerplates is strictly <= 7 words (fails above 8)."""
    data = json.loads(example_file.read_text(encoding="utf-8"))
    
    # Common aggregator scraper phrases / boilerplate
    third_party_samples = [
        "incorporated in the year the company is engaged in the business of manufacturing",
        "the company proposes to utilize the net proceeds from the fresh issue towards funding capital expenditure requirements",
        "the issue consists of a fresh issue of equity shares and an offer for sale",
        "investors should read the draft red herring prospectus before making any investment decision in the issue",
        "chittorgarh ipo review moneycontrol ipowatch grey market premium today live updates"
    ]
    
    prose_to_test = []
    if "what_it_does" in data and "text" in data["what_it_does"]:
        prose_to_test.append(data["what_it_does"]["text"])
    if "risks" in data:
        prose_to_test.extend(data["risks"])
    if "retail_takeaways" in data:
        prose_to_test.extend(data["retail_takeaways"])

    for text in prose_to_test:
        for sample in third_party_samples:
            overlap = max_ngram_overlap(text, sample)
            assert overlap <= 7, (
                f"N-gram overlap exceeds limit: {overlap} consecutive words matched in {example_file.name}: '{text}'"
            )


def test_php_template_field_hiding():
    """Verify taxonomy-ipob_ipo.php contains field hiding and confidence guards."""
    php_code = (REPO_ROOT / "wp-theme" / "ipobulletin-v4" / "taxonomy-ipob_ipo.php").read_text(encoding="utf-8")
    assert "$is_verified" in php_code
    assert "in_array( $section['confidence'] ?? '', array( 'verified', 'document' ), true )" in php_code
    assert "post-issue shares &times; upper band issue price" in php_code
    assert "noindex,follow" in php_code
    assert "'@type'        => 'Organization'" in php_code
