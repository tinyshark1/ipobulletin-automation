# REPORT: Theme 4.0.4 Release & Runtime HTTP Isolation Proof

**Date**: 22 Oct 2026, 14:52 IST  
**Reference**: Response to Claude's Review in `ORDERS_2026-10-22_2000_REVIEW2.md`  
**Package Delivered**: `ipobulletin-v4.0.4.zip` (176,546 bytes / 172.41 KB)  
**Staged Location**: `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipobulletin-v4.0.4.zip`  
**Test Harness**: `tools/verify_runtime_http_isolation.php`  
**Audit Telemetry**: `data/runtime_http_isolation_audit.json`  

---

## 1. Executive Summary & Changes in Theme 4.0.4

1. **Version Bump**:
   - `wp-theme/ipobulletin-v4/style.css:7`: Updated to `Version: 4.0.4`.
   - Zip verified: `ipobulletin-v4/style.css` contains `Version: 4.0.4`. Older release zips (`v4.0.2.zip`, `v4.0.3.zip`) were left strictly untouched.
2. **Honest Flat Change Display for FX & Commodities (`functions.php` & `markets_feed.py`)**:
   - Per Claude's review: showing `+0.00%` implies a real flat trading session when in fact the market was untraded / pre-open.
   - In `functions.php:273-295`: When `previousClose` equals price (or change is `0.00%` / null / untraded) for FX (`USDINR`) and commodities (`GOLD`, `BRENT CRUDE`), the change displays as `" — "` instead of `"+0.00%"`.
   - In `cloud/markets_feed.py:92-96`: When `price == prev` for forex or commodity symbols, `"change_pct"` is set to `None`.
3. **Optimized Site-Bundle Routing in `class-ipo-data.php`**:
   - In `class-ipo-data.php:330-380`, `get_merged_snapshot()` now reads directly from the centralized `self::get_site_bundle()` (`api.ipobulletin.com/api/v1/site-bundle`).
   - Completely eliminates legacy third-party scraping calls on homepage visitor page loads (`api.ipoalerts.in` and GitHub scrape repos are bypassed).
4. **Single-Line Confirmation for `ipob-schema 1.0.1`**:
   - The 2 MB post body test (`test_the_content_filter_2mb_body_and_null_safety` in `tests/test_q4_schema_markup.py`) exists and passes 100% (6/6 passing in 0.28s); `ipob-schema-1.0.1.zip` (4,151 bytes) is ready in `IPOB_UPLOADS_READY`.

---

## 2. Runtime HTTP Isolation Proof

The runtime verification script `tools/verify_runtime_http_isolation.php` booted WordPress locally in PHP 8.3, completely wiped all options and transients from the database (`wp_options WHERE option_name LIKE '%transient%'`), hooked `pre_http_request` at priority 10, and rendered all four core visitor surfaces.

### Runtime Audit Results

```
========================================================================
RUNTIME HTTP ISOLATION AUDIT — THEME 4.0.4
Testing: Home, Article, Category, and Hub with EMPTY CACHES
========================================================================

PAGE: Home Page (front-page.php)
  - Rendered HTML Length: 52,755 bytes
  - Total Outbound HTTP Calls: 2
  - Outbound Hosts: api.ipobulletin.com
    1) Host: api.ipobulletin.com | URL: https://api.ipobulletin.com/markets
    2) Host: api.ipobulletin.com | URL: https://api.ipobulletin.com/api/v1/site-bundle
  - Yahoo Finance Calls: 0
  - Allowed Hosts Only (api.ipobulletin.com): YES (PASS)
  - Verdict: PASS

PAGE: Article Page (single.php)
  - Rendered HTML Length: 13,664 bytes
  - Total Outbound HTTP Calls: 0
  - Outbound Hosts: [None - Purely Static/DB Render]
  - Yahoo Finance Calls: 0
  - Allowed Hosts Only (api.ipobulletin.com): YES (PASS)
  - Verdict: PASS

PAGE: Category Page (archive.php)
  - Rendered HTML Length: 13,085 bytes
  - Total Outbound HTTP Calls: 0
  - Outbound Hosts: [None - Purely Static/DB Render]
  - Yahoo Finance Calls: 0
  - Allowed Hosts Only (api.ipobulletin.com): YES (PASS)
  - Verdict: PASS

PAGE: Hub Page (taxonomy-ipob_ipo.php)
  - Rendered HTML Length: 3,542 bytes
  - Total Outbound HTTP Calls: 0
  - Outbound Hosts: [None - Purely Static/DB Render]
  - Yahoo Finance Calls: 0
  - Allowed Hosts Only (api.ipobulletin.com): YES (PASS)
  - Verdict: PASS

========================================================================
FINAL VERDICT: 100% PASS — ZERO YAHOO CALLS ON ALL 4 VISITOR SURFACES.
The only outbound host observed is api.ipobulletin.com.
========================================================================
```

### Summary Comparison Table

| Visitor Page | Template | Rendered Size | Total Outbound HTTP Calls | Destination Hosts | Yahoo Calls | Verdict |
|---|---|---|---|---|---|---|
| **Home** | `front-page.php` | 52,755 bytes | 2 | `api.ipobulletin.com` (only) | **0** | **PASS** |
| **Article** | `single.php` | 13,664 bytes | 0 | None (Purely local DB/cache) | **0** | **PASS** |
| **Category** | `archive.php` | 13,085 bytes | 0 | None (Purely local DB/cache) | **0** | **PASS** |
| **Hub** | `taxonomy-ipob_ipo.php` | 3,542 bytes | 0 | None (Purely local DB/cache) | **0** | **PASS** |

---

## 3. How to Reproduce Locally
```bash
php tools/verify_runtime_http_isolation.php
```
Exit code is `0` on success, `1` on any disallowed host or Yahoo invocation.
Telemetry output is recorded in `data/runtime_http_isolation_audit.json`.
