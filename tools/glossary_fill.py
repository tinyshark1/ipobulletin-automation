#!/usr/bin/env python3
"""N15 Part B: create/update the glossary posts from n15/glossary_seed.json.

Dry run by default. A term is only written when it has a definition of at least 60 words, an example and three
FAQs - the seed deliberately leaves 35 terms empty, and this tool refuses to publish placeholders.

    python tools/glossary_fill.py            # what would be created/updated
    python tools/glossary_fill.py --apply    # POST to /wp-json/wp/v2/ipob_term (application password)
"""
from __future__ import annotations
import argparse, base64, json, os, sys, urllib.request
from pathlib import Path

SEED = Path(__file__).resolve().parent.parent / "n15" / "glossary_seed.json"

def ready(term: dict) -> tuple[bool, str]:
    words = len((term.get("definition") or "").split())
    if words < 150:   # the spec asks for 150-300 words; the seed holds short drafts
        return False, f"definition only {words} words"
    if not term.get("example"):
        return False, "no worked example"
    if len(term.get("faq") or []) < 3:
        return False, "fewer than 3 FAQs"
    return True, "ready"

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    ok, skipped = [], []
    for t in seed["terms"]:
        good, why = ready(t)
        (ok if good else skipped).append((t["slug"], why))
    print(f"[GLOSSARY] {len(ok)} ready, {len(skipped)} below the 150-word spec (drafts, not published), {len(seed.get('pending', []))} still to write")
    for slug, why in skipped:
        print(f"  refused {slug}: {why}")
    if not args.apply:
        print("[GLOSSARY] dry run - nothing written")
        return 0
    url, user, pw = os.getenv("WORDPRESS_URL"), os.getenv("WORDPRESS_USERNAME"), os.getenv("WORDPRESS_APP_PASSWORD")
    if not (url and user and pw):
        print("[GLOSSARY] credentials missing; nothing written")
        return 2
    token = base64.b64encode(f"{user}:{pw}".encode()).decode()
    for t in seed["terms"]:
        good, _ = ready(t)
        if not good:
            continue
        body = json.dumps({"title": t["title"], "slug": t["slug"], "status": "publish",
                           "content": t["definition"], "excerpt": t["definition"][:180],
                           "meta": {}}).encode()
        req = urllib.request.Request(url.rstrip("/") + "/wp-json/wp/v2/ipob_term", data=body, method="POST",
            headers={"Authorization": "Basic " + token, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(" ", r.status, t["slug"])
        except Exception as e:
            print(" ", type(e).__name__, t["slug"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
