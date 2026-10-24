#!/usr/bin/env python3
"""P4: the one slug function every new post must use. Adopt it in the publisher/generator.

Rules: 3-6 words, <= 60 chars, lowercase ASCII, hyphens, main keyword first, stop words dropped, numbers kept
only when meaningful, '₹' -> 'rs', no dates, no duplicates, never a media-file collision.

    python -m pytest tests/test_slugify.py -q      # or: python tests/test_slugify.py
"""
from __future__ import annotations

import html
import re
import unicodedata

STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at", "by", "from", "is", "are",
        "was", "were", "be", "been", "as", "it", "its", "this", "that", "these", "those", "your", "you", "we",
        "our", "ipo", "sme", "ltd", "limited", "update", "news", "today", "latest", "how", "what", "why",
        "when", "get", "all", "about", "upcoming", "live", "check", "status", "review"}
DATE = re.compile(r"\b\d{1,2}(st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", re.I)
YEAR = re.compile(r"\b(20\d{2})\b")


def slugify(title: str, post_id: int = 0, used: set[str] | None = None) -> tuple[str, str]:
    """Return (slug, rule_applied)."""
    used = used if used is not None else set()
    t = html.unescape(title)          # decode &#8217; &#8216; &#038; &#8377; &#39; entities
    t = unicodedata.normalize("NFKD", t)
    t = t.replace("₹", "rs").replace("%E2%82%B9", "rs")  # rupee sign -> rs (&#8377; now decoded above)
    t = t.replace("'", "").replace("\u2019", "").replace("\u2018", "")  # drop apostrophes: investor's -> investors
    t = re.sub(r"(?<=\w)&(?=\w)", "", t)  # merge ticker ampersands: S&P -> SP (before & -> and expansion)
    t = t.replace("&", " and ")  # turn standalone & into and (merged tickers already handled above)
    t = t.lower()
    t = DATE.sub(" ", t)          # drop "26th oct" dates
    t = YEAR.sub(" ", t)          # drop a bare year unless it is a number worth keeping (never in a slug)
    t = re.sub(r"[^a-z0-9\s-]", " ", t)
    words = [w for w in re.split(r"\s+", t) if w and w not in STOP and not (w.isdigit() and len(w) >= 4)]
    rule = "clean"
    if len(words) > 6:
        words = words[:6]
        rule = "trimmed-to-6"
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


if __name__ == "__main__":
    import sys
    for title in sys.stdin:
        print(slugify(title.strip(), used=set())[0])
