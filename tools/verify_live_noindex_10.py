import urllib.request
import re
import sys

TEST_URLS = [
    ("Post #3215", "https://ipobulletin.com/market-analysis/fiserv-activist-strategy-cost-cuts-palantir-integration/"),
    ("Post #3212", "https://ipobulletin.com/market-analysis/rbi-debt-sale-1-trillion-rupee-liquidity-absorption-bond-market-impact/"),
    ("Post #3208", "https://ipobulletin.com/market-analysis/nvidia-capital-strategy-record-150b-buyback-signals-ai-cash-flow-strength/"),
    ("Post #3205", "https://ipobulletin.com/market-analysis/power-mech-projects-order-win-%e2%82%b9279-20-cr-om-deal-bolsters-order-book/"),
    ("Post #3198", "https://ipobulletin.com/market-analysis/ncc-%e2%82%b91076-cr-water-project-win-order-book-impact-infrastructure-outlook/"),
    ("Post #3194", "https://ipobulletin.com/market-analysis/instinct-raises-1b-funding-what-this-massive-capital-influx-signals-for-ai/"),
    ("Post #3191", "https://ipobulletin.com/market-analysis/amds-8-2b-world-labs-buyout-what-this-mega-deal-means-for-the-ai-sector/"),
    ("Post #3187", "https://ipobulletin.com/market-analysis/why-nifty-50-shares-are-falling-us-iran-escalation-oil-surge-trigger-selloff/"),
    ("Post #3183", "https://ipobulletin.com/market-analysis/small-caps-outperform-precious-metals-h1-fy27-performance-breakdown/"),
    ("Post #3168", "https://ipobulletin.com/market-analysis/crude-oil-surges-past-106-geopolitical-catalysts-dalal-street-outlook/")
]

CORE_URLS = [
    ("Home", "https://ipobulletin.com/"),
    ("Upcoming IPOs", "https://ipobulletin.com/upcoming-ipos/"),
    ("Open IPOs", "https://ipobulletin.com/open-ipos/"),
    ("GMP Updates", "https://ipobulletin.com/gmp-updates/"),
    ("Recent Story", "https://ipobulletin.com/market-analysis/indian-steelmakers-q2-earnings-outlook/")
]

def safe_print(msg):
    sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))

def test_url(label, url, expect_noindex=False):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) IPOB-Verification"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            status = resp.status
            html = resp.read().decode("utf-8", errors="replace")
            x_robots = resp.headers.get("X-Robots-Tag", "")
            
            # Find robots meta
            robots_meta = re.findall(r'<meta[^>]+name=[\"\']robots[\"\'][^>]*>', html, re.I)
            has_noindex_meta = any("noindex" in m.lower() for m in robots_meta)
            has_noindex_header = "noindex" in x_robots.lower()
            
            is_noindexed = has_noindex_meta or has_noindex_header
            
            if expect_noindex:
                ok = (status == 200) and is_noindexed
                res = "PASS (noindex active)" if ok else f"FAIL (status={status}, meta={robots_meta}, x_robots={x_robots})"
            else:
                ok = (status == 200) and (not is_noindexed)
                res = "PASS (indexable)" if ok else f"FAIL (unexpected noindex: meta={robots_meta}, x_robots={x_robots})"
                
            safe_print(f"[{res}] {label}: {url}")
            safe_print(f"       Status: {status} | Meta: {robots_meta} | X-Robots: '{x_robots}'")
            return ok
    except Exception as e:
        safe_print(f"[ERROR] {label} ({url}): {e}")
        return False

def check_rest_endpoint():
    safe_print("\n=== REST ENDPOINT CHECK ===")
    url = "https://ipobulletin.com/wp-json/ipob/v1"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        import json
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
            routes = list(data.get("routes", {}).keys())
            has_endpoint = "/ipob/v1/post-noindex" in routes
            safe_print(f"ipob/v1 has /post-noindex endpoint: {has_endpoint}")
            safe_print(f"Registered routes: {routes}")
    except Exception as e:
        safe_print(f"Error checking REST API: {e}")

def main():
    safe_print("=== VERIFYING CLAUDE'S 10 NOINDEX TARGET POSTS ===")
    test_results = []
    for label, url in TEST_URLS:
        ok = test_url(label, url, expect_noindex=True)
        test_results.append(ok)
        
    safe_print("\n=== VERIFYING CORE MONEY PAGES (MUST REMAIN INDEXABLE) ===")
    core_results = []
    for label, url in CORE_URLS:
        ok = test_url(label, url, expect_noindex=False)
        core_results.append(ok)
        
    check_rest_endpoint()
    
    safe_print("\n=== SUMMARY ===")
    safe_print(f"Noindex Test Posts: {sum(test_results)} / {len(test_results)} PASS")
    safe_print(f"Core Indexable Pages: {sum(core_results)} / {len(core_results)} PASS")

if __name__ == "__main__":
    main()
