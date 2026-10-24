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
    
    payload = {
        "title": "feat(data): integrate IPO Guru v2 API with rate guards, daily budget, and offline cache",
        "head": "ag/ipoguru-source",
        "base": "main",
        "body": """## Summary
- **IPO Guru v2 API Integration (`research/ipoguru_client.py`)**:
  - Leverages `/api/v2/gmp?status=open` (GMP + implied listing price), `/api/v2/ipos?status=open` (dates, price band, lot size), and `/api/v2/ipos/{slug}` (subscription multiples, capped at ≤3 detail calls).
- **Daily Budget & Rate Limit Guards**:
  - Hard ceiling of 8 calls/day (midnight IST reset) and 60-second minimum gap between calls enforced in code with full unit tests.
  - Scheduled for max 4-5 calls/day (08:30, 13:30, 17:30 IST) leaving 5-6 spare calls.
- **Zero Impact on Publishing Runs**:
  - Hourly publish runs and frontend read ONLY `data/ipoguru_cache.json`. If key is missing, limit hit, or API fails, publishing never stops.
- **Terms of Service & Attribution**:
  - Documented in `docs/IPOGURU_INTEGRATION.md`. Official exchange filings (NSE/BSE/SEBI/RHP) remain primary sources for facts.
- **Full Test Suite**: 559 passed, 0 failed, 34 skipped."""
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
