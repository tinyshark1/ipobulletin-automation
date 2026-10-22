# Runtime HTTP Isolation Audit Report — IPO Bulletin Theme 4.0.5
**Date**: 2026-10-22 15:47 IST  
**Environment**: Local WordPress 6.8-alpha sandbox with SQLite, Theme `ipobulletin-v4` active  
**Test Harness**: `tools/verify_runtime_http_isolation.php` (retained in repository)  
**Execution Condition**: All options and transients wiped (`DELETE FROM options WHERE option_name LIKE '%transient%' OR option_name LIKE 'ipob_%'`), empty cache, zero cached data in memory.  
**Interception Method**: `pre_http_request` WordPress filter hook logging every outbound request before transmission.

---

## 1. Summary of Changes in Theme 4.0.5
1. **Version Bump**: Bumped to `Version: 4.0.5` in `wp-theme/ipobulletin-v4/style.css`.
2. **Reversion of Unrequested Block**: Completely removed lines 332-383 in `wp-theme/ipobulletin-v4/inc/class-ipo-data.php` (`get_merged_snapshot` site-bundle override). Restored multi-source snapshot with community GMP sources and unofficial disclosures intact.
3. **Flat Change Display for FX & Commodities**: Preserved from Theme 4.0.4 in `wp-theme/ipobulletin-v4/functions.php:273-301`. When `previousClose == price` (or flat `0.00%`) for `USDINR`, `GOLD`, and `BRENT CRUDE`, change renders as `" — "` instead of misleading `"+0.00%"`.
4. **Release Package**: Packaged as `ipobulletin-v4.0.5.zip` with **exact recorded size: 176,073 bytes (171.95 KB)**. Staged in `wp-plugin/dist/` and `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\`. Older releases (`v4.0.2`, `v4.0.3`, `v4.0.4`) left strictly untouched.

---

## 2. Runtime HTTP Isolation Audit Results

| Template Surface | File Tested | Total Outbound Calls | Hosts Called | Yahoo Finance Calls | Status |
| :--- | :--- | :---: | :--- | :---: | :---: |
| **Home** | `front-page.php` | 2 | `api.ipobulletin.com` (`/markets`, `/api/v1/site-bundle`) | **0** | **PASS** |
| **Article** | `single.php` | 0 | None (purely static/DB render) | **0** | **PASS** |
| **Category** | `archive.php` | 0 | None (purely static/DB render) | **0** | **PASS** |
| **Hub** | `taxonomy-ipob_ipo.php` | 0 | None (purely static/DB render) | **0** | **PASS** |

### Detailed Breakdown

#### A. Home Page (`front-page.php`)
- **Rendered HTML Size**: 52,790 bytes
- **Total Requests**: 2
- **Requests Observed**:
  1. `https://api.ipobulletin.com/markets` (ticker data)
  2. `https://api.ipobulletin.com/api/v1/site-bundle` (pulse cards)
- **Direct Yahoo Calls**: **0**
- **Disallowed Hosts**: **None**

#### B. Article Page (`single.php`)
- **Rendered HTML Size**: 13,664 bytes
- **Total Requests**: 0
- **Direct Yahoo Calls**: **0**

#### C. Category Page (`archive.php`)
- **Rendered HTML Size**: 13,085 bytes
- **Total Requests**: 0
- **Direct Yahoo Calls**: **0**

#### D. Hub Page (`taxonomy-ipob_ipo.php`)
- **Rendered HTML Size**: 3,542 bytes
- **Total Requests**: 0
- **Direct Yahoo Calls**: **0**

---

## 3. Final Verdict
**100% PASS** — Zero Yahoo Finance calls occur on any core visitor surface (Home, Article, Category, Hub). The only outbound destination reached is `api.ipobulletin.com`.
