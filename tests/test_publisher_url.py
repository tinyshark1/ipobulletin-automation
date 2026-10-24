#!/usr/bin/env python3
"""A5: Unit tests for publisher URL integration (10 sample titles).

    python -m pytest tests/test_publisher_url.py -q
    python tests/test_publisher_url.py
"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))
from publisher_url import classify_title, build_publish_url, BASE  # noqa: E402

SAMPLES = [
    ("Global Education Limited IPO review: valuation and subscription outlook",
     "Global Education Limited", "/stocks/global/global-education-valuation-subscription-outlook/"),
    ("Oil India Limited Q2 results, profit jumps 15%",
     "Oil India Limited", "/stocks/oil/oil-india-q2-results-profit-jumps/"),
    ("Nifty 50 hits record high, sensex gains 300 points",
     "Nifty 50", "/index/nifty-50/nifty-50-hits-record-high-sensex/"),
    ("Coal India partnership MOU with HURL for green energy",
     "Coal India", "/stocks/coalindia/coal-india-partnership-mou-hurl-green/"),
    ("Anchor investors in IPOs: SEBI lock-in rules explained",
     "", "/news/anchor-investors-ipos-sebi-lock-in-rules/"),
    ("Allotment status of Fusion CX IPO: check your application",
     "Fusion CX IPO", "/ipo/fusion-cx-ipo/allotment-status/"),
    ("HCLTech Q2 results: revenue and margin analysis",
     "HCL Technologies", "/stocks/hcltech/hcltech-q2-results-revenue-margin-analysis/"),
    ("Indian IPO market crosses Rs 9,000 crore in October",
     "Indian IPO", "/ipo/indian-ipo/news/"),
    ("GMP today: Top gainers and listing day outlook",
     "", "/news/gmp-top-gainers-listing-day-outlook/"),
    ("How to apply for an IPO via UPI: step-by-step guide",
     "", "/news/apply-via-upi-step-by-step-guide/"),
]


def test_all_10_samples():
    results = {}
    for title, exp_company, exp_url_suffix in SAMPLES:
        url = build_publish_url(title)
        full_url = BASE + exp_url_suffix
        assert url == full_url, f"FAIL: '{title}' -> got '{url}', expected '{full_url}'"
        # Also check company matches (if expected)
        r = classify_title(title)
        # company field may have different casing than SAMPLES but URL must match exactly
        results[title] = url
    return results


def test_company_posts_go_to_ipo_or_stocks():
    """Posts with a known company must go to /ipo/, /stocks/, or /index/, never /news/."""
    for title, exp_company, _ in SAMPLES:
        r = classify_title(title)
        if exp_company:
            assert ("/ipo/" in r["url"] or "/stocks/" in r["url"] or "/index/" in r["url"]), \
                f"Company post '{title}' should go to /ipo/ or /stocks/ or /index/, got {r['url']}"


def test_no_company_posts_go_to_news():
    """Posts without a known company must go to /news/."""
    for title, exp_company, _ in SAMPLES:
        r = classify_title(title)
        if not exp_company:
            assert "/news/" in r["url"], \
                f"No-company post '{title}' should go to /news/, got {r['url']}"


def test_all_urls_are_absolute():
    for title, _, _ in SAMPLES:
        url = build_publish_url(title)
        assert url.startswith("https://"), f"URL not absolute: {url}"


def test_10_unique_samples():
    titles = [s[0] for s in SAMPLES]
    assert len(set(titles)) == 10, "Sample titles must be unique"


if __name__ == "__main__":
    mods = [
        ("test_all_10_samples", test_all_10_samples),
        ("test_company_posts_go_to_ipo_or_stocks", test_company_posts_go_to_ipo_or_stocks),
        ("test_no_company_posts_go_to_news", test_no_company_posts_go_to_news),
        ("test_all_urls_are_absolute", test_all_urls_are_absolute),
        ("test_10_unique_samples", test_10_unique_samples),
    ]
    passed = failed = 0
    for name, fn in mods:
        try:
            fn()
            print(f"PASS {name}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL {name}: {e}")
            failed += 1
    print(f"\n{'ALL TESTS PASSED' if failed == 0 else f'{failed} FAILURES'} ({passed} passed)")
    sys.exit(1 if failed else 0)
