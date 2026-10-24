#!/usr/bin/env python3
"""C2: Internal Linking Engine — find contextually relevant inlinks.

For each post, find 3-5 other posts in the same hub (/ipo/<co>/ or /stocks/<co>/)
or on the same company that link naturally.

Reads:  n19/post_classification.csv
        n19/seo_scores.csv  (optional — prefer linking to low-score posts)
Writes: n19/internal_links.json  { post_id: [linked_post_id, ...] }

    python tools/seo_internal_links.py
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
SEO_CSV = BASE_DIR / "n19" / "seo_scores.csv"
OUT_PATH = BASE_DIR / "n19" / "internal_links.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description="C2: Internal Linking Engine")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[:args.limit]

    print(f"[C2] Loaded {len(rows)} posts")

    # Index posts by company
    by_company = defaultdict(list)
    by_type = defaultdict(list)
    for r in rows:
        by_company[r["company"]].append(r)
        by_type[r["type"]].append(r)

    # Load SEO scores for prioritisation
    scores = {}
    if SEO_CSV.exists():
        with open(SEO_CSV, "r", encoding="utf-8") as f:
            for srow in csv.DictReader(f):
                scores[srow["post_id"]] = int(srow["score"])

    links = {}
    link_count = 0
    for r in rows:
        pid = r["post_id"]
        co = r["company"]
        ptype = r["type"]
        siblings = by_company.get(co, [])
        # Exclude self
        siblings = [s for s in siblings if s["post_id"] != pid]
        # Sort by SEO score (low first — help the weaker posts)
        siblings.sort(key=lambda s: scores.get(s["post_id"], 70))
        # Take up to 5
        chosen = siblings[:5]
        links[pid] = [s["post_id"] for s in chosen]
        link_count += len(chosen)

        # Also cross-link related types (e.g., GMP post links to listing, review)
        related_types = {"gmp": ["listing", "review"], "review": ["gmp", "listing"],
                         "listing": ["gmp", "review"], "allotment-status": ["subscription-status", "news"],
                         "subscription-status": ["allotment-status", "news"]}
        if ptype in related_types and co:
            for rt in related_types[ptype]:
                for s in by_type.get(rt, []):
                    if s["company"] == co and s["post_id"] != pid and s["post_id"] not in links[pid]:
                        links[pid].append(s["post_id"])
                        link_count += 1
                        if len(links[pid]) >= 5:
                            break
                if len(links[pid]) >= 5:
                    break

    # Write output
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(links, f, indent=2, ensure_ascii=False)

    avg_links = link_count / len(rows) if rows else 0
    print(f"[C2] Generated {link_count} internal links across {len(rows)} posts (avg {avg_links:.1f}/post)")
    print(f"[C2] Output: {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
