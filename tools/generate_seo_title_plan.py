#!/usr/bin/env python3
"""
tools/generate_seo_title_plan.py

Generates data/seo_title_plan.csv as a DRY RUN title optimization plan
for existing posts, enforcing:
  1. Entity first
  2. Title length <= 60 characters
  3. Clean punctuation and decoded entities
"""

import csv
import html
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_FILE = BASE_DIR / "data" / "all_wp_posts_cache.json"
OUTPUT_CSV = BASE_DIR / "data" / "seo_title_plan.csv"


def clean_title(title: str) -> str:
    t = html.unescape(title)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def shorten_title_to_60(title: str) -> str:
    t = clean_title(title)
    if len(t) <= 60:
        return t

    # Pattern: "Why <Entity> Shares Are Surging: <Reason>" -> "<Entity> Shares Surge: <Reason>"
    m_why = re.match(
        r"^(?:Why\s+)(.+?)\s+(?:Shares\s+(?:Are\s+)?(?:Surging|Falling|In\s+Focus|Drop|Slip|Moving))(?::|\s*[-–—]\s*)(.*)$",
        t,
        re.I,
    )
    if m_why:
        entity, reason = m_why.group(1).strip(), m_why.group(2).strip()
        t = f"{entity}: {reason}"
        if len(t) <= 60:
            return t

    # Pattern: "<Company> IPO Opens <Date>: Price Band Set At Rs X-Y..."
    m_ipo_open = re.match(
        r"^(.+?)\s+IPO\s+(?:Opens|Issue)\s+([^:]+?)(?::|\s*[-–—]\s*)(.*)$", t, re.I
    )
    if m_ipo_open:
        entity, dates, details = (
            m_ipo_open.group(1).strip(),
            m_ipo_open.group(2).strip(),
            m_ipo_open.group(3).strip(),
        )
        t = f"{entity} IPO: {details}"
        if len(t) <= 60:
            return t

    # If title has a colon separator: "Entity: Subtitle"
    if ":" in t:
        head, tail = t.split(":", 1)
        head = head.strip()
        tail = tail.strip()
        # Truncate tail at word boundary to fit <= 60 chars
        available = 60 - len(head) - 2
        if available >= 15:
            # Shorten tail
            words = tail.split()
            cur = ""
            for w in words:
                nxt = f"{cur} {w}".strip() if cur else w
                if len(nxt) <= available:
                    cur = nxt
                else:
                    break
            cur = re.sub(r"[,;:\-–—&]+\s*$", "", cur).strip()
            if cur:
                cand = f"{head}: {cur}"
                if len(cand) <= 60:
                    return cand

    # If title has an em-dash or hyphen separator
    dash_m = re.split(r"\s*[-–—]\s*", t, maxsplit=1)
    if len(dash_m) == 2:
        head, tail = dash_m[0].strip(), dash_m[1].strip()
        available = 60 - len(head) - 3
        if available >= 15:
            words = tail.split()
            cur = ""
            for w in words:
                nxt = f"{cur} {w}".strip() if cur else w
                if len(nxt) <= available:
                    cur = nxt
                else:
                    break
            cur = re.sub(r"[,;:\-–—&]+\s*$", "", cur).strip()
            if cur:
                cand = f"{head} - {cur}"
                if len(cand) <= 60:
                    return cand

    # Fallback: Truncate at last word boundary before 60 chars
    words = t.split()
    cur = ""
    for w in words:
        nxt = f"{cur} {w}".strip() if cur else w
        if len(nxt) <= 60:
            cur = nxt
        else:
            break
    cur = re.sub(r"[,;:\-–—&]+\s*$", "", cur).strip()
    return cur if cur else t[:60]


def main():
    if not CACHE_FILE.exists():
        raise FileNotFoundError(f"Cache file not found: {CACHE_FILE}")

    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        posts = json.load(f)

    rows = []
    over_60_before = 0
    over_60_after = 0

    for p in posts:
        pid = p.get("id")
        old_title = clean_title(p.get("title", {}).get("rendered", ""))
        new_title = shorten_title_to_60(old_title)

        if len(old_title) > 60:
            over_60_before += 1
        if len(new_title) > 60:
            over_60_after += 1

        rows.append(
            {
                "post_id": pid,
                "old": old_title,
                "new": new_title,
            }
        )

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["post_id", "old", "new"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {OUTPUT_CSV}")
    print(f"Total posts processed: {len(rows)}")
    print(f"Titles > 60 chars before: {over_60_before}")
    print(f"Titles > 60 chars after: {over_60_after}")
    assert over_60_after == 0, f"Found {over_60_after} titles still > 60 chars!"


if __name__ == "__main__":
    main()
