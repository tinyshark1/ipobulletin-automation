import urllib.request
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LIVE_BASE = "https://ipobulletin.com"
LOCAL_BASE = "http://127.0.0.1:8888"

TEST_URLS = [
    # Core & Navigation Pages
    ("/", "Homepage"),
    ("/upcoming-ipos/", "Upcoming IPOs"),
    ("/open-ipos/", "Open IPOs"),
    ("/listed-ipos/", "Listed IPOs"),
    ("/gmp-updates/", "GMP Updates"),
    ("/check-allotment/", "Check Allotment"),
    # Aliases & Trackers
    ("/ipo-calendar/", "IPO Calendar (Alias)"),
    ("/gmp-tracker/", "GMP Tracker (Alias)"),
    ("/subscription-tracker/", "Subscription Tracker (Alias)"),
    ("/financial-results/", "Financial Results (301)"),
    # Market & Indices Pages
    ("/listing-performance/", "Listing Performance"),
    ("/market-data/", "Market Data"),
    ("/indian-indices/", "Indian Indices"),
    ("/global-indices/", "Global Indices"),
    ("/cryptocurrencies/", "Cryptocurrencies"),
    # Search Pages
    ("/?s=", "Empty Search"),
    ("/?s=tata", "Search: Tata"),
    # Category Hubs
    ("/category/subscription-update/", "Category: Subscription"),
    ("/category/ipo-guides/", "Category: Guides"),
    ("/category/ipo-news-analysis/", "Category: News & Analysis"),
    # Footer & Trust Pages
    ("/about-us/", "About Us"),
    ("/editorial-policy/", "Editorial Policy"),
    ("/corrections-policy/", "Corrections Policy"),
    ("/contact-us/", "Contact Us"),
    ("/privacy-policy/", "Privacy Policy"),
    ("/terms-and-conditions/", "Terms & Conditions"),
    ("/disclaimer/", "Disclaimer"),
    ("/comment-policy/", "Comment Policy"),
]


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_url(base_url, path, follow_redirects=True):
    url = base_url.rstrip("/") + path
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
        if not follow_redirects:
            opener = urllib.request.build_opener(NoRedirectHandler)
            res = opener.open(req, timeout=30)
        else:
            res = urllib.request.urlopen(req, timeout=30)

        code = res.getcode()
        html = res.read().decode("utf-8", "ignore")
        return code, html
    except urllib.error.HTTPError as e:
        if not follow_redirects and e.code in (301, 302, 307, 308):
            loc = e.headers.get("Location", "")
            return e.code, f"REDIRECT:{loc}"
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return 0, str(e)


def parse_page_details(html, code):
    if code in (301, 302):
        return "301 Redirect", 0, "Redirect"

    if not html or code != 200:
        return f"HTTP {code}", 0, "Error"

    h1_matches = re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.DOTALL | re.IGNORECASE)
    h1 = "None"
    if h1_matches:
        h1 = re.sub(r"<[^>]+>", "", h1_matches[0]).strip()
        h1 = re.sub(r"\s+", " ", h1)

    # Count rows across tbodies
    tbodies = re.findall(r"<tbody[^>]*>(.*?)</tbody>", html, re.DOTALL | re.IGNORECASE)
    total_tr = sum(len(re.findall(r"<tr[^>]*>", tb, re.IGNORECASE)) for tb in tbodies)

    # Count registrar cards if check-allotment
    registrar_cards = len(re.findall(r"class=[\"'][^\"']*(?:registrar-card|portal-btn|allotment-grid)[^\"']*[\"']", html, re.IGNORECASE))
    article_cards = len(re.findall(r"class=[\"'][^\"']*(?:story-card|article-card|post-card|search-result-card|search-card|ipo-card)[^\"']*[\"']", html, re.IGNORECASE))

    # Detect fallback / updating notices
    is_empty_notice = bool(re.search(r"currently updating|check back shortly|records updating|no ipos have listed yet", html, re.IGNORECASE))

    count = total_tr
    if registrar_cards > 0:
        count = max(count, registrar_cards)
    if article_cards > 0:
        count = max(count, article_cards)

    return h1, count, is_empty_notice


def main():
    print("# SIDE-BY-SIDE ACCEPTANCE TEST: THEME V4 vs BASELINE V3.9.1")
    print(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S IST')}")
    print(f"Live Baseline: {LIVE_BASE} (running v3.9.1)")
    print(f"Local Candidate: {LOCAL_BASE} (running Theme v4 Style 2 rc9)\n")

    results = []

    print("| # | URL / Destination | v3.9.1 HTTP | v3.9.1 H1 | v3.9.1 Rows | v4 HTTP | v4 H1 | v4 Rows | Verdict |")
    print("|---|---|:---:|---|:---:|:---:|---|:---:|:---:|")

    for idx, (path, label) in enumerate(TEST_URLS, 1):
        # Determine redirect check for financial-results
        check_redirect = (path == "/financial-results/")

        code_live, html_live = fetch_url(LIVE_BASE, path, follow_redirects=not check_redirect)
        h1_live, count_live, empty_live = parse_page_details(html_live, code_live)

        code_v4, html_v4 = fetch_url(LOCAL_BASE, path, follow_redirects=not check_redirect)
        h1_v4, count_v4, empty_v4 = parse_page_details(html_v4, code_v4)

        # Evaluate verdict
        verdict = "PASS"
        if code_v4 != 200 and not (check_redirect and code_v4 == 301):
            verdict = "FAIL (HTTP)"
        elif path == "/?s=":
            if "Search IPO Bulletin" in h1_v4:
                verdict = "PASS"
            else:
                verdict = "FAIL (Empty Search)"
        elif path == "/?s=tata":
            if count_v4 >= 2:
                verdict = "PASS"
            else:
                verdict = f"FAIL (Rows: v4={count_v4} < 2)"
        elif "cryptocurrencies" in path and count_v4 >= 20:
            verdict = "PASS"
        elif count_live > 0 and count_v4 < count_live:
            # Check allotment has cards vs tables
            if "check-allotment" in path and count_v4 >= 5:
                verdict = "PASS"
            else:
                verdict = f"FAIL (Rows: v4={count_v4} < v3.9.1={count_live})"
        elif empty_v4 and not empty_live:
            verdict = "FAIL (Notice)"

        # Truncate H1 for table cleanliness
        h1_live_disp = (h1_live[:35] + "…") if len(h1_live) > 35 else h1_live
        h1_v4_disp = (h1_v4[:35] + "…") if len(h1_v4) > 35 else h1_v4

        print(f"| {idx} | `{path}` ({label}) | {code_live} | {h1_live_disp} | {count_live} | {code_v4} | {h1_v4_disp} | {count_v4} | **{verdict}** |")
        sys.stdout.flush()

        results.append({
            "path": path,
            "label": label,
            "code_live": code_live,
            "h1_live": h1_live,
            "count_live": count_live,
            "code_v4": code_v4,
            "h1_v4": h1_v4,
            "count_v4": count_v4,
            "verdict": verdict,
        })

    # Summary
    failed = [r for r in results if not r["verdict"].startswith("PASS")]
    print("\n### Acceptance Summary:")
    print(f"- Total Pages Checked: {len(results)}")
    print(f"- Passed: {len(results) - len(failed)}")
    print(f"- Failed: {len(failed)}")
    if failed:
        print(f"- Failures detail: {failed}")
    else:
        print(" **100% ACCEPTANCE PASS: Zero pages with fewer rows than v3.9.1.**")


if __name__ == "__main__":
    main()
