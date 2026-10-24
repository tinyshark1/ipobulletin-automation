#!/usr/bin/env python3
"""B3: SEO Backfill — infer missing AIOSEO title/description/meta values.

The site uses AIOSEO, NOT Yoast.  AIOSEO's filters `aioseo_title` and
`aioseo_description` (registered in wp-plugin/ipob-permalinks/ipob-permalinks.php,
section A) supply inferred values at runtime when the human has not set
a custom title or description.  This script generates the CSV that human
reviewers use to audit what would be supplied.

Reads:  n19/post_classification.csv
        n19/seo_scores.csv   (from B1, optional — targets < 80)
Writes: content/seo_backfill.csv   (human review)
        content/aioseo_inferred_map.json  (post_id => {title, description, keyword})

3.1  No Yoast writes. No SQL.  AIOSEO uses WP filters, not wp_postmeta rows.
3.2  The fallback is the filter in ipob-permalinks.php — this script only
     reports what the filter would produce.
3.3  Title: keyphrase first, < 60 chars (~580 px), no site-name padding.
     Description: 120-155 chars, contains keyphrase.
     Keyphrase: 2-4 words from company + type.

    python tools/seo_backfill.py             # backfill all
    python tools/seo_backfill.py --dry-run   # print first 10, no files
    python tools/seo_backfill.py --limit 50  # just 50 posts
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
SEO_CSV = BASE_DIR / "n19" / "seo_scores.csv"
OUT_CSV = BASE_DIR / "content" / "seo_backfill.csv"
OUT_JSON = BASE_DIR / "content" / "aioseo_inferred_map.json"

SUFFIX_STRIP = re.compile(r'\s+(Limited|Ltd|LLP|Inc|Corp|Corporation)\.?$', re.I)

# 3.3: keyphrase first, < 60 chars, no site-name padding
TITLE_TEMPLATES = {
    "gmp":                 "{co}: Grey Market Premium Today & Listing Day",
    "subscription-status": "{co}: IPO Subscription Status & Allotment",
    "allotment-status":     "{co}: IPO Allotment Status & Basis",
    "listing":              "{co}: IPO Listing Day Results & Debut",
    "review":               "{co}: Financial Results Review",
    "guide":                "{co}: Complete {kw} Guide",
    "news":                 "{kw} Latest Market News",
}

DESC_TEMPLATES = {
    "gmp":                 "{co} Grey Market Premium (GMP) today before listing. Check subscription, allotment chances, and expected listing gains.",
    "subscription-status": "Check {co} IPO subscription status, retail/QIB/NII shares, and allotment chances. Live updates on {co} subscription numbers.",
    "allotment-status":    "{co} IPO allotment status released. Check your application via demat account, PAN, and lot allocation. Basis details.",
    "listing":             "{co} IPO listing on NSE. Check opening price, listing gains, and trading debut performance. Listing day results.",
    "review":              "{co} financial results review. Detailed analysis of revenue, profit, margin, and outlook for the latest quarter.",
    "guide":               "Complete guide to {kw} for {co}. Step-by-step explanation of {kw}, how it works, and key things to know for investors.",
    "news":                "Latest {kw} news and market updates from IPO Bulletin. Breaking news, analysis, and insights.",
}


def strip_suffix(co: str) -> str:
    return SUFFIX_STRIP.sub("", co or "").strip()


def infer_meta(company: str, ptype: str, old_url: str, stock_slug: str) -> tuple:
    """Return (title, description, keyword).  Max 60 chars title, 155 desc."""
    co_short = strip_suffix(company) if company else ""
    sym = stock_slug or ""
    kw = co_short if company else (ptype if ptype != "news" else "IPO market")

    title_tpl = TITLE_TEMPLATES.get(ptype, "{co} {kw}")
    desc_tpl = DESC_TEMPLATES.get(ptype, "Latest {kw} news and updates.")

    title = title_tpl.format(co=co_short or "", sym=sym, kw=kw)
    desc = desc_tpl.format(co=co_short or "", sym=sym, kw=kw)

    if len(title) > 60:
        title = title[:57] + "..."
    if len(desc) > 155:
        desc = desc[:152] + "..."
    return title, desc, kw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="B3: SEO Backfill (AIOSEO)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-fetch", action="store_true", help="Backfill ALL posts regardless of score")
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[:args.limit]

    backfill_targets = set()
    if not args.no_fetch and SEO_CSV.exists():
        with open(SEO_CSV, "r", encoding="utf-8") as f:
            for srow in csv.DictReader(f):
                if int(srow["score"]) < 80:
                    backfill_targets.add(srow["post_id"])

    print(f"[B3] {len(rows)} posts, {len(backfill_targets)} below 80 score")

    results = []
    for row in rows:
        pid       = row["post_id"]
        company   = row.get("company", "")
        ptype     = row.get("type", "news")
        old_url   = row.get("old_url", "")
        stock_slug = row.get("stock_slug", "")
        title, desc, kw = infer_meta(company, ptype, old_url, stock_slug)

        needs = False
        if args.no_fetch or args.dry_run:
            needs = True
        elif pid in backfill_targets:
            needs = True

        if needs:
            results.append({
                "post_id": pid,
                "company": company,
                "type": ptype,
                "old_url": old_url,
                "new_url": row["new_url"],
                "inferred_title": title,
                "inferred_desc": desc,
                "keyword": kw,
            })

    if args.dry_run:
        print(f"[B3] DRY RUN — {len(results)} posts would be backfilled")
        for r in results[:10]:
            print(f"  {r['post_id']}: title='{r['inferred_title'][:50]}' desc='{r['inferred_desc'][:50]}'")
        return 0

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[
            "post_id", "company", "type", "old_url", "new_url",
            "inferred_title", "inferred_desc", "keyword",
        ])
        w.writeheader()
        w.writerows(results)
    print(f"[B3] CSV:  {OUT_CSV} ({len(results)} rows)")

    aioseo_map = {}
    for r in results:
        aioseo_map[r["post_id"]] = {
            "title": r["inferred_title"],
            "description": r["inferred_desc"],
            "keyword": r["keyword"],
        }
    OUT_JSON.write_text(json.dumps(aioseo_map, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[B3] JSON: {OUT_JSON} ({len(aioseo_map)} entries)")

    type_counts = Counter(r["type"] for r in results)
    print(f"\n[B3] Backfill summary by type:")
    for t, c in sorted(type_counts.items()):
        print(f"    {t:25s} {c:4d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
