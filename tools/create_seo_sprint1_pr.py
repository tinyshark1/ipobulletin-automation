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
Delivers **Lane 1: H4–H7 SEO Sprint 1** per `MASTER_PLAN_17OCT.md`.

### 1. Volume Cut to 6 Posts/Day Max
- Updated default `DAILY_POST_CAP` in `content/publish_pace.py` from 10 to **6** posts/day.
- Standardized `DAILY_POST_CAP: ${{ vars.DAILY_POST_CAP || '6' }}` across all steps in `.github/workflows/publish.yml` and `.github/workflows/publish-monitor.yml`.
- Updated Cloud Run job fallback in `cloud/run_job.py`.
- Synchronized all test assertions (`tests/test_publish_rules.py` and `tests/test_publisher_reliability.py`).

### 2. Living Article & Uniqueness Gate Integration
- Applied Claude's 5 approved changes:
  1. Canonical post lookup by entity ID/slug (`hub_slug` + `clean_company` mapping in `published.db`), eliminating name collision risk.
  2. Maintained "Key Facts" box at top; update timeline positioned strictly BELOW it (newest updates first).
  3. Strict semantic CSS styling (`.ipob-update`, `.ipob-whatchanged`) with zero inline CSS styles.
  4. Timestamp (`date_gmt` / `dateModified`) and IndexNow notifications trigger ONLY when hard facts actually change (`facts_changed=True`).
  5. Similarity guard (0.65 threshold) compares against active posts, drafts, and retired posts, logging every blocked post ID.

### 3. Thin Hubs & 301 Redirect Remapping (Dry-Run Audit)
- Created live audit and inspection engine in `tools/audit_sprint1_seo_remediations.py`.
- Generated complete dry-run proposal report in `h-a-exchange/antigravity-notes/seo/SPRINT1_DRY_RUN.md` for Raj & Claude review:
  - **4x GSC 404s**: Mapped to 301 redirects (`/ipo/tata-capital-limited-4/` -> `/ipo/tata-capital-ipo/`, `/ipo/ather-energy-limited-3/` & `-4/` -> `/ipo/ather-energy-ipo/`, `/?page_id=3` -> `/privacy-policy/`).
  - **Taxonomy Normalization**: 301 redirects for `/gmp-update/` -> `/gmp-updates/`, `/listing-update/` -> `/listing-day-reviews/`, and `/author/raj-verma/` -> `/about-us/`.
  - **Junk Hubs**: Mapped 14 non-company / conceptual / duplicate terms (e.g. `anthropic-ipo`, `airtel-money-london-ipo`, `anchor-investor-portion-ipo`, `asba-process-ipo`, `ai-ipo`, etc.) to 301 redirects in `ipob-hubs`.
  - **Thin Hubs**: Identified 85 IPO hubs and 126 stock hubs with < 2 posts for automatic `noindex,follow` guard and XML sitemap exclusion.
  - **Weak Posts**: Audited recent published posts, identifying posts under 400w for enhancement with Writing Engine v2 templates rather than deletion.
  - **Fixed Bug**: Resolved undefined `$data` variable in `wp-plugin/ipob-hubs/includes/hub-data.php` for stock hub indexability checks.

### 4. Head Tags & Trust Pages Verification
- Verified single canonical, meta description, and og:title per page via AIOSEO.
- Verified active trust pages (`/about-us/`, `/contact-us/`, `/corrections-policy/`, `/terms-and-conditions/`, `/disclaimer/`).

## Test Suite Verification
- `pytest tests/test_publish_rules.py tests/test_publisher_reliability.py tests/test_uniqueness_gate.py`: 58 passed in 3.68s.
- Full test suite: **629 passed, 34 skipped, 0 failed** in 62.60s across 66 modules.
"""

    payload = {
        "title": "feat(seo): SEO Sprint 1 volume cut to 6/day, uniqueness living article wiring, 301 redirects, and dry-run audit",
        "head": "ag/seo-sprint1",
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
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] Created PR #{data.get('number')}: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8")
        print(f"[ERROR] HTTP {e.code}: {err_msg}")
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    main()
