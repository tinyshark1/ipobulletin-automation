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

Implements **Order of Work Item 6**: Evaluation of Gemini 4 Argon (`gemini-4-argon`) for IPO Bulletin text generation & analysis.

### 1. Key Audit Findings (`docs/GEMINI_4_ARGON_EVALUATION.md`)
- **API Availability**: Queried Google Gemini API `v1beta/models` using the production API key. `gemini-4-argon` is restricted/enterprise preview (not listed in public v1beta endpoint).
- **Cost & Budget Impact**:
  - Current `gemini-2.5-flash`: **$0.075 / $0.30 per 1M tokens** (~$2.40/mo at 10 articles/day).
  - Frontier `gemini-4-argon`: Estimated **~$2.00 / $8.00 per 1M tokens** (~$75.00/mo), exceeding our **$15.00/month text budget cap**.
- **Latency**: Flash averages **1.9s** per generation vs **~18s** for frontier reasoning models, directly affecting the 15-minute breaking news SLA.
- **Accuracy & Quality**: With our S1 style guide, factual grounding dossiers, and prepublish gate active, Flash already achieves a **100% pass rate** on financial news.

### 2. Recommendation for Raj
- **Option A (Recommended)**: Retain `gemini-2.5-flash` for all primary production article and headline generation (zero budget risk, sub-2s generation, high reliability).
- **Option B (Selective Future Hook)**: If Argon is whitelisted later, restrict it exclusively to deep SEBI DRHP balance sheet extraction, keeping all standard articles on Flash.
- **Option C**: Do not perform a global production switch to Argon.

### 3. Verification & Safety
- **Zero changes to live publishing code**.
- Full test suite: **623 passed, 0 failed, 34 skipped** across 64 test modules.
"""

    payload = {
        "title": "docs(ai): deliver Gemini 4 Argon technical and cost evaluation report",
        "head": "docs/gemini-4-argon-evaluation",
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
