#!/usr/bin/env python3
"""A5: Publisher URL integration — classifies a post title at publish time
and returns the new N19 URL structure.

Usage in the publishing pipeline (content/article_generator.py):

    from tools.publisher_url import build_publish_url
    url = build_publish_url( post_title )
    # url -> 'https://ipobulletin.com/ipo/company-ipo/review/'

    python -m pytest tests/test_publisher_url.py -q
    python tools/publisher_url.py            # dry-run on 10 sample titles
"""
from __future__ import annotations
import html, json, re, sys
from pathlib import Path

BASE = "https://ipobulletin.com"
BASE_DIR = Path(__file__).resolve().parent.parent

# --- Lazy-loaded company index (reuses classify_posts logic) ---
_companies = None
_terms = None
_co_regex = None
_alias_map = None

def _load():
    global _companies, _terms, _co_regex, _alias_map
    if _companies is not None:
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from classify_posts import load_listed_companies, build_company_index, build_company_regex
    # Use cache first (fast, no network)
    cache_path = BASE_DIR / "n19" / "hub_terms.json"
    if cache_path.exists():
        _terms = json.loads(cache_path.read_text(encoding="utf-8"))
    else:
        from classify_posts import fetch_all_terms
        _terms = fetch_all_terms()
    listed = load_listed_companies()
    _companies = build_company_index(_terms, listed)
    _co_regex, _alias_map = build_company_regex(_companies)

def classify_title(title: str) -> dict:
    """Classify a single post title.

    Returns dict with keys: company, stock_slug, type, url, confidence, rule.
    For unmatched titles, company='' and url='/news/<slug>/'.
    """
    _load()
    from classify_posts import find_company_in_title, classify_type, slugify_simple, build_new_url
    title = html.unescape(title)
    company, confidence = find_company_in_title(title, _co_regex, _alias_map)
    if company:
        ptype = classify_type(title)
        slug, new_url = build_new_url(company, title, ptype, _companies)
        return {
            "company": company,
            "stock_slug": slug,
            "type": ptype,
            "url": new_url,
            "confidence": confidence,
            "rule": "exact-match",
        }
    else:
        ptype = classify_type(title)
        slug, _ = slugify_simple(title, 0, set())
        return {
            "company": "",
            "stock_slug": "",
            "type": ptype,
            "url": f"{BASE}/news/{slug}/",
            "confidence": 0.0,
            "rule": "no-company-goes-news",
        }


def build_publish_url(title: str) -> str:
    """Return only the URL for a post title (publish-time convenience)."""
    return classify_title(title)["url"]


if __name__ == "__main__":
    samples = [
        "Global Education Limited IPO review: valuation and subscription outlook",
        "Oil India Limited Q2 results, profit jumps 15%",
        "Nifty 50 hits record high, sensex gains 300 points",
        "Coal India partnership MOU with HURL for green energy",
        "Anchor investors in IPOs: SEBI lock-in rules explained",
        "Allotment status of Fusion CX IPO: check your application",
        "HCLTech Q2 results: revenue and margin analysis",
        "Indian IPO market crosses Rs 9,000 crore in October",
        "GMP today: Top gainers and listing day outlook",
        "How to apply for an IPO via UPI: step-by-step guide",
    ]
    for t in samples:
        r = classify_title(t)
        print(f'{r["url"]}')
        print(f'  company={r["company"]} type={r["type"]} conf={r["confidence"]:.2f} rule={r["rule"]}')
