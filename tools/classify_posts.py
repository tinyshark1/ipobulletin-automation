#!/usr/bin/env python3
"""A1: Classify all live WordPress posts into the N19 URL v2 structure.

For each of the 1,326 live posts (fetched via REST):
1. Exact match of hub term names and listed-company names in the title.
2. Pinned model gemini-3.5-flash-lite only for the rest, returning company + type + confidence 0-1.

Confidence under 0.8 or no company -> /news/.
Output: n19/post_classification.csv
Columns: post_id, old_url, company, stock_slug, type, new_url, confidence, rule

    python tools/classify_posts.py
    python tools/classify_posts.py --limit 50   # dry-run on first 50
    python tools/classify_posts.py --no-model   # skip Gemini, keyword-only
"""
from __future__ import annotations

import csv
import html
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

BASE = "https://ipobulletin.com"
UA = {"User-Agent": "IPO-Bulletin-N19-Classifier/1.0"}
POSTS_PER_PAGE = 100

# --- N19 post types (Part A URL table) ---
TYPES = ("gmp", "subscription-status", "allotment-status", "listing",
         "review", "guide", "news")

TYPE_KEYWORDS = [
    ("gmp",            ["gmp", "grey market premium", "gmp "]),
    ("subscription-status", ["subscription", "subscribed", "subscriber", "oversubscription", "undersubscription", "bid"]),
    ("allotment-status", ["allotment", "allot", "lottery", "basis", "allot"]),
    ("listing",        ["listing", "debut", "debuted", "listed", "stock starts", "trading", "listing day", "unlisted"]),
    ("review",         ["review", "analysis", "valuation", "financial", "earnings", "results", "profit", "loss", "performance", "forecast", "outlook", "target price", "peer", "pe ratio"]),
    ("guide",          ["how to", "how-to", "guide", "explained", "what is", "what's", "understanding", "basics", "step by step", "learn", "demystify", "complete guide", "beginner", "101"]),
]

# --- Hub term loading ---
def fetch_rest(url: str, params: str = "") -> list:
    """Fetch a page from the REST API."""
    full = f"{url}{params}"
    req = urllib.request.Request(full, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_all_posts() -> list[dict]:
    """Fetch all published posts from the REST API, paginated.

    Falls back to data/all_wp_posts_cache.json if the REST API is slow or unreachable.
    """
    # Try the cached version first (fast)
    cache_path = Path("data/all_wp_posts_cache.json")
    if cache_path.exists():
        cache = json.loads(cache_path.read_text())
        if isinstance(cache, list) and len(cache) > 1000:
            print(f"[A1] Using cached post data ({len(cache)} posts from {cache_path})")
            return cache

    # REST fallback
    posts = []
    page = 1
    while True:
        try:
            data = fetch_rest(f"{BASE}/wp-json/wp/v2/posts",
                              f"?per_page={POSTS_PER_PAGE}&page={page}&status=publish&_fields=id,link,title,slug,date,categories")
        except urllib.error.HTTPError as e:
            if e.code == 400:  # no more pages
                break
            raise
        if not data:
            break
        posts.extend(data)
        page += 1
    return posts


def fetch_all_terms() -> dict:
    """Fetch all hub terms from REST: ipos, stocks, indices."""
    result = {"ipos": [], "stocks": [], "indices": []}
    for tax, key in [("ipos", "ipos"), ("stocks", "stocks"), ("indices", "indices")]:
        page = 1
        while True:
            try:
                data = fetch_rest(f"{BASE}/wp-json/wp/v2/{tax}",
                                  f"?per_page={POSTS_PER_PAGE}&page={page}&_fields=id,slug,name,link")
            except urllib.error.HTTPError:
                break
            if not data:
                break
            result[key].extend(data)
            page += 1
    return result


def load_listed_companies() -> list[dict]:
    """Load company names from cached data."""
    companies = []
    # entity_map.json
    try:
        em = json.load(open("data/entity_map.json"))
        for stock in em.get("stocks", {}).values():
            companies.append({"name": stock.get("name", ""), "symbol": stock.get("nse_symbol", ""), "slug": stock.get("isin", "").lower()})
    except Exception:
        pass
    # listed_register.json
    try:
        lr = json.load(open("data/listed_register.json"))
        for c in lr.get("companies", []):
            companies.append({"name": c.get("name", ""), "symbol": c.get("symbol", ""), "slug": c.get("symbol", "").lower()})
    except Exception:
        pass
    return companies


def build_company_index(terms: dict, listed: list[dict]) -> list[dict]:
    """Build a list of company name -> slug entries from hub terms and listed companies.

    Each entry: { 'name': display_name, 'slug': hub_slug, 'aliases': [lowercase variants] }
    """
    # Common English words and market terms that are too generic as aliases
    COMMON_WORDS = {"indian", "india", "market", "stock", "share", "price",
                    "nse", "bse", "ipo", "sme", "ltd", "limited", "inc", "co"}

    entries = []

    # From IPO terms: the slug is the hub slug, name is the display name
    for t in terms["ipos"]:
        slug = t["slug"]
        name = t["name"]
        # Strip common suffixes for alias matching
        aliases = [name.lower()]
        stripped = re.sub(r"\s+IPO$", "", name, flags=re.I)
        if stripped.lower() not in COMMON_WORDS:
            aliases.append(stripped.lower())
        stripped2 = re.sub(r"\s+(?:IPO|Limited|Ltd)$", "", name, flags=re.I)
        if stripped2.lower() not in COMMON_WORDS:
            aliases.append(stripped2.lower())
        entries.append({"name": name, "slug": slug, "aliases": list(set(aliases)), "type": "ipo"})

    # From stock terms
    for t in terms["stocks"]:
        slug = t["slug"]
        name = t["name"]
        aliases = [name.lower(), slug.lower()]
        entries.append({"name": name, "slug": slug, "aliases": aliases, "type": "stock"})

    # From index terms
    for t in terms["indices"]:
        slug = t["slug"]
        name = t["name"]
        aliases = [name.lower(), slug.lower()]
        entries.append({"name": name, "slug": slug, "aliases": aliases, "type": "index"})

    # From listed companies (only if not already covered by hub terms)
    existing_slugs = {e["slug"] for e in entries}
    # Common abbreviation mappings
    ABBREV_MAP = {
        "technologies": "tech", "technology": "tech", "corporation": "corp",
        "enterprises": "ent", "investments": "inv", "financial": "fin",
        "holdings": "holding", "industries": "ind", "limited": "ltd",
    }
    for c in listed:
        name = c.get("name", "")
        if not name:
            continue
        symbol = c.get("symbol", "")
        slug = symbol.lower() if symbol else name.lower().replace(" ", "-")
        if slug in existing_slugs:
            continue
        aliases = [name.lower()]
        short = re.sub(r"\s+(?:Limited|Ltd|Limited\.)$", "", name, flags=re.I)
        aliases.append(short.lower())
        if symbol:
            aliases.append(symbol.lower())
        # Add abbreviation variants (e.g., "KPIT Technol... → "KPIT Tech")
        for old, new in ABBREV_MAP.items():
            if old in short.lower():
                abbrev = short.lower().replace(old, new)
                if abbrev not in aliases:
                    aliases.append(abbrev)
        # Add first 1-2 words of the stripped name as word-boundary aliases
        # (e.g., "kpit technologies" → also match "kpit" standalone, but only if ≥4 chars)
        words = short.lower().split()
        if len(words) >= 1 and len(words[0]) >= 4:
            first_word = words[0]
            if first_word not in COMMON_WORDS:
                aliases.append(first_word)
        if len(words) >= 2 and len(words[0]) >= 3 and len(words[1]) >= 3:
            two_words = f"{words[0]} {words[1]}"
            if two_words not in COMMON_WORDS:
                aliases.append(two_words)
        entries.append({"name": name, "slug": slug, "aliases": list(set(aliases)), "type": "listed"})
        existing_slugs.add(slug)

    return entries


# --- Title classification ---
def classify_type(title: str) -> str:
    """Classify post type from title keywords. Returns one of TYPES."""
    t = title.lower()
    # Order matters: more specific first
    for ptype, keywords in TYPE_KEYWORDS:
        for kw in keywords:
            if kw in t:
                return ptype
    return "news"


def build_company_regex(companies: list[dict]) -> re.Pattern:
    """Build a single compiled regex that matches all company aliases at once.

    Returns a pattern whose match groups tell us which alias matched.
    Much faster than iterating companies per title.
    """
    aliases = []
    alias_to_company = {}
    for entry in companies:
        for alias in entry["aliases"]:
            if len(alias) < 3:
                continue
            escaped = re.escape(alias)
            aliases.append(escaped)
            # Map each alias (escaped form) to the entry
            alias_to_company[escaped] = entry

    if not aliases:
        return None, {}

    # Sort by length descending so longer names match first (most specific)
    aliases.sort(key=len, reverse=True)
    pattern = re.compile(r'\b(' + '|'.join(aliases) + r')\b', re.I)
    return pattern, alias_to_company


def find_company_in_title(title: str, regex: re.Pattern, alias_map: dict) -> tuple[str | None, float]:
    """Match company aliases in title using a prebuilt regex.

    Returns (company_name, confidence) or (None, 0.0).
    Prefers the longest match (most specific).
    """
    if regex is None:
        return None, 0.0

    matches = regex.finditer(title)
    best = None
    best_conf = 0.0
    best_len = 0

    for m in matches:
        # The alias_map is keyed by re.escape(alias_lower), so lowercase the match
        matched_lower = m.group(1).lower()
        entry = alias_map.get(re.escape(matched_lower), None)
        if entry is None:
            continue

        conf = 0.95
        if len(matched_lower) > best_len:
            best = entry["name"]
            best_conf = conf
            best_len = len(matched_lower)

    return best, best_conf


# --- Model classification fallback (uses Anthropic Claude) ---
def classify_batch_gemini(titles: list[str], companies: list[dict], model: str = None) -> list[dict]:
    """Use Anthropic Claude to classify a batch of titles that exact-match missed.

    Returns list of {company, type, confidence} dicts.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    try:
        from config import ANTHROPIC_API_KEY, MODELS
    except ImportError:
        ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
        MODELS = {"classification_fallback": "claude-3-5-sonnet-20241022"}

    if model is None:
        model = MODELS.get("classification_fallback", "claude-3-5-sonnet-20241022")

    if not ANTHROPIC_API_KEY:
        print("[CLASSIFY] ANTHROPIC_API_KEY not set — skipping model classification")
        return [{"company": None, "type": "news", "confidence": 0.0} for _ in titles]

    # Build a compact company alias list (top 300 by relevance)
    company_names = list(set(e["name"] for e in companies[:300]))

    prompt = (
        "You are classifying IPO Bulletin blog post titles into company + type + confidence.\n"
        "For each title, identify the PRIMARY company and classify the post type.\n\n"
        "Types: gmp, subscription-status, allotment-status, listing, review, guide, news.\n"
        "If no single company is clearly the primary subject, return company=null and type=news.\n"
        "Confidence: 0.0 to 1.0 (0.8 is the cutoff; below 0.8 goes to /news/).\n\n"
        f"Company names to match (partial/substring): {', '.join(company_names[:150])}\n\n"
        "Return ONLY valid JSON, no markdown:\n"
        '{"results": [{"title": "...", "company": "...", "type": "...", "confidence": 0.x}, ...]}'
    )

    titles_json = json.dumps([{"title": t} for t in titles], indent=2)
    full_prompt = prompt + "\n\nClassify these titles:\n" + titles_json

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        resp = client.messages.create(
            model=model,
            max_tokens=8192,
            messages=[{
                "role": "user",
                "content": full_prompt,
            }],
        )
        text = resp.content[0].text.strip()
        # Strip code fences if present
        if text.startswith("```"):
            text = re.sub(r'^```(?:json)?\s*', "", text)
        if text.endswith("```"):
            text = re.sub(r'\s*```$', "", text)
        data = json.loads(text, strict=False)
        results = data.get("results", [])
        # Pad if short
        while len(results) < len(titles):
            results.append({"company": None, "type": "news", "confidence": 0.0})
        return results[:len(titles)]
    except Exception as e:
        print(f"[CLASSIFY] Claude error: {e}")
        return [{"company": None, "type": "news", "confidence": 0.0} for _ in titles]


# --- Main ---
def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="A1: Classify all live posts for N19 URL v2")
    ap.add_argument("--limit", type=int, default=0, help="Limit to first N posts (0 = all)")
    ap.add_argument("--no-model", action="store_true", help="Skip Gemini, keyword-only classification")
    ap.add_argument("--out", default="n19/post_classification.csv")
    args = ap.parse_args(argv)

    # Load hub terms (cached or fetch)
    cache = Path("n19/hub_terms.json")
    if cache.exists():
        terms = json.loads(cache.read_text())
        # Re-fetch if stale (more than 1 day old)
        import time
        age = time.time() - cache.stat().st_mtime
        if age > 86400:
            print(f"[A1] Cache is {age:.0f}s old, re-fetching...")
            terms = fetch_all_terms()
            cache.write_text(json.dumps(terms, indent=2))
    else:
        print("[A1] Fetching hub terms from REST...")
        terms = fetch_all_terms()
        cache.write_text(json.dumps(terms, indent=2))

    print(f"[A1] Hub terms: {len(terms['ipos'])} IPOs, {len(terms['stocks'])} stocks, {len(terms['indices'])} indices")

    # Load listed companies
    listed = load_listed_companies()
    companies = build_company_index(terms, listed)
    print(f"[A1] Company index: {len(companies)} entries (incl. {len(listed)} listed companies)")

    # Build optimized regex for fast matching
    co_regex, alias_map = build_company_regex(companies)
    print(f"[A1] Regex index built with {len(alias_map)} aliases")

    # Fetch posts
    print("[A1] Fetching live posts...")
    posts = fetch_all_posts()
    if args.limit:
        posts = posts[:args.limit]
    print(f"[A1] {len(posts)} posts fetched")

    # Pre-compute company names for model fallback
    unmatched = []
    rows = []
    type_counts = Counter()
    company_counts = Counter()
    model_batch = []
    used_new_urls = set()  # Track for collision resolution

    for p in posts:
        title = p.get("title", {})
        if isinstance(title, dict):
            title = title.get("rendered", "")
        title = html.unescape(title)
        post_id = p.get("id", 0)
        old_url = p.get("link", "")

        # Step 1: exact match
        company, confidence = find_company_in_title(title, co_regex, alias_map)
        rule = "exact-match"
        if company is None:
            unmatched.append((post_id, old_url, title))
            model_batch.append((post_id, old_url, title))
        else:
            ptype = classify_type(title)
            company_counts[company] += 1
            type_counts[ptype] += 1

            # Build new URL (with collision resolution)
            slug, new_url = build_new_url(company, title, ptype, companies, used_new_urls)
            used_new_urls.add(new_url)
            rows.append({
                "post_id": post_id,
                "old_url": old_url,
                "company": company,
                "stock_slug": slug,
                "type": ptype,
                "new_url": new_url,
                "confidence": f"{confidence:.2f}",
                "rule": rule,
            })

    # Step 2: Gemini for unmatched (batch in groups of 10)
    if unmatched and not args.no_model:
        model = MODELS.get("classification_fallback", "claude-3-5-sonnet-20241022")
        print(f"[A1] {len(unmatched)} unmatched — calling Claude {model} in batches of 10...")
        all_results = []
        batch_size = 10
        for i in range(0, len(model_batch), batch_size):
            batch = model_batch[i:i + batch_size]
            batch_titles = [t for _, _, t in batch]
            print(f"[A1]   Batch {i // batch_size + 1}/{(len(model_batch) + batch_size - 1) // batch_size} ({len(batch)} titles)...")
            res = classify_batch_gemini(batch_titles, companies, model)
            all_results.extend(res)

        for (pid, old_url, title), res in zip(model_batch, all_results):
            company = res.get("company")
            ptype = res.get("type", "news")
            confidence = res.get("confidence", 0.0)

            if company and confidence >= 0.8:
                rule = "claude-3-5-sonnet-20241022"
                company_counts[company] += 1
                type_counts[ptype] += 1
                slug, new_url = build_new_url(company, title, ptype, companies, used_new_urls)
                used_new_urls.add(new_url)
                rows.append({
                    "post_id": pid,
                    "old_url": old_url,
                    "company": company,
                    "stock_slug": slug,
                    "type": ptype,
                    "new_url": new_url,
                    "confidence": f"{confidence:.2f}",
                    "rule": rule,
                })
            else:
                rule = "no-company-goes-news"
                type_counts["news"] += 1
                slug, _ = slugify_simple(title, post_id, set())
                rows.append({
                    "post_id": pid,
                    "old_url": old_url,
                    "company": "",
                    "stock_slug": "",
                    "type": "news",
                    "new_url": f"{BASE}/news/{slug}/",
                    "confidence": f"{confidence:.2f}" if confidence else "0.00",
                    "rule": rule,
                })
    elif unmatched:
        print(f"[A1] {len(unmatched)} unmatched — keyword-only (no-model mode)")
        for pid, old_url, title in unmatched:
            ptype = classify_type(title)
            type_counts[ptype] += 1
            slug, _ = slugify_simple(title, pid, used_new_urls)
            new_url = f"{BASE}/news/{slug}/"
            suffix = 2
            while new_url in used_new_urls:
                new_url = f"{BASE}/news/{slug}-{suffix}/"
                suffix += 1
            used_new_urls.add(new_url)
            rows.append({
                "post_id": pid,
                "old_url": old_url,
                "company": "",
                "stock_slug": "",
                "type": "news",
                "new_url": new_url,
                "confidence": "0.95",
                "rule": "keyword-only",
            })

    # Write CSV
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["post_id", "old_url", "company", "stock_slug", "type", "new_url", "confidence", "rule"]
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # Print counts by bucket
    exact = len(rows) - len(unmatched)
    model_classified = len([r for r in rows if r["rule"] not in ("exact-match", "keyword-only", "no-company-goes-news")])
    keyword_only = len([r for r in rows if r["rule"] == "keyword-only"])
    no_company = len([r for r in rows if r["rule"] == "no-company-goes-news"])
    print(f"\n[A1] Results — {len(rows)} posts classified")
    print(f"[A1] Exact matches: {exact} | Model classified: {model_classified} | Keyword-only news: {keyword_only} | No-company news: {no_company}")
    print(f"\n[A1] Counts by type:")
    for t in TYPES:
        print(f"    {t:25s} {type_counts.get(t, 0):4d}")
    print(f"\n[A1] Top 10 companies:")
    for name, cnt in company_counts.most_common(10):
        print(f"    {name:40s} {cnt:4d}")

    # 25 random rows
    import random
    sample = random.sample(rows, min(25, len(rows)))
    print(f"\n[A1] 25 sample rows:")
    for r in sample:
        print(f"    id={r['post_id']} type={r['type']} conf={r['confidence']} rule={r['rule']}")
        print(f"      old: {r['old_url'][:80]}")
        print(f"      new: {r['new_url'][:80]}")

    print(f"\n[A1] Output written to {out}")
    return 0


def build_new_url(company: str, title: str, ptype: str, companies: list[dict], used_urls: set[str] = None) -> tuple:
    """Build the new URL path for a classified post.

    Returns (slug, full_url) or ("", "") if company not found.
    - IPO:   /ipo/<company>/<type>/
    - Stock: /stocks/<company>/<post-slug>/
    - Index: /index/<company>/<post-slug>/
    Collision resolution: if the URL is already used, append -2, -3, etc.
    """
    if used_urls is None:
        used_urls = set()
    for entry in companies:
        if entry["name"] == company:
            slug = entry["slug"]
            ctype = entry["type"]
            if ctype == "ipo":
                base = f"{BASE}/ipo/{slug}/{ptype}/"
                new_url = base
                suffix = 2
                while new_url in used_urls:
                    new_url = f"{BASE}/ipo/{slug}/{ptype}-{suffix}/"
                    suffix += 1
                return (slug, new_url)
            elif ctype in ("stock", "listed"):
                post_slug, _ = slugify_simple(title, 0, used_urls)
                base = f"{BASE}/stocks/{slug}/{post_slug}/"
                new_url = base
                suffix = 2
                while new_url in used_urls:
                    new_url = f"{BASE}/stocks/{slug}/{post_slug}-{suffix}/"
                    suffix += 1
                return (slug, new_url)
            elif ctype == "index":
                post_slug, _ = slugify_simple(title, 0, used_urls)
                base = f"{BASE}/index/{slug}/{post_slug}/"
                new_url = base
                suffix = 2
                while new_url in used_urls:
                    new_url = f"{BASE}/index/{slug}/{post_slug}-{suffix}/"
                    suffix += 1
                return (slug, new_url)
    return ("", "")


def slugify_simple(title: str, post_id: int, used: set[str]) -> tuple[str, str]:
    """Simple slug from title — reuse tools/slugify.py if available."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from slugify import slugify
        return slugify(title, post_id, used)
    except Exception:
        t = html.unescape(title).lower()
        t = re.sub(r"[^\w\s-]", "", t)
        words = [w for w in t.split() if w]
        slug = "-".join(words)[:60].rstrip("-")
        return slug, "fallback"


# Import MODELS from config at module level for the fallback path
try:
    from config import MODELS
except Exception:
    MODELS = {"classification": "gemini-3.5-flash-lite"}


if __name__ == "__main__":
    raise SystemExit(main())
