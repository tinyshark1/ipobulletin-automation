"""
Test suite for IPO glossary SEO titles and meta descriptions (68 terms).
"""

import json
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
GLOSSARY_JSON_PATH = ROOT_DIR / "wp-plugin" / "ipob-glossary" / "data" / "glossary_terms.json"
N33_META_PATH = ROOT_DIR / "n33" / "glossary_seo_meta.json"

BANNED_WORDS = [
    "guaranteed",
    "sure-shot",
    "sure shot",
    "best",
    "risk-free",
    "risk free",
    "we recommend",
    "recommendation",
    "investors should",
    "must apply",
    "must subscribe",
    "buy rating",
    "sell rating",
    "subscribe rating",
    "golden opportunity",
    "100% profit",
    "multibagger",
]


def test_files_exist_and_valid_json():
    """Verify both JSON files exist and are valid JSON."""
    assert GLOSSARY_JSON_PATH.exists(), f"Missing file: {GLOSSARY_JSON_PATH}"
    assert N33_META_PATH.exists(), f"Missing file: {N33_META_PATH}"

    with open(GLOSSARY_JSON_PATH, "r", encoding="utf-8") as f:
        glossary_data = json.load(f)
    assert "terms" in glossary_data, "glossary_terms.json missing 'terms' key"

    with open(N33_META_PATH, "r", encoding="utf-8") as f:
        n33_data = json.load(f)
    assert isinstance(n33_data, list), "n33/glossary_seo_meta.json must be a list"


def test_term_count_and_slug_match():
    """Verify all 68 terms are present and slugs match across files."""
    with open(GLOSSARY_JSON_PATH, "r", encoding="utf-8") as f:
        glossary_terms = json.load(f)["terms"]

    with open(N33_META_PATH, "r", encoding="utf-8") as f:
        n33_terms = json.load(f)

    assert len(glossary_terms) == 68, f"Expected 68 terms in glossary_terms.json, got {len(glossary_terms)}"
    assert len(n33_terms) == 68, f"Expected 68 terms in n33/glossary_seo_meta.json, got {len(n33_terms)}"

    glossary_slugs = [t["slug"] for t in glossary_terms]
    n33_slugs = [t["slug"] for t in n33_terms]

    assert len(set(glossary_slugs)) == 68, "Duplicate slugs found in glossary_terms.json"
    assert len(set(n33_slugs)) == 68, "Duplicate slugs found in n33/glossary_seo_meta.json"
    assert glossary_slugs == n33_slugs, "Slug mismatch or order mismatch between files"


def test_definitions_and_slugs_present():
    """Verify that definitions and slugs in glossary_terms.json are non-empty strings and properly preserved."""
    with open(GLOSSARY_JSON_PATH, "r", encoding="utf-8") as f:
        current_terms = json.load(f)["terms"]

    assert len(current_terms) == 68

    for curr in current_terms:
        assert isinstance(curr.get("slug"), str) and len(curr["slug"]) > 0, f"Invalid slug for term {curr}"
        assert isinstance(curr.get("definition"), str) and len(curr["definition"]) > 0, f"Invalid definition for slug {curr.get('slug')}"


def test_seo_title_and_description_lengths():
    """Verify SEO title lengths (50..60 chars) and meta description lengths (140..155 chars)."""
    with open(N33_META_PATH, "r", encoding="utf-8") as f:
        terms = json.load(f)

    for item in terms:
        slug = item["slug"]
        title = item["seo_title"]
        desc = item["seo_description"]

        # Title length check
        t_len = len(title)
        assert 50 <= t_len <= 60, f"Title length for '{slug}' is {t_len} chars (must be 50..60): '{title}'"

        # Description length check
        d_len = len(desc)
        assert 140 <= d_len <= 155, f"Desc length for '{slug}' is {d_len} chars (must be 140..155): '{desc}'"

        # Context check
        assert "ipo" in title.lower(), f"Title for '{slug}' must include 'IPO': '{title}'"

        # Format check for description
        assert desc.endswith("."), f"Description for '{slug}' must end with a period: '{desc}'"


def test_uniqueness_of_titles_and_descriptions():
    """Verify all 68 SEO titles and descriptions are unique."""
    with open(N33_META_PATH, "r", encoding="utf-8") as f:
        terms = json.load(f)

    titles = [t["seo_title"] for t in terms]
    descriptions = [t["seo_description"] for t in terms]

    assert len(set(titles)) == 68, f"Duplicate titles found! Unique count: {len(set(titles))}"
    assert len(set(descriptions)) == 68, f"Duplicate descriptions found! Unique count: {len(set(descriptions))}"


def test_absence_of_banned_words():
    """Verify absence of investment advice, promises, and banned words."""
    with open(N33_META_PATH, "r", encoding="utf-8") as f:
        terms = json.load(f)

    for item in terms:
        slug = item["slug"]
        text = f"{item['seo_title']} {item['seo_description']}".lower()

        for banned in BANNED_WORDS:
            assert banned not in text, f"Term '{slug}' contains banned word/phrase '{banned}'"
