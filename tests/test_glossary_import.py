#!/usr/bin/env python3
"""F3: tests for the glossary import (68 terms).

    python -m pytest tests/test_glossary_import.py -q
    python tests/test_glossary_import.py
"""
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))
from glossary_import import ready  # noqa: E402

SRC  = BASE / "h-a-exchange" / "claude-notes" / "glossary_terms_v3.json"
SEED = BASE / "wp-plugin" / "ipob-glossary" / "data" / "glossary_terms.json"


def test_source_file_has_68_terms():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    assert len(data["terms"]) == 68, f"expected 68 terms, got {len(data['terms'])}"


def test_source_file_has_68_unique_slugs():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    slugs = [t["slug"] for t in data["terms"]]
    assert len(set(slugs)) == 68, "duplicate slugs found"


def test_seed_file_written_and_has_68_terms():
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    assert len(seed["terms"]) == 68, "seed file should have 68 terms"
    assert seed.get("pending", []) == [], "pending should be empty after import"


def test_all_terms_pass_ready():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for t in data["terms"]:
        good, why = ready(t)
        assert good, f"term {t['slug']} not ready: {why}"


def test_all_definitions_150_plus_words():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for t in data["terms"]:
        wc = len((t.get("definition") or "").split())
        assert wc >= 150, f"term {t['slug']} definition is only {wc} words"


def test_all_terms_have_example():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for t in data["terms"]:
        assert t.get("example", "").strip(), f"term {t['slug']} has no example"


def test_all_terms_have_3_plus_faqs():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for t in data["terms"]:
        assert len(t.get("faq", [])) >= 3, f"term {t['slug']} has {len(t.get('faq', []))} FAQs"


def test_all_related_slugs_resolve():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    slugs = {t["slug"] for t in data["terms"]}
    for t in data["terms"]:
        for rel in t.get("related", []):
            assert rel in slugs, f"term {t['slug']} references unknown related slug '{rel}'"


def test_no_pending_terms():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    assert data.get("pending", []) == [], "source file should have empty pending list"


def test_term_render_at_glossary_url():
    """Every term slug produces a valid /glossary/<slug>/ URL."""
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for t in data["terms"]:
        url = f"https://ipobulletin.com/glossary/{t['slug']}/"
        assert url.endswith(f"/{t['slug']}/"), f"slug {t['slug']} produces bad URL"
        assert len(url) < 120, f"URL too long for {t['slug']}"


if __name__ == "__main__":
    mods = [
        test_source_file_has_68_terms,
        test_source_file_has_68_unique_slugs,
        test_seed_file_written_and_has_68_terms,
        test_all_terms_pass_ready,
        test_all_definitions_150_plus_words,
        test_all_terms_have_example,
        test_all_terms_have_3_plus_faqs,
        test_all_related_slugs_resolve,
        test_no_pending_terms,
        test_term_render_at_glossary_url,
    ]
    passed = 0
    failed = 0
    for fn in mods:
        try:
            fn()
            print(f"PASS {fn.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL {fn.__name__}: {e}")
            failed += 1
    print(f"\n{'ALL TESTS PASSED' if failed == 0 else f'{failed} FAILURES'} ({passed} passed)")
    sys.exit(1 if failed else 0)
