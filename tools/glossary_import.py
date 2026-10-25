#!/usr/bin/env python3
"""Glossary import - validate glossary_terms_v3.json and write to the plugin data folder.

Usage:
    python tools/glossary_import.py
        Validate and dry-run summary (no write).
    python tools/glossary_import.py --input h-a-exchange/claude-notes/glossary_terms_v3.json --write
        Validate, then write the term data to wp-plugin/ipob-glossary/data/glossary_terms.json.

Validation:
  - 68 unique slugs
  - Every term has: slug, title, short, definition, example, faq (>=3), related, kind, reviewed, source
  - Entity terms additionally have: official_url
  - Every related slug resolves to a defined term
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = BASE / "h-a-exchange" / "claude-notes" / "glossary_terms_v3.json"
DEFAULT_OUTPUT = BASE / "wp-plugin" / "ipob-glossary" / "data" / "glossary_terms.json"

EXPECTED_COUNT = 68

REQUIRED_FIELDS = ["slug", "title", "short", "definition", "example", "faq", "related", "kind", "reviewed", "source"]


def ready(term: dict) -> tuple[bool, str]:
    """Mirror of ipob-glossary.php expectations: definition 150+ words, example, 3+ FAQs, short, kind."""
    words = len((term.get("definition") or "").split())
    if words < 150:
        return False, f"definition only {words} words"
    if not term.get("example"):
        return False, "no example"
    if len(term.get("faq") or []) < 3:
        return False, f"only {len(term.get('faq', []))} FAQs"
    if not term.get("short"):
        return False, "no short text"
    if not term.get("kind"):
        return False, "no kind"
    return True, "ready"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate glossary terms and optionally write to the plugin data folder."
    )
    ap.add_argument("--input", default=str(DEFAULT_INPUT),
                    help="Input JSON file (default: h-a-exchange/claude-notes/glossary_terms_v3.json)")
    ap.add_argument("--write", action="store_true",
                    help="Write validated terms to wp-plugin/ipob-glossary/data/glossary_terms.json")
    args = ap.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f"[GLOSSARY IMPORT] ERROR: input file not found: {src}", file=sys.stderr)
        return 1

    data = json.loads(src.read_text(encoding="utf-8"))
    terms = data.get("terms", [])

    issues: list[str] = []

    if len(terms) != EXPECTED_COUNT:
        issues.append(f"expected {EXPECTED_COUNT} terms, got {len(terms)}")

    slugs = [t["slug"] for t in terms]
    if len(set(slugs)) != len(slugs):
        dups = [s for s in slugs if slugs.count(s) > 1]
        issues.append(f"duplicate slugs: {set(dups)}")

    for t in terms:
        for field in REQUIRED_FIELDS:
            if field not in t or t[field] in (None, "", [], {}):
                issues.append(f"  {t.get('slug', '?')}: missing field '{field}'")
        good, why = ready(t)
        if not good:
            issues.append(f"  {t.get('slug', '?')}: {why}")
        if t.get("kind") == "entity" and not t.get("official_url"):
            issues.append(f"  {t.get('slug', '?')}: entity without official_url")

    slug_set = set(slugs)
    for t in terms:
        for rel in t.get("related", []):
            if rel not in slug_set:
                issues.append(f"  {t.get('slug', '?')}: related '{rel}' not in term list")

    print(f"[GLOSSARY IMPORT] {len(terms)} terms, {len(slugs)} unique slugs")
    if issues:
        print(f"[GLOSSARY IMPORT] {len(issues)} issues - NOT writing:")
        for i in issues:
            print(f"  {i}")
        return 1

    print(f"[GLOSSARY IMPORT] {EXPECTED_COUNT} unique slugs: OK")
    print("[GLOSSARY IMPORT] All terms pass ready() (150+ words, example, 3+ FAQs, short, kind): OK")
    print("[GLOSSARY IMPORT] All entity terms have official_url: OK")
    print("[GLOSSARY IMPORT] All related slugs resolve: OK")

    seed = {
        "version": data.get("version", 3),
        "terms": terms,
    }

    if args.write:
        DEFAULT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_OUTPUT.write_text(
            json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"[GLOSSARY IMPORT] Written {DEFAULT_OUTPUT} ({len(terms)} terms)")

    if not args.write:
        print("[GLOSSARY IMPORT] dry run -- pass --write to save")

    return 0


if __name__ == "__main__":
    sys.exit(main())
