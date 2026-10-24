#!/usr/bin/env python3
"""N14 hub audit + cleanup, dry-run by default.

    python tools/hub_cleanup.py --dry-run            # prints what it would do, changes nothing
    python tools/hub_cleanup.py --apply              # drafts/merges + writes 301 aliases
    python tools/hub_cleanup.py --audit n14/hub_audit.csv   # rebuild the CSV from the sitemap

Reads the live hub list from the ipob_ipo sitemap (our own site), classifies each slug, and never deletes
anything: junk hubs are set to draft + noindex (terms cannot be deleted without losing posts), and merges
keep the old slug as a 301 through the `ipob_hub_aliases` option that the plugin resolves.

No WordPress login is used by --dry-run; --apply needs WP_URL / WP_USER / WP_APP_PASSWORD in the env and
posts to /wp-json/ipob/v1/hub-cleanup (the plugin endpoint, added in 1.1.0).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

SITEMAP = "https://ipobulletin.com/ipob_ipo-sitemap.xml"
CSV_PATH = Path(__file__).resolve().parent.parent / "n14" / "hub_audit.csv"

# slugs built from an article title rather than a company name
JUNK_WORDS = {
    "openai", "anthropic", "bezos", "ai", "fixed", "indian", "understanding", "asba", "anchor",
    "investor", "africa", "blue-origin", "peak-xv", "tata-leadership", "prestige", "sathya-agencies",
    "sunil-singhania", "exclusive", "upcoming", "what", "why", "how", "ipo-market", "sme-ipo-guide",
}
# (duplicate slug, surviving slug)
DUPLICATES = {
    "jio-platforms-ipo": "reliance-jio-platforms-ipo",
    "ravita-engg-nse-sme-ipo": "ravita-engineering-sme-ipo",
    "ravita-engg-ipo": "ravita-engineering-sme-ipo",
    "acme-ipo": "acme-universal-ipo",
    "acme-india-industries-ipo": "acme-universal-ipo",
    "sai-urja-ipo": "sai-urja-indo-ventures-ipo",
}


def fetch_slugs() -> list[str]:
    with urllib.request.urlopen(SITEMAP, timeout=30) as r:
        xml = r.read().decode("utf-8", "replace")
    urls = re.findall(r"<loc><!\[CDATA\[([^\]]+)\]\]></loc>", xml)
    return [u.rstrip("/").split("/")[-1] for u in urls]


def classify(slug: str) -> tuple[str, str, str]:
    """return (has_real_ipo_match, duplicate_of, action, reason)"""
    base = slug[:-4] if slug.endswith("-ipo") else slug
    if slug in DUPLICATES:
        return "no", DUPLICATES[slug], "merge", "another hub exists for the same company; old slug keeps a 301"
    if any(base == w or base.startswith(w + "-") for w in JUNK_WORDS):
        return "no", "", "draft+noindex", "slug is an article topic, not a company"
    if base.count("-") >= 7:
        return "no", "", "draft+noindex", "slug is a headline, too long to be a company name"
    if len(base) < 4:
        return "no", "", "draft+noindex", "slug is too short to identify a company"
    return "yes", "", "keep", "reads as a company name"


def audit() -> int:
    slugs = sorted(set(fetch_slugs()))
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for slug in slugs:
        match, dup, action, reason = classify(slug)
        rows.append({"slug": slug, "title": slug.replace("-", " ").title(), "has_real_ipo_match": match,
                     "duplicate_of": dup, "action": action, "reason": reason})
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["slug", "title", "has_real_ipo_match", "duplicate_of", "action", "reason"])
        w.writeheader()
        w.writerows(rows)
    keep = sum(1 for r in rows if r["action"] == "keep")
    merge = sum(1 for r in rows if r["action"] == "merge")
    draft = sum(1 for r in rows if r["action"] == "draft+noindex")
    print(f"[AUDIT] {len(rows)} hubs: {keep} keep, {merge} merge, {draft} draft+noindex -> {CSV_PATH}")
    return 0


def load_rows(path: Path) -> list[dict]:
    if path.exists():
        with path.open(encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    return [dict(slug=s, title=s.replace("-", " ").title(), has_real_ipo_match=classify(s)[0],
                 duplicate_of=classify(s)[1], action=classify(s)[2], reason=classify(s)[3]) for s in sorted(set(fetch_slugs()))]


def apply_action(row: dict, url: str, user: str, password: str) -> tuple[int, str]:
    import base64
    body = json.dumps({"slug": row["slug"], "action": row["action"], "duplicate_of": row["duplicate_of"]}).encode()
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    req = urllib.request.Request(url.rstrip("/") + "/wp-json/ipob/v1/hub-cleanup", data=body, method="POST",
                                headers={"Authorization": "Basic " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return 0, type(e).__name__


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Audit and clean IPO hubs (dry-run by default).")
    ap.add_argument("--dry-run", action="store_true", help="print the plan only (default)")
    ap.add_argument("--apply", action="store_true", help="ask the site to apply it")
    ap.add_argument("--audit", nargs="?", const=str(CSV_PATH), help="rebuild the CSV from the live sitemap")
    args = ap.parse_args(argv)

    if args.audit:
        return audit()

    rows = load_rows(CSV_PATH)
    todo = [r for r in rows if r["action"] != "keep"]
    print(f"[PLAN] {len(rows)} hubs, {len(todo)} need action")
    for r in todo[:200]:
        print(f"  {r['action']:<14} {r['slug']:<48} {r['duplicate_of'] or r['reason']}")
    if not args.apply:
        print("[PLAN] dry run only - nothing changed. Raj runs --apply when ready.")
        return 0
    url, user, password = os.getenv("WP_URL"), os.getenv("WP_USER"), os.getenv("WP_APP_PASSWORD")
    if not (url and user and password):
        print("[PLAN] WP_URL / WP_USER / WP_APP_PASSWORD must be set for --apply; nothing changed")
        return 2
    ok = 0
    for r in todo:
        status, body = apply_action(r, url, user, password)
        print(f"  {status} {r['slug']} {body}")
        ok += 1 if status == 200 else 0
    print(f"[APPLY] {ok}/{len(todo)} applied")
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
