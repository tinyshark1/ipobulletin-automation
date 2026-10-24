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
Delivers **Lane 1: H0–H2 Writing Engine v2** per `MASTER_PLAN_17OCT.md`.

### 1. New Voice & Principles
- **Chai-Friend Tone**: Implemented "a sharp friend who works in markets explaining it over chai" in `content/writing_engine_v2.py`, `STYLE_GUIDE.md`, and skills style guides.
- **Hook Discipline**: Lead sentence front-loads the single key number + why it matters, in <= 2 sentences.
- **3-Line "In short:" Box**: Standardized executive takeaway (What happened, What it means for you, What's next) across all post types.
- **Concrete ₹ Examples**: Real worked math (e.g. ₹14,850 lot math, ₹1,00,000 portfolio gain, ₹275 Cr festive sales).
- **Zero Banned Filler**: Automatically strips and replaces corporate boilerplate ("signals returning confidence among market participants", "navigating choppy waters", "strategic catalyst", "bolsters", "decoding").

### 2. Story-Type Templates
- Distinct templates for:
  - `STORY_IPO`: Mainboard/SME IPOs with lot economics and unofficial GMP tracking.
  - `STORY_LISTING_DAY`: Listing debuts and post-listing metrics.
  - `STORY_MARKET_MOVE`: Index/sector moves linked to the IPO pipeline. Strips improper "Lot Economics" or "Issue Snapshot" tables.
  - `STORY_EXPLAINER_GUIDE`: Pedagogical investor guides with worked ₹ math and zero fake IPO dates.
  - `STORY_GLOBAL_IPO`: International primary market events.

### 3. Fact-Checker & Indian FY Quarter Guard
- Validates Indian Financial Year quarters: October results are strictly validated as **Q2 FY27** (not Q3).
- Off-mission filter in `quality/publish_rules.py` and `run_pipeline.py` blocking European equities (STOXX 600) and abstract investor biographies (Nicholas Sleep).

### 4. Skills Wired & Model Modernization
- Wired skills logged per post: `fintech-editorial-writer-v2`, `ipo-fact-checker`, `thumbnail-art-director`, and `seo-growth-auditor`.
- Removed legacy `gemini-2.0-flash` and `gemini-1.5-flash` fallbacks, standardizing on `gemini-2.5-flash`, `gemini-flash-latest`, and `gemini-2.5-pro`.

### 5. Proof Rewrites & STOP Gate
- Rewrote 3 recent posts demonstrating flaw resolution in `h-a-exchange/antigravity-notes/samples-v2/`:
  1. `post_1_nifty_it_surge.html` (Corrects Q3 vs Q2 FY27, strips fake lot economics, links rally to tech IPOs).
  2. `post_2_sathya_agencies.html` (Cuts 25,000 chars of padding down to high-signal 750 words with festive ₹ math).
  3. `post_3_anchor_investors.html` (Replaces textbook definitions with worked ₹ math and 30d/90d SEBI lock-in tables).
- Gallery index delivered in `samples-v2/index.html`.
- **STOP for Claude review**: No v2 live publishing until Claude approves the samples.

## Test Verification
- `tests/test_writer_v2.py`: 5 passed in 0.08s.
- `tests/test_fintech_editorial_skill.py`: 4 passed.
- `tests/test_seo_element_gate.py`: 9 passed.
"""

    data = {
        "title": "feat(content): deliver Writing Engine v2 with chai-friend voice, story templates, editor/fact-checker passes, and proof rewrites",
        "head": "ag/writer-v2",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(data).encode(),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode())
        print(f"PR created successfully: #{res['number']} -> {res['html_url']}")

if __name__ == "__main__":
    main()
