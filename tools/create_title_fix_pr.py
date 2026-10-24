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
        "title": "fix(titles): prevent title truncation, validate quality gate, fix live titles, bump publisher 1.4.1",
        "head": "ag/title-fix",
        "base": "main",
        "body": """## Summary
- **Title Truncation & Suffix Guard**: Refactored `optimize_post_title_and_excerpt()` in `seo/neilpatel_elements.py` to prevent comma-splitting on formatted numbers (e.g. ₹1,450 Cr) using `(?<!\d)[,&](?!\d)`.
- **Content Classification**: IPO issue suffixes apply ONLY to single-company IPO posts when values exist in content; never to educational guides, evergreen explainers, or market overviews. Multi-company stock headlines are protected from `Share Price & News:`.
- **Quality Gate Title Validator**: Added `validate_title()` to `quality/publish_rules.py` and wired into `quality/prepublish_gate.py` `review_article()` blocks.
- **Evergreen Repeats Dedupe Test**: Added test in `tests/test_publish_rules.py` confirming 14-day window and topic semantic similarity blocks repeats (#5578 vs #5377, #5569 vs #5388).
- **Live Titles Fixed**: Fixed 4 live titles on WordPress REST (#5549, #5590, #5578, #5633).
- **Plugin Bump**: Bumped `ipob-publisher` to 1.4.1 and packaged `wp-plugin/dist/ipob-publisher-1.4.1.zip`.
- **Test Suite**: 548 passed, 0 failed, 34 skipped."""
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
