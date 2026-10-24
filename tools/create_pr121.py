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
        "Content-Type": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    body = """## Summary

Implements **Order of Work Item 6**: Official Filings Monitor and "First to Publish" SLA tracking engine.

### 1. Goal Set by Raj
- Achieve "First to publish" speed on $\\ge 1$ in 10 breaking IPO stories (target $\\ge 10\\%$) with a target publication/update latency under 15 minutes.
- Priority coverage: SME IPO filings/price bands, SEBI DRHP filings, SEBI approvals, and registrar allotment status announcements.

### 2. Architecture & Delivery
1. **`research/filings_monitor.py`**:
   - Automated polling of official primary sources:
     - SEBI Public Issues RSS & Draft Offer Documents.
     - NSE upcoming & SME issue circulars/announcements.
     - BSE corporate notices & registrar allotment feeds.
   - Event classification & normalization:
     - Detects `drhp_filed`, `rhp_filed`, `sebi_approval`, `price_band_announced`, `allotment_out`.
     - Identifies `SME` vs `Mainboard` issues.
     - Deduplication state stored in `data/filings_monitor_state.json` (ignored by Git).
2. **Canonical Living Article Routing**:
   - Every detected filing checks for an existing published post via `publisher.living_article.find_canonical_ipo_post`.
   - If found: patches the live post in-place with a semantic update timeline box (`ipob-update ipob-whatchanged`) rather than generating duplicate thin posts.
   - If not found: formats candidate as top-priority breaking news (`priority: breaking_filing`).
3. **Pipeline Priority Injection (`run_pipeline.py`)**:
   - Breaking filings are polled at start of pipeline and inserted at the very top of candidate list, right after Hermes directives and ahead of general Google Trends/RSS.
4. **First-to-Publish SLA & Telemetry**:
   - Automatically logs filing source timestamp vs publish timestamp to `data/first_to_publish_log.jsonl` (ignored by Git).
   - `get_first_to_publish_metrics()` helper & CLI `--metrics` tool computes weekly performance: total filings, % first, median latency, and % under 15 minutes.
5. **Hermetic Test Suite**:
   - 8 unit tests in `tests/test_filings_monitor.py` covering classification, parsing, deduplication, latency math, and pipeline routing.
   - Full test suite passes: **623 passed, 0 failed, 34 skipped** in 75 seconds.

### 3. Verification
- `python -m pytest tests/test_filings_monitor.py` -> 8 passed in 0.28s.
- `python -m pytest` -> 623 passed across 64 test modules.
- `python research/filings_monitor.py --metrics` -> prints weekly telemetry table.
"""

    payload = {
        "title": "feat(research): implement official filings monitor and first-to-publish tracking engine",
        "head": "ag/filings-monitor",
        "base": "main",
        "body": body,
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            print(f"[OK] Created PR #{data.get('number')}: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode()
        print(f"[ERROR] HTTP {e.code}: {err_msg}")
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    main()
