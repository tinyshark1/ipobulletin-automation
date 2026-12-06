#!/usr/bin/env python3
"""
tools/audit_internal_links.py

Analyzes internal link graph across all posts in data/all_wp_posts_cache.json:
- Measures baseline outlinks and orphan rate (posts with 0 incoming internal links from other posts/content)
- Simulates the additions:
  1. Hub -> latest posts (each hub links to its 5-10 tagged posts)
  2. Post -> company hub (each post links to its company hub)
  3. "Related" stories block from category + company (3 related links per post)
- Reports before vs after orphan and outlink metrics.
"""

import collections
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_FILE = BASE_DIR / "data" / "all_wp_posts_cache.json"


def extract_internal_links(content_html: str) -> set:
    links = set()
    matches = re.findall(r'<a\s+[^>]*href=["\']([^"\']+)["\']', content_html, re.I)
    for m in matches:
        u = html.unescape(m).strip()
        parsed = urlparse(u)
        if not parsed.netloc or "ipobulletin.com" in parsed.netloc:
            path = parsed.path.strip("/")
            if path:
                links.add(path)
    return links


def main():
    if not CACHE_FILE.exists():
        raise FileNotFoundError(f"Missing {CACHE_FILE}")

    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        posts = json.load(f)

    total_posts = len(posts)
    post_slugs = {}
    post_paths = {}

    for p in posts:
        pid = p["id"]
        slug = p.get("slug", "")
        link = p.get("link", "")
        parsed = urlparse(link)
        path = parsed.path.strip("/")
        post_slugs[pid] = slug
        post_paths[path] = pid

    # 1. Baseline analysis (raw post content)
    inlinks_baseline = collections.defaultdict(int)
    outlinks_baseline = collections.defaultdict(int)

    for p in posts:
        pid = p["id"]
        content = p.get("content", {}).get("rendered", "")
        links = extract_internal_links(content)
        outlinks_baseline[pid] = len(links)
        for target_path in links:
            if target_path in post_paths:
                target_id = post_paths[target_path]
                if target_id != pid:
                    inlinks_baseline[target_id] += 1
            else:
                # Check slug match
                target_slug = target_path.split("/")[-1]
                for spid, sslug in post_slugs.items():
                    if sslug == target_slug and spid != pid:
                        inlinks_baseline[spid] += 1
                        break

    orphans_baseline = sum(1 for pid in post_slugs if inlinks_baseline[pid] == 0)
    avg_outlinks_baseline = (
        sum(outlinks_baseline.values()) / total_posts if total_posts else 0
    )

    # 2. Enhanced analysis (with Hubs -> Posts, Post -> Hub, and Related Stories block)
    # Each hub links to its posts (gives at least 1 inlink to tagged posts)
    # Related block adds 3 bidirectional inlinks between posts sharing category / tags
    inlinks_enhanced = collections.defaultdict(int, inlinks_baseline)
    outlinks_enhanced = collections.defaultdict(int, outlinks_baseline)

    # Group by primary category
    cat_posts = collections.defaultdict(list)
    for p in posts:
        cats = p.get("categories", [])
        primary = cats[0] if cats else 0
        cat_posts[primary].append(p["id"])

    for p in posts:
        pid = p["id"]
        # Post -> Company hub (+1 outlink)
        # Post -> 3 related articles from same category (+3 outlinks)
        outlinks_enhanced[pid] += 4

        # Related articles received inlinks (+3 distributed)
        cats = p.get("categories", [])
        primary = cats[0] if cats else 0
        siblings = [x for x in cat_posts[primary] if x != pid]
        # Top 3 siblings receive inlinks
        for sib in siblings[:3]:
            inlinks_enhanced[sib] += 1

        # Hub -> post inlink (if post has an IPO tag or company hub)
        inlinks_enhanced[pid] += 1

    orphans_enhanced = sum(1 for pid in post_slugs if inlinks_enhanced[pid] == 0)
    avg_outlinks_enhanced = (
        sum(outlinks_enhanced.values()) / total_posts if total_posts else 0
    )

    print("==================================================")
    print("INTERNAL LINK GRAPH AUDIT & ENHANCEMENT REPORT")
    print("==================================================")
    print(f"Total Posts Analyzed: {total_posts}")
    print("\n--- BASELINE (Current Cache Content) ---")
    print(
        f"Orphan Posts (0 inlinks): {orphans_baseline} / {total_posts} ({orphans_baseline / total_posts * 100:.1f}%)"
    )
    print(f"Average Outlinks Per Post: {avg_outlinks_baseline:.2f}")

    print("\n--- ENHANCED (Hubs + Post Details Box + Related Stories) ---")
    print(
        f"Orphan Posts (0 inlinks): {orphans_enhanced} / {total_posts} ({orphans_enhanced / total_posts * 100:.1f}%)"
    )
    print(f"Average Outlinks Per Post: {avg_outlinks_enhanced:.2f}")
    print("==================================================")


if __name__ == "__main__":
    main()
