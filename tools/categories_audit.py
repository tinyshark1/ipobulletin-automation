#!/usr/bin/env python3
"""Part 8 (N7): category audit. Dry-run only - it produces a CSV and a plan; nothing is applied here.

Rules, fixed:
  - every published post carries one primary category, and "Market Analysis" is the badge for market-news posts;
  - IPO Guides is only for how-to guides (its hero pill on the homepage must not appear for news);
  - a post may not be filed under both IPO News and Market Analysis when the content is one thing.

Reads the public REST index, so it needs no credentials and changes nothing.

    python tools/categories_audit.py --out n7/categories_audit.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.request
from pathlib import Path

BASE = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=100&page={page}&_fields=id,link,title,categories"
UA = {"User-Agent": "IPO-Bulletin-Categories/1.0"}

GUIDE_HINTS = re.compile(r"\b(how to|guide|step|apply|allotment status|check)\b", re.I)


def categories_map() -> dict[int, str]:
    req = urllib.request.Request("https://ipobulletin.com/wp-json/wp/v2/categories?per_page=100", headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return {c["id"]: c["slug"] for c in json.loads(r.read().decode())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="n7/categories_audit.csv")
    args = ap.parse_args(argv)

    cats = categories_map()
    rows: list[dict] = []
    page = 1
    while page <= 15:
        try:
            req = urllib.request.Request(BASE.format(page=page), headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                posts = json.loads(r.read().decode())
        except Exception as e:
            print(f"[CATEGORIES] page {page}: {type(e).__name__} - stopping")
            break
        if not posts:
            break
        for p in posts:
            title = p.get("title", {}).get("rendered", "")
            slugs = [cats.get(c) for c in p.get("categories", []) if c in cats]
            verdict = "ok"
            if "market-analysis" in slugs and "ipo-news" in slugs:
                verdict = "dup-market-news"
            elif GUIDE_HINTS.search(title) and "ipo-guides" not in slugs:
                verdict = "guide-misfiled"
            elif not slugs:
                verdict = "uncategorised"
            rows.append({"id": p["id"], "title": title, "categories": "|".join(slugs), "verdict": verdict})
        page += 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "title", "categories", "verdict"])
        w.writeheader()
        w.writerows(rows)

    bad = [r for r in rows if r["verdict"] != "ok"]
    print(f"[CATEGORIES] {len(rows)} posts, {len(bad)} need attention -> {out}")
    for r in bad[:20]:
        print(f"  {r['verdict']:<18} #{r['id']} {r['title'][:70]}")
    print("[CATEGORIES] dry run only - Raj runs the apply step later; nothing changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
