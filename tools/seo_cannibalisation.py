#!/usr/bin/env python3
"""B4: Cannibalisation Report — find posts with competing URL patterns.

Two URLs cannibalise each other if they:
  1. Share the same /ipo/<company>/ or /stocks/<company>/ parent hub
  2. OR target the same keyword (company + type) with different URL paths
  3. OR have identical slugs across different hubs

Reads:  n19/post_classification.csv
Writes: n19/cannibalisation_report.csv

    python tools/seo_cannibalisation.py
"""
from __future__ import annotations
import argparse, csv
from collections import Counter, defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
OUT_PATH = BASE_DIR / "n19" / "cannibalisation_report.csv"


def main(argv=None):
    ap = argparse.ArgumentParser(description="B4: Cannibalisation Report")
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print(f"[B4] Loaded {len(rows)} classified posts")

    # Group by hub parent path
    hub_groups = defaultdict(list)
    for r in rows:
        url = r["new_url"]
        # Extract parent path: /ipo/<co>/ or /stocks/<co>/ or /index/<co>/
        parts = url.replace("https://ipobulletin.com/", "").split("/")
        if len(parts) >= 2:
            parent = f"/{parts[0]}/{parts[1]}/"
        else:
            parent = "/news/"
        hub_groups[parent].append(r)

    # Find collisions: same hub + same type → competing URLs
    collisions = []
    for parent, group in hub_groups.items():
        type_groups = defaultdict(list)
        for r in group:
            type_groups[r["type"]].append(r)
        for ptype, posts in type_groups.items():
            if len(posts) > 1 and parent != "/news/":
                # Multiple posts with same type under same hub
                slugs = [p["new_url"].split("/")[-2] for p in posts if p["new_url"].split("/")[-2]]
                if len(set(slugs)) > 1:
                    collisions.append({
                        "hub": parent,
                        "type": ptype,
                        "count": len(posts),
                        "posts": "; ".join(f"{p['post_id']}:{p['new_url'].split('/')[-2]}" for p in posts[:5]),
                    })

    # Find duplicate slugs across different hubs
    slug_seen = defaultdict(list)
    for r in rows:
        url = r["new_url"]
        slug = url.replace("https://ipobulletin.com/", "").split("/")[-2]
        slug_seen[slug].append(r)

    dup_slugs = []
    for slug, posts in slug_seen.items():
        urls = set(p["new_url"] for p in posts)
        if len(urls) > 1:
            dup_slugs.append({
                "slug": slug,
                "url_count": len(urls),
                "posts": "; ".join(f"{p['post_id']}:{p['new_url']}" for p in posts[:5]),
            })

    # Find /news/ posts with generic keywords that compete with hub pages
    news_generic = defaultdict(list)
    for r in rows:
        if r["type"] == "news" and r["company"]:
            key = (r["company"], r["type"])
            news_generic[key].append(r)

    competing_news = []
    for (co, ptype), posts in news_generic.items():
        if len(posts) > 1:
            competing_news.append({
                "company": co,
                "type": ptype,
                "count": len(posts),
                "urls": "; ".join(p["new_url"] for p in posts[:5]),
            })

    # Write report
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "key", "count", "details"])
        w.writerow([])
        w.writerow(["=== 1. Same hub + same type (competing) ==="])
        w.writerow(["hub", "type", "count", "posts"])
        for c in collisions:
            w.writerow([c["hub"], c["type"], c["count"], c["posts"]])
        w.writerow([])
        w.writerow(["=== 2. Duplicate slugs across hubs ==="])
        w.writerow(["slug", "url_count", "posts"])
        for d in dup_slugs[:50]:
            w.writerow([d["slug"], d["url_count"], d["posts"]])
        w.writerow([])
        w.writerow(["=== 3. Multiple /news/ posts for same company+type ==="])
        w.writerow(["company", "type", "count", "urls"])
        for n in competing_news:
            w.writerow([n["company"], n["type"], n["count"], n["urls"]])

    total_cannib = len(collisions) + len(dup_slugs) + len(competing_news)
    print(f"[B4] Cannibalisation issues found: {total_cannib}")
    print(f"    Same hub+type collisions: {len(collisions)}")
    print(f"    Duplicate slugs: {len(dup_slugs)}")
    print(f"    Competing news posts: {len(competing_news)}")
    print(f"[B4] Report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
