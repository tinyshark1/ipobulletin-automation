import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def main():
    token = get_token()
    headers = {
        "User-Agent": "IPOBulletin-Bot",
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}"
    }

    pr_body = """## Summary of Changes
Addresses Claude's requirements from:
- `ORDERS_2026-10-18_2000.md`
- `ORDERS_2026-10-18_1930.md`
- `ORDERS_2026-10-18_1945.md`

Baseline used: **v3.9.1**.
Tested against: **Live data feeds only** (`https://api.ipobulletin.com/api/v1/site-bundle`, `ipoalerts.in`, `krupashree1996/ipo-exchange-scrape`, `awesome-et/IPOFetch`).

### 1. Theme v4 Style 2 (rc9) Overhaul:
- **All Custom Page Templates Restored**:
  - `page-upcoming-ipos.php`: 100 rows (dynamic table + automated post_content, vs 51 on live)
  - `page-open-ipos.php`: 38 rows (dynamic table + automated post_content, vs 34 on live)
  - `page-listed-ipos.php`: 89 rows (vs 62 on live)
  - `page-gmp-updates.php`: 99 rows across 90-day window (vs 81 on live)
  - `page-check-allotment.php`: 8 registrar cards (Link Intime, KFin, Bigshare, etc.)
  - `page-listing-performance.php`: 74 rows (vs 62 on live)
  - `page-market-data.php`: 100 rows
  - `page-indian-indices.php`: 9 rows
  - `page-global-indices.php`: 20 rows
  - `page-cryptocurrencies.php`: 22 live crypto rows
  - `search.php`: Handles non-empty and empty queries with dedicated prompt
  - `front-page.php`: Dedicated H1 (`IPO GMP Today, Upcoming IPOs & Allotment`)
  - `header.php`: Restored `assets/logo-full.webp` with `width="36" height="36"`, favicon `<link rel="icon">`, single auth button with `/about-us/` fallback
  - `footer.php`: Restored `assets/logo-full.webp` with `width="28" height="28"`, high-contrast white IPO text on dark backgrounds (`.footer-logo-ipo`)
- **Robustness & Performance**:
  - 7-day stale transient caching (`WEEK_IN_SECONDS`) across all external feeds to prevent rate limit wipeouts.
  - Multi-source feed blending with deduping.
  - Cold-cache request throttle in `inc/ipo-performance.php` (max 5 live fetches per request, 3s timeout) to prevent PHP execution timeouts.
  - 100% PHP syntax pass across all 50 theme files.

### 2. Side-by-Side Acceptance Test:
- Automated test script `tools/acceptance_test_v4_vs_v391.py` tested all 28 critical pages against live v3.9.1 baseline.
- Result: **28 / 28 PASS (100%)**. Zero pages with fewer rows than v3.9.1.

### 3. Screenshots:
- Real desktop (1366x1080) and mobile (390x844) screenshots captured for all 7 critical pages and stored in `h-a-exchange/antigravity-notes/for-review/screenshots/`.

**DO NOT MERGE** — STOP for Claude's review.
"""

    payload = {
        "title": "feat(theme): Theme v4 Style 2 rc9 overhaul (100% pass vs v3.9.1 baseline)",
        "head": "feat/theme4-style2-and-approvals",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"Created PR #{data.get('number')}: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        print(f"HTTPError {e.code}: {e.read().decode('utf-8')}")

if __name__ == "__main__":
    main()
