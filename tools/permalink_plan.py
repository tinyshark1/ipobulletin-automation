#!/usr/bin/env python3
"""P1: propose SEO-clean permalinks for every post. Dry-run only - it never writes to the site.

Rules (Raj's spec): 3-6 words, <= 60 chars, lowercase ASCII, hyphens, main keyword first, stop words dropped,
numbers kept only if meaningful, '₹' -> 'rs', no dates, no duplicates, never a media-file collision.

Reads the live post sitemap and the public REST index, then writes:
    n17/permalink_plan.csv      id, old_url, new_url, rule_applied, risk
    n17/permalink_summary.md    counts, collisions, changes by rule

    python tools/permalink_plan.py
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://ipobulletin.com"
UA = {"User-Agent": "IPO-Bulletin-Permalink/1.0"}
STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at", "by", "from", "is", "are",
        "ipo", "sme", "ltd", "limited", "update", "news", "today", "latest", "how", "what", "why", "when",
        "your", "you", "this", "that", "should", "can", "will", "upcoming", "get", "all", "about"}
# words that carry meaning but add length
KEEP_NUMBERS = re.compile(r"\d")


def get(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def slugify(title: str, post_id: int, used: set[str]) -> tuple[str, str]:
    """Return (new_slug, rule). Rule names describe which transformation applied."""
    t = title
    rule = "clean"
    t = t.replace("₹", "rs").replace("&#8377;", "rs").replace("%E2%82%B9", "rs")
    t = t.lower()
    # drop non-ascii (keeps ASCII letters, digits, spaces, hyphens)
    t = re.sub(r"[^a-z0-9\s-]", " ", t)
    words = [w for w in re.split(r"\s+", t) if w and w not in STOP]
    if len(words) > 6:
        words = words[:6]
        rule = "trimmed-to-6"
    elif len(words) < 3:
        rule = "kept-short"
    slug = "-".join(words)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    if len(slug) > 60:
        slug = slug[:60].rstrip("-")
        rule = "truncated-60"
    if slug in used:
        slug = f"{slug}-{post_id}"
        rule = "deduped-with-id"
    used.add(slug)
    return slug, rule


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="n17/permalink_plan.csv")
    ap.add_argument("--summary", default="n17/permalink_summary.md")
    args = ap.parse_args(argv)

    # posts from the sitemap (has the real slugs)
    xml = get(f"{BASE}/post-sitemap.xml")
    urls = re.findall(r"<loc><!\[CDATA\[([^\]]+)\]\]></loc>", xml) or re.findall(r"<loc>([^<]+)</loc>", xml)
    if not urls:
        print("[PLAN] could not read post-sitemap.xml (empty or CDATA-free); trying wp/v2/posts")
        posts = []
        page = 1
        while page <= 15:
            try:
                data = json.loads(get(f"{BASE}/wp-json/wp/v2/posts?per_page=100&page={page}&_fields=id,link,title"))
            except Exception as e:
                print(f"[PLAN] REST page {page}: {type(e).__name__} - stopping")
                break
            if not data:
                break
            posts += data
            page += 1
        rows = []
        for p in posts:
            rows.append({"id": p["id"], "url": p["link"], "title": p["title"]["rendered"]})
    else:
        rows = []
        for u in urls:
            # title is unknown from the sitemap; use the slug's last segment as a best-effort title
            seg = u.rstrip("/").split("/")[-1].removesuffix(".html")
            rows.append({"id": None, "url": u, "title": seg.replace("-", " ")})

    used: set[str] = set()
    by_rule: Counter = Counter()
    out_rows = []
    for r in rows:
        slug, rule = slugify(r["title"], r.get("id") or 0, used)
        old = r["url"]
        new = f"{BASE}/news/{slug}/"
        by_rule[rule] += 1
        risk = ""
        if "%" in old or "e2%82" in old.lower():
            risk = "old-url-has-encoded-rs"
        if len(old.rstrip("/").split("/")[-1]) > 70:
            risk = (risk + "," if risk else "") + "old-slug-over-70"
        out_rows.append({"id": r.get("id") or "", "old_url": old, "new_url": new, "rule_applied": rule, "risk": risk})

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "old_url", "new_url", "rule_applied", "risk"])
        w.writeheader()
        w.writerows(out_rows)

    collisions = [s for s, n in Counter(x["new_url"] for x in out_rows).items() if n > 1]
    summary = Path(args.summary)
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(
        f"# Permalink plan summary\n\n- posts: {len(out_rows)}\n"
        f"- by rule: {dict(by_rule)}\n"
        f"- new_url collisions: {len(collisions)}\n"
        f"- posts whose old URL contains an encoded rupee sign: {sum(1 for x in out_rows if x['risk'])}\n",
        encoding="utf-8",
    )
    print(f"[PLAN] {len(out_rows)} posts -> {args.out} | rules: {dict(by_rule)} | collisions: {len(collisions)}")
    print(f"[PLAN] summary -> {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
