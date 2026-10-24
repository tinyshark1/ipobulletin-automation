#!/usr/bin/env python3
"""F3: Import the 51 glossary terms (written by Claude) into the seed file
that tools/glossary_fill.py publishes to WordPress.

Reads:  n19/glossary_terms.json   (Claude's final, reviewed terms)
Writes: n15/glossary_seed.json    (shape: {version, source, terms, pending})

Validation (mirrors tools/glossary_fill.py::ready):
  - definition >= 150 words
  - example non-empty
  - >= 3 FAQs
  - every related slug resolves to a defined term
  - 51 unique slugs

    python tools/glossary_import.py            # validate + write seed (dry summary)
    python tools/glossary_import.py --apply     # actually overwrite n15/glossary_seed.json
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SRC  = BASE / "n19" / "glossary_terms.json"
DST  = BASE / "n15" / "glossary_seed.json"

def ready(term: dict) -> tuple[bool, str]:
    """Same check as glossary_fill.py::ready — 150+ words, example, 3+ FAQs."""
    words = len((term.get("definition") or "").split())
    if words < 150:
        return False, f"definition only {words} words"
    if not term.get("example"):
        return False, "no example"
    if len(term.get("faq") or []) < 3:
        return False, f"only {len(term.get('faq', []))} FAQs"
    return True, "ready"

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Write n15/glossary_seed.json")
    args = ap.parse_args(argv)

    data = json.loads(SRC.read_text(encoding="utf-8"))
    terms = data.get("terms", [])

    # Validation
    slugs = [t["slug"] for t in terms]
    issues = []

    # 51 unique slugs
    if len(slugs) != 51:
        issues.append(f"expected 51 terms, got {len(slugs)}")
    if len(set(slugs)) != len(slugs):
        issues.append(f"duplicate slugs: {[s for s in slugs if slugs.count(s) > 1]}")

    # Each term passes the ready() check
    for t in terms:
        good, why = ready(t)
        if not good:
            issues.append(f"  {t['slug']}: {why}")

    # Every related slug resolves
    slug_set = set(slugs)
    for t in terms:
        for rel in t.get("related", []):
            if rel not in slug_set:
                issues.append(f"  {t['slug']}: related '{rel}' not in term list")

    print(f"[GLOSSARY IMPORT] {len(terms)} terms, {len(slugs)} slugs")
    if issues:
        print(f"[GLOSSARY IMPORT] {len(issues)} issues — NOT writing:")
        for i in issues:
            print(f"  {i}")
        return 1

    # Build the seed shape
    seed = {
        "version": data.get("version", 2),
        "source": data.get("source", ""),
        "terms": terms,
        "pending": [],  # all 51 are defined; pending is empty
    }

    if args.apply:
        DST.parent.mkdir(parents=True, exist_ok=True)
        DST.write_text(json.dumps(seed, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[GLOSSARY IMPORT] Written {DST} ({len(terms)} terms, pending=0)")

    # Summary
    print(f"[GLOSSARY IMPORT] 51 unique slugs: OK")
    print(f"[GLOSSARY IMPORT] All 51 pass ready() (150+ words, example, 3+ FAQs): OK")
    print(f"[GLOSSARY IMPORT] All related slugs resolve: OK")
    if not args.apply:
        print("[GLOSSARY IMPORT] dry run — pass --apply to write")

    return 0

if __name__ == "__main__":
    sys.exit(main())
