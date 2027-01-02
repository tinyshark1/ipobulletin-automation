#!/usr/bin/env python3
"""
Dry-run the SEO title/meta rules against the most recent published posts.

Read-only: fetches the public WordPress REST feed once (public data only) and
runs quality.seo_element_gate on each post's title and excerpt. Nothing is
written to WordPress and no content is published.

Usage:
    python tools/eval_seo_rules.py            # last 70 posts
    python tools/eval_seo_rules.py --limit 20

Output: counts of pass / auto-repaired / blocked, plus before/after examples.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quality.seo_element_gate import (  # noqa: E402
    repair_meta_description,
    repair_title_seo,
    validate_meta_description,
    validate_title_seo,
)

SUFFIX = " - IPO Bulletin"
API = "https://ipobulletin.com/wp-json/wp/v2/posts"
UA = "IPO-Bulletin-SEO-Eval/1.0 (read-only dry run)"


def fetch_posts(limit: int) -> list[dict]:
    url = f"{API}?per_page={min(limit, 100)}&_fields=id,link,date,title,excerpt"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https host
        return json.loads(resp.read().decode("utf-8"))


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def evaluate(posts: list[dict]) -> tuple[dict, list[dict]]:
    stats = {"pass": 0, "auto_repaired": 0, "blocked": 0}
    examples: list[dict] = []

    for post in posts:
        title = clean(post.get("title", {}).get("rendered", ""))
        excerpt = clean(post.get("excerpt", {}).get("rendered", ""))
        if not title:
            continue

        title_ok, title_issues = validate_title_seo(title, site_suffix=SUFFIX)
        meta_ok, meta_issues = validate_meta_description(excerpt)

        new_title = title if title_ok else repair_title_seo(title, site_suffix=SUFFIX)
        new_meta = excerpt if meta_ok else repair_meta_description(excerpt)

        title_ok2, title_issues2 = validate_title_seo(new_title, site_suffix=SUFFIX)
        meta_ok2, meta_issues2 = validate_meta_description(new_meta)

        if title_ok and meta_ok:
            stats["pass"] += 1
            continue

        if title_ok2 and meta_ok2:
            stats["auto_repaired"] += 1
        else:
            stats["blocked"] += 1

        examples.append(
            {
                "id": post.get("id"),
                "link": post.get("link"),
                "title_before": title,
                "title_after": new_title,
                "title_len_before": len(title) + len(SUFFIX),
                "title_len_after": len(new_title) + len(SUFFIX),
                "meta_before": excerpt,
                "meta_after": new_meta,
                "meta_len_before": len(excerpt),
                "meta_len_after": len(new_meta),
                "blocked": not (title_ok2 and meta_ok2),
                "remaining": (title_issues2 + meta_issues2),
                "reasons_before": (title_issues + meta_issues),
            }
        )

    return stats, examples


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=70)
    ap.add_argument("--examples", type=int, default=5)
    args = ap.parse_args()

    posts = fetch_posts(args.limit)
    stats, examples = evaluate(posts)

    total = sum(stats.values())
    print(f"posts evaluated: {total}")
    print(f"  pass as-is      : {stats['pass']}")
    print(f"  auto-repaired   : {stats['auto_repaired']}")
    print(f"  blocked         : {stats['blocked']}")

    print("\nexamples (before -> after):")
    for ex in examples[: args.examples]:
        print(f"\n[{ex['id']}] {ex['link']}")
        print(f"  title {ex['title_len_before']:>3} -> {ex['title_len_after']:>3} chars")
        print(f"    before: {ex['title_before']}")
        print(f"    after : {ex['title_after']}")
        print(f"  meta  {ex['meta_len_before']:>3} -> {ex['meta_len_after']:>3} chars")
        if ex["blocked"]:
            print(f"    BLOCKED: {ex['remaining']}")

    # Machine-readable copy for the report.
    out = ROOT / "h-a-exchange" / "hermes-notes" / "n2_eval_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"stats": stats, "examples": examples}, indent=2), encoding="utf-8")
    print(f"\nfull JSON: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
