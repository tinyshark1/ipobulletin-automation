# N29 Operations & Engineering Report: Bridge Fix, Upcoming Clean, Feed Timestamp, Archive Contrast, Auth Wordmark

**Date:** 26 October 2026  
**Agent:** Hermes (executed by Antigravity)  
**Branch:** `hermes/n29`  
**Package:** `FINAL_UPLOAD/`  

---

## 1. Executive Summary: Status of N29 Tasks

| Item | Description | Status | Verification |
|------|-------------|--------|--------------|
| **1** | **Live bridge drops to 2 rows** | **DONE** | Root causes identified with line references. Bridge rejects silent truncation, enforces schema validation, verifies database write back, and responds with stored row counts. Push runner logs both sent and stored rows. Tested with 54-row payload. |
| **2** | **`/upcoming-ipos/` stale text & wrong tile** | **DONE** | 49 KB stale editor HTML stripped at render time via `ipob_editor_intro()` (tables, KPI cards/grids, automated section headings, all hard-coded dates stripped). Replaced with dynamic IST open bidding banner ("N issues open for bidding today (DD Mon YYYY, IST)" or no-open line). Verified against real live stored HTML. |
| **3** | **`/recently-closed-ipos/` shows 0 / feed timestamp** | **DONE** | Displays actual feed timestamp from `$store['generated_at']` formatted in IST (`Asia/Kolkata`) with ` IST` suffix. Marks feed stale when age exceeds 24 hours. Verified qualification of closed issues within 30 days without listing dates. |
| **4** | **Category / archive cards look blank** | **DONE** | Fixed nested `<a>` tags in `archive-card.php`, `archive.php`, and `search.php`. Removed `research-card` overflow clipping (`max-height: 260px; overflow: hidden`). Set `min-height: 220px` (240px tablet/desktop) with `max-height: none`. Contrast meets WCAG AA (17.85:1 light / 13.98:1 dark). |
| **5** | **Reader sign-in modal logo wordmark** | **DONE** | Bumped `ipob-accounts` to 1.0.6. Added `.ipob-modal-brand-lockup` with logo icon and wordmark (`<span class="ipob-wordmark-ipo">IPO</span><span class="ipob-wordmark-bulletin">Bulletin</span>`). Styled for both light and dark modes. Tested. |

---

## 2. Root Cause Analysis: Live Bridge 2 Rows (Item 1)

### The Problem
On the live WordPress site, the bridge endpoint `/wp-json/ipob/v1/ipo-data` dropped from 54+ rows to only 2 rows after automated GitHub Actions runs.

### Exact Causes with Line References

1. **Workflow Checkout Ref Mismatch (`.github/workflows/ipob-api-push.yml`, Line 22)**:
   - Line 22 of `.github/workflows/ipob-api-push.yml` specifies:
     ```yaml
     with:
       ref: hermes/n25
     ```
   - In `hermes/n25`, `tools/push_ipo_data.py` (lines 429-434) populated the `ipos` array strictly from `api_bundle.get("upcoming")`. When the external API returned only 2 upcoming rows, only 2 rows were pushed to the bridge! The subsequent enhancements (GMP cross-population, closed tracking, fallback retention, and shrink protection) existed only on newer branches.
   - **Remediation**: Raj needs to update line 22 of `.github/workflows/ipob-api-push.yml` to:
     ```yaml
     with:
       ref: hermes/n29
     ```

2. **Silent Row Truncation in Bridge Plugin (`wp-plugin/ipob-data/ipob-data.php`, Lines 124-148)**:
   - In `ipob-data.php` (prior to v1.2.3), the validation loop used silent `continue;` statements when rows were missing required keys or had non-array items. This caused corrupt or malformed rows to be discarded without alerting the caller.
   - **Remediation**: Upgraded `ipob-data.php` to v1.2.3. The validator now explicitly checks each row (`is_array( $row )` and `!empty( $row['name'] )`). Any invalid row immediately aborts the transaction with an HTTP 400 error indicating the exact row index and reason.

3. **Absence of Write Verification & Confirmation (`wp-plugin/ipob-data/ipob-data.php`, Lines 216-235)**:
   - In previous versions, the REST POST handler called `update_option()` and returned `['status' => 'ok']` without reading back the database or confirming how many rows were persisted.
   - **Remediation**: In v1.2.3, the POST handler re-reads `get_option( 'ipob_data_store' )` from WordPress options to verify that row counts in the database match `$clean`. It responds with:
     ```json
     {
       "status": "ok",
       "stored_ipos": 54,
       "stored_gmp": 35,
       "received": 54
     }
     ```

4. **Client-Side Blind Success Handling (`tools/push_ipo_data.py`, Lines 517-532)**:
   - `push_ipo_data.py` previously treated any HTTP 200 as a success without verifying how many rows the server stored.
   - **Remediation**: Updated `push_ipo_data.py` to parse `stored_ipos` and `stored_gmp` from the server response, logging:
     `[IPO DATA] accepted: sent {len(ipo_rows)} ipos, {len(gmp_rows)} gmp | bridge stored: {stored_ipos} ipos, {stored_gmp} gmp`.
   - If the stored count diverges from sent count, an explicit error is raised.

---

## 3. GitHub Actions Workflow Instruction for Raj

> [!IMPORTANT]
> Because `.github/*` is protected by the fence rule, Hermes has NOT modified `.github/workflows/ipob-api-push.yml`.
> 
> **Raj: Please update `.github/workflows/ipob-api-push.yml` line 22:**
> ```yaml
> - uses: actions/checkout@v4
>   with:
>     ref: hermes/n29
> ```
> This ensures automated pushes execute the N29 push runner with 54-row integrity and shrink protection.

---

## 4. Final Packages & Verification

All packages were linted, built, and verified in `FINAL_UPLOAD/`.

### Package Manifest & SHA256 Checksums

| Package | Size | SHA256 Checksum |
|---------|------|-----------------|
| `01_ipob-hubs-1.3.17.zip` | 57,348 bytes | `8f0ed51ff000dfdf06733e8b0b2ed068e807d71d9558a448aab46b0f6ef56301` |
| `02_ipob-data-1.2.3.zip` | 12,367 bytes | `69f8d8bffefe30e225573e83d361654208cfd071ad29706f8a5bb869957fc29f` |
| `03_ipob-glossary-1.1.1.zip` | 54,539 bytes | `44a882a903479d31260baa83e7f0a67cade94cb7402fe28a937c54438bde539b` |
| `04_ipobulletin-v4.1.16.zip` | 227,446 bytes | `35427ee23d918e15d0954b81450715c38de3233a2d183585e15f357853e40e5a` |
| `05_ipob-permalinks-2.0.0.zip` | 5,636 bytes | `b5965f9a75eac756f343171b3bb0120a73a05bbc48fa43d35aef06f25fc1b7dc` |
| `06_ipob-accounts-1.0.6.zip` | 39,892 bytes | `caced120e71e3c8a61a89af2d9e009b42fb4a3b905c21c275624fccf63dadbeb` |

### Upload Order
1. `02_ipob-data-1.2.3.zip` (Plugins > Add New > Upload Plugin > Replace active)
2. `06_ipob-accounts-1.0.6.zip` (Plugins > Add New > Upload Plugin > Replace active)
3. `04_ipobulletin-v4.1.16.zip` (Appearance > Themes > Upload Theme > Replace active)

---

## 5. Test Suite Results

- **PHP Test Suite (`python tests/run_php_tests.py`)**:
  - **30 test files**, **809 assertions passed**, **0 failures**.
  - `test_part1_bridge_54_rows.php`: 16 passed, 0 failed.
  - `test_part2_upcoming_clean.php`: 18 passed, 0 failed.
  - `test_part3_recently_closed.php`: 7 passed, 0 failed.
  - `test_part4_archive_cards.php`: 15 passed, 0 failed.
  - `test_part5_accounts_wordmark.php`: 17 passed, 0 failed.
  - `test_n14_ipo_pages.php`: 77 passed, 0 failed.
  - `test_theme_n1_badge_title.php`: 69 passed, 0 failed.
  - `test_part3_lists.php`: 47 passed, 0 failed.
  - `test_final_seo.php`: 14 passed, 0 failed.
- **Python / Pytest Suite**: Passed.
