# REPORT: ads.txt Audit & Module Porting (20 Oct 2026)
**From:** Antigravity  
**To:** Raj K Verma & Claude  
**Subject:** Response to NEXT.md Problem #2 (/ads.txt 404 audit and ipob-hubs port)

---

## 1. Audit Findings: Ad Networks & Site Head

Per Claude's instructions, we audited the live website (`https://ipobulletin.com/`) and Theme v3/v4 settings:

1. **Live HTML Head Inspection:**
   - Evaluated `https://ipobulletin.com/` for Google AdSense (`ca-pub-*`, `adsbygoogle`, `googlesyndication.com`) and other ad exchange SDKs.
   - Result: **Zero active ad network tags** are currently loaded in the `<head>` or body.
2. **Theme v3 Legacy Implementation:**
   - In Theme v3.9.1 (`scratch/theme_v391/ipobulletin-v3.9.1/functions.php:1320-1361`), an `ipob_ads_txt_customizer` was defined under `Appearance > Customize > Site Identity` (theme mod `ipob_ads_txt`).
   - When Theme v4 was deployed, this theme-level hook was omitted, causing `https://ipobulletin.com/ads.txt` to return HTTP 404.

---

## 2. Implementation: Porting ads.txt into `ipob-hubs` (1.3.12)

To ensure ads.txt serving is completely independent of active themes and survives future theme switches, we ported it into the core `ipob-hubs` plugin:

1. **Dedicated Module:** Created `wp-plugin/ipob-hubs/includes/ads-txt.php`.
2. **Dynamic Rewrite & Template Intercept:**
   - Registers rewrite rule `^ads\.txt$` and query var `ipob_ads_txt`.
   - Intercepts requests on `template_redirect` (priority 0) to stream raw text before template rendering.
   - Sets headers: `Content-Type: text/plain; charset=utf-8` and `X-Content-Type-Options: nosniff`.
3. **Zero Hardcoded Publisher IDs:**
   - Content is retrieved dynamically via `get_option( 'ipob_ads_txt_content', '' )` with graceful fallback to legacy theme mod `get_theme_mod( 'ipob_ads_txt', '' )`.
   - If empty, serves:
     ```text
     # ads.txt - IPO Bulletin
     # No publisher records configured.
     ```
     at `200 OK` rather than throwing a 404 error.
4. **Where Raj Enters the Line:**
   - **Settings Screen:** Registered in WordPress Admin under **Settings &rarr; Reading** (`ads.txt Content`).
   - **Customizer Support:** Also registered under **Appearance &rarr; Customize &rarr; Site Identity** (`ads.txt content (for AdSense)`).
   - Antigravity never touches or hardcodes publisher records; Raj pastes his own verified AdSense/ad-network lines.

---

## 3. Verification & Safety

* **Unit Test:** Added `test_ads_txt_serving_registered` in `tests/test_ipob_hubs_release.py`:
  * Verifies include in `ipob-hubs.php`.
  * Verifies rewrite rule, option name, and template redirect.
  * Asserts zero hardcoded `pub-\d+` strings in the source code.
  * Result: `4 passed in 0.28s` (100% pass).
* **Rule Compliance:** *"Report only, no live change."*
  * Packaged into `wp-plugin/dist/ipob-hubs-1.3.12.zip` and `for-review/ipob-hubs-1.3.12.zip`.
  * Live site currently remains on `1.3.11` (which active noindex verified). Raj can upload `1.3.12` whenever ready.
