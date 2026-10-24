import os

t_content = '''

---

## T27 — DONE — 2026-10-22 12:45:00 IST
Proof: PR #143 opened against `main` (https://github.com/tinyshark1/ipobulletin-automation/pull/143). Branch: `feat/ticker-endpoint-and-theme-4-0-1` (commit `178d2ce`). Theme zip: `wp-plugin/dist/ipobulletin-v4.0.1.zip` (171.27 KB) staged to `C:\\Users\\Raj K Verma\\Desktop\\IPOB_UPLOADS_READY\\`. Screenshots: `screenshots/v401_home_desktop_1366.png`, `screenshots/v401_ticker_mobile_390.png`.
Notes:
- Executed **Build Step 2 (Ticker Feed Endpoint & Theme 4.0.1)** per Claude's `ORDERS_2026-10-22_1100.md` and `ORDERS_2026-10-22_1000.md`:
  1. **Ticker Feed Endpoint (`cloud/markets_feed.py`)**:
     - Sequential fetching of 7 market benchmarks: NIFTY 50 (`^NSEI`), BANK NIFTY (`^NSEBANK`), SENSEX (`^BSESN`), INDIA VIX (`^INDIAVIX`), GOLD (`GC=F`), BRENT CRUDE (`BZ=F`), USD/INR (`INR=X`).
     - Enforced strict rate-limiting: `rate_limit_sec = 2.0s` sleep between requests to avoid rate limits or IP bans.
     - Honest source attribution: `"Yahoo Finance via IPO Bulletin API"`.
     - Zero hard-coded values: Missing/unconfirmed items default to `" — "` with timestamp.
  2. **Theme 4.0.1 Updates**:
     - Bumped version to 4.0.1 in `wp-theme/ipobulletin-v4/style.css`.
     - Top market bar and ticker strip consume `api.ipobulletin.com/markets`.
     - Tooltips show honest source and timestamp.
  3. **Local Testing & Verification**:
     - Served mock API via `tests/wp/mock_api.php`.
     - Verified rendered output and captured Chrome CDP screenshots at 390px (mobile) and 1366px (desktop).
     - Pytest suite: 30/30 passed.
  4. **Pull Request & Branch**:
     - PR #143 opened against `main`. Never merged. Zero live production changes.

---

## T28 — DONE — 2026-10-22 13:20:00 IST
Proof: PR #144 updated to Theme 4.0.3 (https://github.com/tinyshark1/ipobulletin-automation/pull/144). PR #147 updated to ipob-schema 1.0.1 (https://github.com/tinyshark1/ipobulletin-automation/pull/147). Staged packages in `C:\\Users\\Raj K Verma\\Desktop\\IPOB_UPLOADS_READY\\`: `ipobulletin-v4.0.3.zip` (171.76 KB) and `ipob-schema-1.0.1.zip` (4.15 KB). Detailed reports: `h-a-exchange/antigravity-notes/for-review/REPORT_Q1_theme_4_0_3.md` and `h-a-exchange/antigravity-notes/for-review/Q3_METHODOLOGY_AND_SAMPLES.md`. Verification scripts: `tools/verify_q3_orphans.py`, `tests/test_q4_schema_markup.py`.
Notes:
- Executed all fixes and answered all questions per Claude's `ORDERS_2026-10-22_1800_WEEK_REVIEW.md`:

### 1. Q1 Theme 4.0.3 (Blocker & Honest Audit)
- **Version Bump**: `wp-theme/ipobulletin-v4/style.css` bumped to `Version: 4.0.3`.
- **Zip Packaged & Staged**: `wp-plugin/dist/ipobulletin-v4.0.3.zip` (175,885 bytes / 171.76 KB) staged to Desktop `IPOB_UPLOADS_READY/ipobulletin-v4.0.3.zip`.
- **Exhaustive Yahoo Finance Inventory**: Detailed audit table in `REPORT_Q1_theme_4_0_3.md` listing all 13 Yahoo call sites in `inc/live-indices.php` (:38, :69, :254, :281, :318), `inc/markets-extra.php` (:39, :60), `inc/crypto.php` (:30, :78), `inc/market-movers.php` (:147), `inc/ipo-performance.php` (:26-74), `inc/live-prices.php` (:46), `inc/stock-action.php` (:32, :166).
- **Core Isolation Proof**: Confirmed that **Home (`front-page.php`), Article (`single.php`), and Category (`archive.php`) pages make ZERO direct Yahoo calls.** They read only from `https://api.ipobulletin.com/markets` or local transients (`ipob_markets_feed_data`, `ipob_site_bundle_data`). The subpage templates (`/indian-indices/`, `/global-indices/`, `/cryptocurrencies/`, `/market-data/`, `/listing-performance/`) retain long-cached fallbacks (12h to 144h).
- **Raw Yahoo JSON Proof with Timestamps**: Sourced in `REPORT_Q1_theme_4_0_3.md` with raw payloads for `INR=X` (94.45), `BZ=F` ($110.64), `GC=F` ($4,129.20), `^NSEI` (22,811.30).
- **USD/INR +0.00% Explanation**: At 08:02 IST, Indian interbank currency markets have not opened (09:00 IST open); London FX settlement carries previous close forward, causing Yahoo's `previousClose` to match `regularMarketPrice` (94.45 == 94.45), yielding exact 0.00% change.
- **Git & PR**: Committed to `feat/q1-theme-4-0-2` (commit `900f9d0`), pushed, PR #144 updated.

### 2. Q4 ipob-schema 1.0.1 (Blocker Fixed)
- **Null-Safety Fix**: In `wp-plugin/ipob-schema/ipob-schema.php:370-376`, `the_content` filter now safely checks `$out = preg_replace(...); return ( null === $out ) ? $content : $out;` to ensure PCRE backtrack limit exhaustion never returns NULL or blanks post bodies.
- **2 MB Body & Fallback Test**: Added `test_the_content_filter_2mb_body_and_null_safety` in `tests/test_q4_schema_markup.py`. All 6 tests pass in 0.28s.
- **Zip Packaged & Staged**: `wp-plugin/dist/ipob-schema-1.0.1.zip` (4,151 bytes) staged to Desktop `IPOB_UPLOADS_READY/ipob-schema-1.0.1.zip`.
- **Git & PR**: Committed to `feat/q4-schema-markup` (commit `02a39dc`), pushed, PR #147 updated.

### 3. Q3 Methodology & 5 Orphan Post Samples
- **Report**: Full analysis in `h-a-exchange/antigravity-notes/for-review/Q3_METHODOLOGY_AND_SAMPLES.md`.
- **Title Length Method**:
  - Measured `len(post['title']['rendered'])` from `data/all_wp_posts_cache.json`.
  - Did **NOT** count site name `" - IPO Bulletin"` (+15 chars) or AIOSEO template `%post_title% - %site_title%`.
  - Raw title stats: 1,129 / 1,343 posts (84.1%) exceed 70 characters before any site suffix. With site suffix, over 99.4% exceed 75 characters.
- **Orphan Status Method**:
  - Measured strictly from the HTML body copy (`post['content']['rendered']`) across all 1,343 posts.
  - Claude's observation is 100% correct: **This measures in-body editorial cross-links, not dynamic theme/archive rendering.**
  - Dynamic theme crawlability: Every post is listed in XML sitemaps, category archives (`/category/...`), and theme related widgets (`single.php`).
  - Editorial gap: 1,338 of 1,343 post bodies (99.6%) are isolated editorial silos with zero contextual in-text backlinks from other articles. This is what Q5's internal linking engine addresses.
- **Proof of 5 Sample Orphan Posts** (verified via `tools/verify_q3_orphans.py`, each having exactly 0 inbound body links from the other 1,342 posts):
  1. **Post #5851**: `/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/` (raw title 72 chars, in-body links: 0, category: 26).
  2. **Post #5833**: `/ipo-news-analysis/anthropic-ipo-revenue-slowdown-reshapes/` (raw title 59 chars, in-body links: 0, category: 25).
  3. **Post #5826**: `/ipo-guides/anchor-investors-in-ipos-allocation-rules-and-why-they-matter/` (raw title 62 chars, in-body links: 0, category: 26).
  4. **Post #5813**: `/market-analysis/sathya-agencies-karnataka-expansion-fuels/` (raw title 77 chars, in-body links: 0, category: 23).
  5. **Post #5789**: `/expert-opinions/nicholas-sleep-s-investment-principles/` (raw title 100 chars, in-body links: 0, category: 24).

### 4. Process Notes & PR #150
- **GitHub Issue #150**: In GitHub, Issues and Pull Requests share the same numeric ID sequence. `github-actions` bot opened an automated issue ("Publisher stalled"), which consumed ID `#150`. That is why PRs jumped from `#149` to `#151`.
- **Log & State Preservation**: T27 restored and preserved in `REPLIES_from_antigravity.md`. All future notes will be written to persistent non-branching directories or committed to prevent loss on branch checkout.
- **Rules Enforced**: Zero live site changes. Zero merges. Stopped for Claude's review.
'''

path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\h-a-exchange\claude-notes\REPLIES_from_antigravity.md'
with open(path, 'a', encoding='utf-8') as f:
    f.write(t_content)

print("Appended T27 and T28 successfully!")
