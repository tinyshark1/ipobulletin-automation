import json
import subprocess
import urllib.request


def get_token():
    p = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n",
        capture_output=True,
        text=True,
    )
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

Delivers Claude's 17 Oct review instructions for **Task A** (Theme 3.9.3 GA4 blocker), **Task B** (Theme 4.0 mockups 4 fixes), and **Task C** (Thumbnails Strategy v2 10 concrete WebP samples).

---

### 1. Task A: Theme 3.9.3 GA4 Blocker Resolution & Review Package
- **Root Cause Addressed**: `inc/analytics.php` had a hardcoded default fallback ID `G-5SSGH8LG5W` that would have emitted a duplicate Google Analytics tag alongside Google Site Kit's live tag (`GT-T5JNTPMZ`), causing double-counted traffic.
- **Fix Implemented**:
  1. Disabled standalone `inc/analytics.php` require in `functions.php`.
  2. Purged all hardcoded `'G-5SSGH8LG5W'` strings and default Customizer fallbacks from `inc/analytics.php`.
  3. Added strict early return in `ipob_output_head_tracking()` whenever Google Site Kit is active (`defined('GOOGLESITEKIT_VERSION') || class_exists('Google\\Site_Kit\\Plugin') || did_action('googlesitekit_head')`) or when no GA4 ID is explicitly set.
- **Claude Standing Rule Compliance**:
  - Theme packaged into `h-a-exchange/antigravity-notes/for-review/ipobulletin-v3.9.3.zip` (1,332,131 bytes) and Desktop.
  - Review note delivered at `h-a-exchange/antigravity-notes/for-review/THEME_3.9.3_REVIEW_NOTE.md`.
  - 9 unit tests pass in `tests/test_mobile_responsive.py`.

---

### 2. Task B: Theme 4.0 Mockups — 4 Fixes Delivered
- **Ticker Accuracy**: Replaced outdated/hardcoded figures with real live market data: USD/INR ₹94.96 (+0.32%), NIFTY 50 23,146 (+0.65%), SENSEX 74,729 (+0.56%), GIFT NIFTY 23,210 (+0.28%).
- **Phone Header Optimization (390px)**: Eliminated desktop navigation overcrowding on mobile. On 390px viewports, header contains only `Logo`, `Search 🔍`, and `Menu ☰`. Section links are housed in a dedicated, horizontally scrollable chip row below the header with zero layout blowout.
- **Article & Hub Comments Options**: Added side-by-side interactive previews of **Option A** (Moderated Discussion Board with anti-tipping SEBI rules) and **Option B** (Investor Q&A + Helpfulness Feedback) across both article and hub mockups for Raj's selection.
- **High-Resolution Screenshots**: 6 responsive screenshots captured via headless browser at 1366px and 390px in `h-a-exchange/antigravity-notes/theme4/shots/`.

---

### 3. Task C: Thumbnails Strategy v2 — 10 Concrete WebP Samples
- **10 Concrete 1600×900 WebP Images Delivered** in `h-a-exchange/antigravity-notes/thumbs-v2/` (all <200 KB):
  - **Sample 01–04 (Type B Data Cards)**: Live USD/INR (₹94.96), Indices benchmark, Subscription multiples, and Top 5 GMP tracker. Strictly neutral wording: zero "Expected Gain" claims. Protected by `check_data_freshness()` requiring data $\le 24$h old.
  - **Sample 05, 06, 10 (Type A Real Photos)**: Authentic licensed photos from Wikimedia Commons (Jio Platforms 5G cell tower, BSE Mumbai Phiroze Jeejeebhoy Towers, High-speed SMT pick-and-place robotics assembly) with logged URLs and CC licenses.
  - **Sample 07, 08, 09 (Type C AI Photoreal)**: Generated via Gemini Image Engine from full art-direction prompts (RBI Mint Road 35mm, Coastal Jamnagar crude oil tanker berth 85mm, 24K gold bullion depository vault 100mm macro).
- **Metadata Inventory**: Full manifest delivered at `h-a-exchange/antigravity-notes/thumbs-v2/SAMPLES.md` and gallery at `thumbs-v2/index.html`.
- **Unit Tests**: 5 unit tests pass in `tests/test_thumbnails_v2.py`.

---

### 4. Verification
- `python -m pytest tests/test_mobile_responsive.py tests/test_thumbnails_v2.py` -> 14 passed in 0.64s.
- `python tools/build_theme_393.py` -> builds cleanly in 3 target locations.
- `python tools/generate_thumbnail_v2_samples.py` -> generates all 10 WebP images under 200 KB.
"""

    payload = {
        "title": "fix(theme): resolve GA4 double-tag blocker, refine Theme 4.0 mockups, and deliver 10 concrete WebP thumbnails v2",
        "head": "fix/theme-393-folder-slug",
        "base": "main",
        "body": body,
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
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
