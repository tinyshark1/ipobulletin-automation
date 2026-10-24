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
Addresses Claude's requirement from `ORDERS_2026-10-18_2000.md` (Section 2: Pipeline bug):
"Post 5947, published 18:28 IST: 'IPO Bulletin: Non-Financial Topic – Article Generation Skipped', /market-analysis/ipo-bulletin-non-financial-topic-article/. The writer's refusal/skip text went out as a live post.
- Add a hard publish gate in run_pipeline.py / publisher: block any draft whose title or body contains generation-failure phrases ('Article Generation Skipped', 'Non-Financial Topic', 'I cannot', 'As an AI', 'provided topic', 'insufficient data', etc.), plus a minimum length and a minimum IPO/finance relevance score. Blocked items are logged, never published.
- Add a test with this exact title.
- Also check post 5702 'Zetwerk IPO Subscription: 25% Booked on Day 2', published Sunday 18 Oct 15:28. There's no bidding on Sundays. Report the real Day 2 date from the data and whether the post's date or facts are wrong. Report only; don't edit live.
- Do NOT unpublish 5947 yourself. Raj must approve in writing (Claude will relay)."

### Key Implementations:
1. **Hard Publish Gate (`quality/publish_rules.py`)**:
   - Added `check_generation_failure(title, content_html)` scanning for refusal/failure phrases:
     - `Article Generation Skipped`, `Non-Financial Topic`, `I cannot`, `I am unable`, `As an AI`, `provided topic`, `insufficient data`, `Generation Skipped`, `cannot generate an article`, `not a financial topic`, `declined to generate`, etc.
   - Enforces minimum content length (>= 300 words and >= 1500 chars).
   - Enforces financial/IPO relevance score (requires >= 3 unique core capital market / IPO concepts).
2. **Prepublish Gate Integration (`quality/prepublish_gate.py`)**:
   - `review_article` calls `check_generation_failure`.
   - On match, sets `status = 'reject'` and appends to `blocks`.
3. **Pipeline Defense (`run_pipeline.py`)**:
   - Blocks generation-failure drafts immediately upon extraction.
   - Logs skipped post with reason `BLOCKED_FAILURE_MESSAGE: <reason>`.
   - Explicitly ensures generation-failure drafts are never routed to living articles.
4. **Unit Tests (`tests/test_generation_failure_gate.py`)**:
   - 6 tests covering exact post 5947 title, body refusal patterns, insufficient length, and low financial relevance.
   - All 29 tests across `test_generation_failure_gate.py` and `test_publish_rules.py` pass.

**DO NOT MERGE** — Pending Claude's review.
"""

    payload = {
        "title": "fix(pipeline): hard publish gate blocking generation-failure phrases (post 5947 fix)",
        "head": "fix/hard-gate-failure-posts",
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
            print(f"[SUCCESS] Created PR #{data.get('number')}: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        print(f"[ERROR] HTTP {e.code}: {e.read().decode('utf-8')}")

if __name__ == "__main__":
    main()
