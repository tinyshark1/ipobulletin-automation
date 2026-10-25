# N26 Implementation Report: API Cleaning & Core4 Fixes

**Date**: 26 October 2026  
**Branch**: `hermes/n27` (sequentially addressing N26 then N27)

---

## 1. Core4 Engineers Root Cause Analysis

**Root Cause**:
In `tools/push_ipo_data.py`, `merge_api_and_cache()` constructed the `ipo_by_key` map exclusively from `api_bundle.get("upcoming")`. The upstream API placed Core4 Engineers (API ID 152) solely in the `gmp` bucket with `open_date: null` and `close_date: null`, omitting it entirely from `upcoming`. Because Core4 was absent from `upcoming` and missing from `ipoguru_cache.json`, `ipo_by_key` never indexed it, resulting in 0 matches in the pushed `ipos` feed. Furthermore, when an API row lacked dates, previous logic lacked a mechanism to preserve known good dates already published to the bridge.

**Remediation**:
1. **Cross-Bucket Mirroring**: Any company indexed in `gmp_by_key` that is absent from `ipo_by_key` is automatically mirrored into `ipo_by_key` as a valid IPO row (with GMP fields stripped).
2. **Keep Last Known Good**: `fetch_current_bridge()` reads the public bridge (`GET /wp-json/ipob/v1/ipo-data`, timeout 10s). When the bridge already holds dates, lot size, or issue size for a company (such as Core4's open `2026-10-23`, close `2026-10-27`, lot `1200`, size `54.82`), those known good values populate empty fields in the incoming row and survive the push.
3. **Status Re-Derivation**: Upon merging known dates, `derive_status()` executes against IST clock, correctly re-deriving Core4's status to `"open"`.

---

## 2. Row Statistics & Cleaning Audit

### Input vs Output Counts (Live API Run)
- **Raw API Input**:
  - `upcoming`: 40 rows
  - `gmp`: 38 rows
- **Rows Dropped During Cleaning**:
  - `upcoming`: 3 dropped by name validation (ID 119 `₹0`, ID 121 `₹1`, ID 94 `Acme Universal Safezone 9`) + 2 deduplicated.
  - `gmp`: 2 dropped by exclusion list (ID 16 `National Stock Exchange of India Limited`, ID 36 `Rays of Belief Limited- For Profit Social Enterprise (FPSE)`) + 4 deduplicated.
- **Cleaned Output**:
  - `gmp`: 32 rows
  - `ipos`: 54 rows (35 cleaned upcoming + 19 mirrored from GMP bucket)
  - `pipeline`: 40 dateless upcoming rows tagged with `"pipeline": true`
- **Rejects Log**: Fully detailed in `n26/REJECTED_ROWS.md`.

---

## 3. Stale Closed Rows Reported for API Remediation

Per N26 §4, closed issues with no listing date and a `close_date` older than 10 days are excluded from "Recently closed" at render time (`ipob_issue_status()` returns `'Closed'`). The following rows are reported for API data fix:

| API ID | Company Name | Close Date | Listing Date | Subscription | API Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **111** | SMC Global Securities Limited | 2026-10-09 | `null` | `null` | Closed >16 days ago; listing date missing |
| **125** | Grace Cancer Foundation - ZCZP | 2026-10-09 | `null` | `null` | Closed >16 days ago; listing date missing |

---

## 4. Theme & Plugin Enhancements

1. **GMP History Zero-Quote Filtering**:
   - `ipob_gmp_history()` in `wp-theme/ipobulletin-v4/functions.php` filters out any history item where `gmp <= 0` or empty.
   - `taxonomy-ipob_ipo.php` completely hides the "GMP history (unofficial)" card when no quote with `gmp > 0` exists.
2. **Dangling Comma Neutralization on `/open-ipos/`**:
   - `ipob_editor_intro()` in `functions.php` rewrites the opening lead into a clean sentence: `"Live tracker for Currently Open Indian IPOs across NSE and BSE (Mainboard & SME). Automatically updated as bidding windows open and close."` with no dangling comma and no dangling list reference.
3. **Upcoming Page Pipeline Block**:
   - `page-upcoming-ipos.php` separates scheduled issues (with an `open_date`) from dateless pipeline issues.
   - Main table shows only scheduled issues.
   - Pipeline issues render in a collapsed `<details>` accordion `"Pipeline (dates not announced)"`, capped at 15 items, excluded from main counts.
4. **Scheduler Safety in `push_ipo_data.py`**:
   - **Shrink Guard**: If `new_total < 0.5 * current_bridge_total`, execution prints `"[IPO DATA] refusing shrink: new rows ... < 50% of current ..."` and exits 0.
   - **Network Error**: Any non-200 response from WordPress POST exits non-zero (code 1) with HTTP status in output.
   - **Credential Protection**: `WORDPRESS_APP_PASSWORD` is never printed or logged.
