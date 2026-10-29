import json
import re
import pytest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ORIGINAL_TERMS_PATH = REPO_ROOT / "wp-plugin" / "ipob-glossary" / "data" / "glossary_terms.json"
SEO_META_PATH = REPO_ROOT / "n33" / "glossary_seo_meta.json"

BANNED_WORDS = ["guaranteed", "sure-shot", "best", "risk-free"]


def load_original_terms():
    assert ORIGINAL_TERMS_PATH.exists(), f"File not found: {ORIGINAL_TERMS_PATH}"
    with open(ORIGINAL_TERMS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["terms"]


def load_seo_meta():
    assert SEO_META_PATH.exists(), f"File not found: {SEO_META_PATH}"
    with open(SEO_META_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_file_existence_and_valid_json():
    seo_data = load_seo_meta()
    assert isinstance(seo_data, list), "SEO meta JSON must be a list"


def test_term_count_and_slug_match():
    orig_terms = load_original_terms()
    seo_data = load_seo_meta()

    assert len(seo_data) == 68, f"Expected 68 terms, got {len(seo_data)}"
    assert len(orig_terms) == len(seo_data), "Count mismatch between original terms and SEO meta"

    orig_slugs = [t["slug"] for t in orig_terms]
    seo_slugs = [item["slug"] for item in seo_data]

    assert orig_slugs == seo_slugs, "Slugs or slug ordering does not match glossary_terms.json"


def test_schema_and_types():
    seo_data = load_seo_meta()
    for item in seo_data:
        assert isinstance(item, dict), "Each entry must be a dict"
        assert set(item.keys()) == {"slug", "seo_title", "seo_description"}, (
            f"Invalid keys in entry for {item.get('slug')}"
        )
        assert isinstance(item["slug"], str) and item["slug"].strip()
        assert isinstance(item["seo_title"], str) and item["seo_title"].strip()
        assert isinstance(item["seo_description"], str) and item["seo_description"].strip()


def test_uniqueness():
    seo_data = load_seo_meta()
    titles = [item["seo_title"] for item in seo_data]
    descriptions = [item["seo_description"] for item in seo_data]

    assert len(titles) == len(set(titles)), "Duplicate SEO titles found"
    assert len(descriptions) == len(set(descriptions)), "Duplicate SEO descriptions found"


def test_title_lengths():
    seo_data = load_seo_meta()
    for item in seo_data:
        slug = item["slug"]
        title = item["seo_title"]
        length = len(title)
        assert 50 <= length <= 60, (
            f"Title length error for '{slug}': length {length} is not in range 50..60. Title: '{title}'"
        )


def test_description_lengths():
    seo_data = load_seo_meta()
    for item in seo_data:
        slug = item["slug"]
        desc = item["seo_description"]
        length = len(desc)
        assert 140 <= length <= 155, (
            f"Description length error for '{slug}': length {length} is not in range 140..155. Description: '{desc}'"
        )


def test_no_banned_words():
    seo_data = load_seo_meta()
    for item in seo_data:
        slug = item["slug"]
        title = item["seo_title"]
        desc = item["seo_description"]

        for word in BANNED_WORDS:
            pattern = re.compile(r"\b" + re.escape(word) + r"\b", re.IGNORECASE)
            assert not pattern.search(title), f"Banned word '{word}' found in title for '{slug}'"
            assert not pattern.search(desc), f"Banned word '{word}' found in description for '{slug}'"


def test_single_sentence_plain_english():
    seo_data = load_seo_meta()
    for item in seo_data:
        slug = item["slug"]
        desc = item["seo_description"]

        # Description must end with a period
        assert desc.endswith("."), f"Description for '{slug}' must end with a period: '{desc}'"
        # Description must contain exactly one period (single sentence)
        assert desc.count(".") == 1, (
            f"Description for '{slug}' must be a single sentence (found {desc.count('.')} periods): '{desc}'"
        )


def test_original_definitions_and_slugs_unchanged():
    orig_terms = load_original_terms()
    # Read raw original file again to ensure it wasn't modified
    with open(ORIGINAL_TERMS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["terms"] == orig_terms, "Original terms in glossary_terms.json were modified"
