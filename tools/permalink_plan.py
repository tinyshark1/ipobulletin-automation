#!/usr/bin/env python3
"""
tools/permalink_plan.py

Generates data/permalink_plan.csv by classifying all posts in data/all_wp_posts_cache.json
into the final N39 permalink scheme:
  - /ipo/<company>/<type>/
  - /stocks/<company>/<slug>/
  - /index/<name>/<slug>/
  - /guides/<topic>/
  - /news/<slug>/

Types: gmp, subscription-status, allotment-status, listing, review, guide, news.
Collisions: newest keeps /ipo/<co>/<type>/; older get /ipo/<co>/<type>/<yyyy-mm-dd>/.
Slugs are derived from the REAL post_name (no invented slugs).
"""

import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

# Path constants
BASE_DIR = Path(__file__).resolve().parent.parent
POSTS_CACHE_FILE = BASE_DIR / "data" / "all_wp_posts_cache.json"
PLAN_CSV_FILE = BASE_DIR / "data" / "permalink_plan.csv"
ENTITY_MAP_FILE = BASE_DIR / "data" / "entity_map.json"
EXCHANGE_LINKS_FILE = BASE_DIR / "data" / "exchange_links.json"

# Known Index Slugs & Aliases
INDEX_MAP = {
    "nifty-50": ["nifty 50", "nifty50", "nifty", "gift nifty", "gift-nifty"],
    "sensex": ["sensex", "bse sensex", "s&p bse sensex"],
    "bank-nifty": ["bank nifty", "nifty bank", "banknifty"],
    "nifty-it": ["nifty it"],
    "nifty-next-50": ["nifty next 50"],
    "nifty-midcap-100": ["nifty midcap 100", "nifty midcap"],
    "nifty-smallcap-100": ["nifty smallcap 100", "nifty smallcap"],
    "nifty-auto": ["nifty auto"],
    "nifty-pharma": ["nifty pharma"],
    "nifty-fmcg": ["nifty fmcg"],
    "nifty-metal": ["nifty metal"],
    "nifty-realty": ["nifty realty"],
    "nifty-psu-bank": ["nifty psu bank"],
    "india-vix": ["india vix", "vix"],
    "bse-midcap": ["bse midcap"],
    "bse-smallcap": ["bse smallcap"],
}


def load_hub_companies():
    """Load companies from entity_map, exchange_links, and known bridge/cache sources."""
    companies = {}  # alias/name_clean -> canonical_slug
    aliases_map = {}  # canonical_slug -> set of aliases

    # 1. Load from entity_map.json if present
    if ENTITY_MAP_FILE.exists():
        try:
            em = json.loads(ENTITY_MAP_FILE.read_text(encoding="utf-8"))
            for isin, info in em.get("stocks", {}).items():
                name = info.get("name", "")
                sym = (info.get("nse_symbol") or "").lower()
                clean = clean_name(name)
                # Create slug from clean name
                slug = slugify(clean)
                if slug:
                    companies[clean] = slug
                    companies[sym] = slug
                    aliases_map.setdefault(slug, set()).add(clean)
                    if sym:
                        aliases_map[slug].add(sym)
        except Exception as e:
            print(f"Warning loading entity_map: {e}")

    # 2. Load from exchange_links.json if present
    if EXCHANGE_LINKS_FILE.exists():
        try:
            links = json.loads(EXCHANGE_LINKS_FILE.read_text(encoding="utf-8"))
            for key, val in links.items():
                name = val.get("name", "")
                clean = clean_name(name or key)
                slug = slugify(clean)
                if slug:
                    companies[clean] = slug
                    aliases_map.setdefault(slug, set()).add(clean)
        except Exception as e:
            print(f"Warning loading exchange_links: {e}")

    return companies, aliases_map


def clean_name(name: str) -> str:
    s = re.sub(r"\b(limited|ltd|pvt|private|ipo|shares|stock|corporation|inc)\b", "", name, flags=re.I)
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s)
    return " ".join(s.lower().split())


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    return re.sub(r"[\s_-]+", "-", text)


def classify_type(title: str, slug: str, category_ids: list) -> str:
    """Classify into: gmp, subscription-status, allotment-status, listing, review, guide, news."""
    text = (title + " " + slug).lower()

    # Category hints
    # 2, 29: GMP
    # 3: Subscription
    # 4, 30: Listing
    # 26: Guides
    if 26 in category_ids or "guide" in text or "how-to" in text or text.startswith("how to") or "explained" in text:
        return "guide"
    if 2 in category_ids or 29 in category_ids or re.search(r"\b(?:gmp|grey\s*market)\b", text):
        return "gmp"
    if 3 in category_ids or re.search(r"\b(?:subscription|subscribed|day\s*[1-5]\s*bidding|bidding\s*status)\b", text):
        return "subscription-status"
    if re.search(r"\b(?:allotment|allotted|allotment\s*status|basis\s*of\s*allotment)\b", text):
        return "allotment-status"
    if 4 in category_ids or 30 in category_ids or re.search(r"\b(?:listing|debut|lists|listed|listing\s*gain|post\s*listing)\b", text):
        return "listing"
    if re.search(r"\b(?:review|analysis|should\s*you\s*subscribe|subscribe\s*or\s*avoid|verdict|recommendation)\b", text):
        return "review"
    return "news"


def detect_index(title: str, slug: str) -> str:
    text = (title + " " + slug).lower()
    for idx_slug, aliases in INDEX_MAP.items():
        for alias in aliases:
            if re.search(r"\b" + re.escape(alias) + r"\b", text):
                return idx_slug
    return ""


def detect_company(title: str, slug: str, companies: dict) -> tuple:
    """Return (company_slug, confidence)"""
    text = (title + " " + slug).lower()

    # Check for direct matches in known companies
    best_match = None
    best_len = 0
    for name_clean, c_slug in companies.items():
        if len(name_clean) >= 4 and re.search(r"\b" + re.escape(name_clean) + r"\b", text):
            if len(name_clean) > best_len:
                best_match = c_slug
                best_len = len(name_clean)

    if best_match:
        return best_match, "high"

    # Pattern extraction from IPO titles: e.g. "<Company> IPO GMP...", "<Company> IPO Review"
    m = re.search(r"^([a-zA-Z0-9\s&.-]+?)\s+(?:ipo|shares|stock)\b", title, flags=re.I)
    if m:
        cand = clean_name(m.group(1))
        if cand and len(cand) >= 3 and cand not in ("why", "how", "what", "top", "upcoming"):
            return slugify(cand), "medium"

    # Extract from slug: e.g. "acme-tech-ipo-gmp"
    m_slug = re.search(r"^([a-z0-9-]+?)-(?:ipo|shares|stock)\b", slug)
    if m_slug:
        cand = m_slug.group(1)
        if len(cand) >= 3 and cand not in ("why", "how", "what", "top", "upcoming"):
            return cand, "medium"

    return "", "low"


def run_plan():
    if not POSTS_CACHE_FILE.exists():
        raise FileNotFoundError(f"Missing {POSTS_CACHE_FILE}")

    posts = json.load(open(POSTS_CACHE_FILE, encoding="utf-8"))
    companies, aliases_map = load_hub_companies()

    # Sort posts chronologically: oldest first, so newest can keep the canonical URL
    def post_date(p):
        d = p.get("date") or "2000-01-01T00:00:00"
        return d

    sorted_posts = sorted(posts, key=post_date)

    planned_rows = []
    rule_counts = {}
    collisions = []
    unmapped = []
    low_confidence = []
    url_to_post = {}

    for p in sorted_posts:
        pid = p.get("id")
        title_obj = p.get("title", {})
        title = title_obj.get("rendered", "") if isinstance(title_obj, dict) else str(title_obj)
        slug = p.get("slug", "")
        old_url = p.get("link", "")
        dt_str = p.get("date", "")[:10]  # YYYY-MM-DD
        categories = p.get("categories", [])

        # Determine type
        ptype = classify_type(title, slug, categories)

        # 1. Check if Guide
        if ptype == "guide" or 26 in categories:
            rule = "guide"
            topic = slug
            new_url = f"/guides/{topic}/"
            c_slug = ""
            conf = "high"

        # 2. Check if Index
        else:
            idx = detect_index(title, slug)
            if idx and ("nifty" in slug or "sensex" in slug or "vix" in slug):
                rule = "index"
                new_url = f"/index/{idx}/{slug}/"
                c_slug = idx
                conf = "high"

            # 3. Check if IPO Company Post
            else:
                c_slug, conf = detect_company(title, slug, companies)
                is_ipo_post = bool(c_slug) and ("ipo" in title.lower() or "ipo" in slug.lower() or ptype in ("gmp", "subscription-status", "allotment-status", "review"))
                
                if is_ipo_post and c_slug:
                    rule = "ipo"
                    # Default proposed URL without collision date
                    base_url = f"/ipo/{c_slug}/{ptype}/"
                    new_url = base_url
                elif c_slug and ("shares" in title.lower() or "stock" in title.lower() or "quarter" in title.lower() or "results" in title.lower()):
                    rule = "stock"
                    new_url = f"/stocks/{c_slug}/{slug}/"
                else:
                    rule = "news"
                    new_url = f"/news/{slug}/"
                    c_slug = c_slug or ""
                    conf = "high" if rule == "news" else conf

        if conf == "low":
            low_confidence.append((pid, title, new_url))

        planned_rows.append({
            "post_id": pid,
            "old_url": old_url,
            "base_new_url": new_url,
            "new_url": new_url,
            "company_slug": c_slug,
            "type": ptype,
            "rule": rule,
            "date": dt_str,
            "collision": "no",
            "confidence": conf,
            "title": title,
            "slug": slug,
        })

    # Collision resolution for /ipo/<co>/<type>/
    # Group by base_new_url
    url_groups = {}
    for r in planned_rows:
        if r["rule"] == "ipo":
            url_groups.setdefault(r["base_new_url"], []).append(r)

    total_collisions = 0
    for base_url, group in url_groups.items():
        if len(group) > 1:
            total_collisions += (len(group) - 1)
            # group is sorted oldest to newest because planned_rows was built from sorted_posts
            # Newest is group[-1] -> keeps base_url
            # Older ones group[:-1] -> get base_url + date/
            newest = group[-1]
            newest["collision"] = "no (newest winner)"
            for older in group[:-1]:
                d = older["date"] or "historical"
                # older get /ipo/<co>/<type>/<yyyy-mm-dd>/
                older["new_url"] = f"{base_url.rstrip('/')}/{d}/"
                older["collision"] = f"yes (dated to {d})"
                collisions.append((older["post_id"], base_url, older["new_url"]))

    # Write CSV
    with open(PLAN_CSV_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["post_id", "old_url", "new_url", "company_slug", "type", "rule", "collision", "confidence"])
        for r in planned_rows:
            writer.writerow([
                r["post_id"],
                r["old_url"],
                r["new_url"],
                r["company_slug"],
                r["type"],
                r["rule"],
                r["collision"],
                r["confidence"]
            ])

    # Write ipob_company_aliases.json
    inv_aliases = {alias: slug for slug, aliases in aliases_map.items() for alias in aliases}
    aliases_file = BASE_DIR / "data" / "ipob_company_aliases.json"
    with open(aliases_file, "w", encoding="utf-8") as f:
        json.dump(inv_aliases, f, indent=2)
    print(f"Company aliases written to: {aliases_file} ({len(inv_aliases)} aliases)")

    # Compute rule counts
    for r in planned_rows:
        rule_counts[r["rule"]] = rule_counts.get(r["rule"], 0) + 1

    # Check clash with hubs
    hub_clashes = []
    for r in planned_rows:
        u = r["new_url"]
        # Hub patterns: /ipo/<x>-ipo, /glossary/, etc.
        if re.search(r"^/ipo/[a-z0-9-]+-ipo/?$", u):
            hub_clashes.append((r["post_id"], u))

    print("==================================================")
    print("N39 PERMALINK PLAN GENERATION REPORT")
    print("==================================================")
    print(f"Total posts processed: {len(planned_rows)}")
    print(f"Counts per rule:")
    for rule, cnt in sorted(rule_counts.items()):
        print(f"  {rule:10}: {cnt} ({cnt/len(planned_rows)*100:.1f}%)")
    print(f"Total Collisions resolved: {total_collisions}")
    print(f"Hub clashes: {len(hub_clashes)}")
    print(f"Low confidence classifications: {len(low_confidence)}")
    print(f"CSV written to: {PLAN_CSV_FILE}")
    print("==================================================")

    return planned_rows, rule_counts, total_collisions, hub_clashes, low_confidence


if __name__ == "__main__":
    run_plan()
