import subprocess
import urllib.request
import urllib.error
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

    body = """## Overview
This PR completes Claude's orders in `ORDERS_2026-10-17_2130.md` (items A.3 through D and PLAN_18OCT Section 0):

### 1. Strong Redirect Targets & Canonical Maps (A.3, A.5, A.6)
- **Strong 404 Targets**: Remapped Ather Energy 404s to `/research-desk/ather-energy/` (post #752) and Tata Capital to `/research-desk/tata-capital/` (post #884). Dynamic 404 handler verifies hub post count >= 2 before redirecting, otherwise routing to best article or `/listed-ipos/`.
- **Author Page Retained (A.5)**: Dropped 301 redirect for `/author/raj-verma/`. Drafted comprehensive author bio and E-E-A-T profile specifications in `h-a-exchange/antigravity-notes/author-raj-verma.md`.
- **Preserved Real Hubs (A.6)**: Removed `shah-investor-s-home-ipo` (real BSE SME listed company) and `assetgro-fintech-ipo` (real SEBI DRHP filing) from the 301 map; both kept active.

### 2. Live IPO Table on `/ipo/` Section Page (A.8)
- Updated `wp-plugin/ipob-hubs/templates/archive-ipo.php` to render responsive table (`.ipob-hub-table`, `.ipob-archive-table`) with Company name, Board badge (SME vs Mainboard), Status badge, Key Date, and Coverage count.
- Added responsive styling in `assets/hubs.css`.

### 3. ipob-hubs 1.3.8 Release (A.10)
- Bumped version in `ipob-hubs.php` to `1.3.8`.
- Packaged `wp-plugin/dist/ipob-hubs-1.3.8.zip` and copied to `h-a-exchange/antigravity-notes/for-review/ipob-hubs-1.3.8.zip`.
- Added 5-line review note `for-review/IPOB_HUBS_1.3.8_NOTE.md` for Claude review before upload.

### 4. Full Weak-Post & Duplicate Audit (~1,352 Posts) (A.7)
- Audited all 1,343 published posts on live WordPress via `tools/audit_all_posts_weakness.py`.
- Identified 40 near-duplicate clusters (102 posts total).
- Exported per-post recommendations (`keep`, `improve`, `merge 301`, `noindex`) to `data/full_post_audit_1394.csv`.
- Generated detailed report in `h-a-exchange/antigravity-notes/seo/SPRINT1_DRY_RUN.md`. **STOP for Raj approval**.

### 5. Writer v2.1 (Section C & PLAN_18OCT Section 0)
- Added Number/Entity Lock (`enforce_number_and_entity_lock`) requiring all numbers/dates to match source data.
- Added Listed Company Guard (`check_listed_company_not_upcoming`) using `research/listed_register.py` to prevent false "upcoming IPO" claims on listed companies (e.g. Hexaware).
- Added Table Grounding Validator (`validate_tables_grounded`).
- Generated 3 verified before/after proof rewrites in `h-a-exchange/antigravity-notes/samples-v2.1/` + `index.html`. **STOP for Claude review**.

### 6. Lane 2 Artifacts & Review Index (Section B)
- Extracted Theme 4 v2 mockups/screenshots and Audio Pilot workbench/MP3 samples into `h-a-exchange/antigravity-notes/for-review/`.
- Created `for-review/INDEX.md`.

### 7. Summaries for PR #121 & #123 (Section D)
- Appended 5-line summaries for PR #121 and PR #123 to `DAILY_2026-10-17.md` (55 lines total, strictly under 60-line cap).
"""

    payload = {
        "title": "feat(seo): strong redirect targets, author page retention, live archive table, weak post audit, and writer v2.1",
        "head": "ag/seo-sprint1-followups",
        "base": "main",
        "body": body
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
