#!/usr/bin/env python3
"""Part 7: find orphan pages - any hub, glossary term or guide with no inbound internal link.

Reads the local sitemaps and the published post/hub links that are already public, so it never needs the admin.
Output: a list of URLs with zero inbound links from our own pages, plus a summary count.

    python tools/orphans.py
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from collections import Counter
from urllib.parse import urlparse

BASE = "https://ipobulletin.com"
SITEMAPS = [
    "https://ipobulletin.com/sitemap.xml",
    "https://ipobulletin.com/ipob_ipo-sitemap.xml",
]
UA = {"User-Agent": "IPO-Bulletin-Orphans/1.0"}


def fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def locs_of(xml: str) -> list[str]:
    return re.findall(r"<loc><!\[CDATA\[([^\]]+)\]\]></loc>", xml)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=300, help="pages to crawl for outbound links")
    args = ap.parse_args(argv)

    index: list[str] = []
    for sm in SITEMAPS:
        try:
            index += locs_of(fetch(sm))
        except Exception as e:
            print(f"[ORPHANS] {sm}: {type(e).__name__}")

    candidates = [u for u in index if any(seg in u for seg in ("/ipo/", "/glossary/"))]
    links: Counter = Counter()
    crawled = 0
    for url in index[: args.max]:
        try:
            html = fetch(url)
        except Exception:
            continue
        crawled += 1
        for href in re.findall(r'href="([^"]+)"', html):
            if href.startswith("/"):
                href = BASE + href
            if BASE in href and urlparse(href).netloc.endswith("ipobulletin.com"):
                links[href.split("#")[0].rstrip("/")] += 1

    orphans = [u for u in candidates if links[u.rstrip("/")] == 0]
    print(f"[ORPHANS] crawled {crawled} pages, {len(candidates)} candidates, {len(orphans)} orphans")
    for u in orphans:
        print("  ", u)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
