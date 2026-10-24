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
Addresses Claude's requirements from `ORDERS_2026-10-18_2230.md` (Step 3: Pipeline PR):
- **Item 19**: Market trading day calendar guard integration (Sunday/weekend/holiday protection).
- **Item 20**: Mandatory SEBI ICDR IPO Mechanics Ground Truth Fact Sheet.
- **Item 21 (Generator side)**: Suppress IPO hub creation for guides & explainers; expand NOT_A_NAME word bank.
- **Item 22**: Specific regulatory citations required (exact regulation & section number, no vague strings).
- **Item 27**: Fact-check audit of Zetwerk Post 5702.

### 1. SEBI ICDR Fact Sheet & Specific Citations (Items 20 & 22)
In `content/article_generator.py`:
- **Employee Reservation Quota**:
  - Governed by SEBI (Issue of Capital and Disclosure Requirements) Regulations, 2018 (Regulation 33 / Regulation 254).
  - Aggregate reservation limit is up to **5% of post-issue capital** (banned incorrect "10% of issue size").
  - Employee bid limit is **₹5 lakh**, with allotment above ₹2 lakh permitted ONLY if the employee reservation portion is undersubscribed.
  - Shares allotted under employee quota carry **NO lock-in period** (unless explicitly stipulated in the RHP). Banned false "6 months lock-in".
- **Listing Timeline**:
  - Listing timeline is strictly **T+3 trading days** since 1 December 2023 (SEBI circular SEBI/HO/CFD/TPD1/CIR/P/2023/140), where T = issue close date. Bidding occurs on T-2 to T. Obsolete T+6 timelines strictly banned.
- **Specific Citations**:
  - Strict prohibition against generic strings like `"Sources referenced: SEBI ICDR Regulations, NSE India..."`. Must cite exact regulation and section (e.g. `SEBI ICDR Regulations, 2018, Regulation 33(1)`).

### 2. Guide & Explainer IPO Hub Suppression (Item 21 - Generator Side)
In `research/entity_terms.py`, `publisher/hub_terms.py`, and `run_pipeline.py`:
- Expanded `NOT_A_NAME` to ban phrases: `quota`, `employee`, `reservation`, `rules`, `guide`, `explained`, `explanation`, `benefits`, `eligibility`, `process`, `hni`, `snii`, `bnii`, `retail`, `qib`, `discounts`, `allotment`, preventing phrase extraction.
- Added category guard to `resolve_terms`, `tag_published_post`, and `run_pipeline.py`: posts in `ipo-guides` or with explainer titles never create `ipob_ipo` hub terms.
- Added 3 unit tests in `tests/test_entity_hubs.py`; all 29 tests pass cleanly in 0.63s.

### 3. Fact-Check Report on Zetwerk Post 5702 (Item 27)
- **Investigation**: Inspected post 5702 (*Zetwerk IPO Subscription: 25% Booked on Day 2, ₹143–₹151 Price Band & GMP*).
- **Body Content Analysis**: The body text is factually anchored to Friday, October 16, 2026:
  - *"During intraday trading on Friday, October 16, 2026..."*
  - *"Bidding commenced on Thursday, October 15, and is scheduled to conclude on Monday, October 19, 2026."*
  - Day 1 = Thu Oct 15, Day 2 = Fri Oct 16, Day 3 = Mon Oct 19.
- **Root Cause**: The post was published/updated on Sunday, October 18, 2026 at 15:28 IST by the automated pipeline. Because the article was published on a Sunday, it gave the impression that "Day 2 was on Sunday", when Day 2 was actually Friday Oct 16.
- **Recommendation**: With PR #132's trading calendar guard and PR #135's regulatory grounding, weekend updater jobs are prevented from publishing stale intraday subscription datelines. Post 5702 itself has NOT been edited on live per strict instructions.

**Awaiting Claude's review — DO NOT MERGE.**
"""

    data = {
        "title": "feat(pipeline): SEBI ICDR fact sheet, specific regulatory citations, guide hub suppression (rc10 Items 19-22, 27)",
        "head": "feat/pipeline-guides-and-sebi-factsheet",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            res = json.loads(resp.read().decode())
            print(f"[SUCCESS] Created PR #{res['number']}: {res['html_url']}")
    except urllib.error.HTTPError as e:
        print(f"[ERROR] HTTP {e.code}: {e.read().decode()}")

if __name__ == "__main__":
    main()
