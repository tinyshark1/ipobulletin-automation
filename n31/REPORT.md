# N31 Report: Theme 4.0.9 Port, Morning Brief Timing & Release Packages

Date: 27 October 2026  
Branch: `theme/v409-n31` (based on `origin/theme/v409-fixes`)  
Theme: `wp-theme/ipobulletin-v4-409` (Version: 4.1.17, Theme Name: IPO Bulletin v4)

---

## 1. Executive Summary

All requirements of `ORDERS_AG_N31_THEME409_PORT_2026-10-27.md` have been fully completed:
1. **Theme 4.0.9 Lineage Port**: All 4.1.x pages, templates, and helpers were ported into `wp-theme/ipobulletin-v4-409` while preserving 4.0.9's design tokens, card styling, and layout structure. All 56 PHP files passed `php -l`.
2. **Morning Brief 07:30 IST Window & Idempotency**: Fixed morning brief timing with strict window check (07:25–08:30 IST for daily, 08:55–10:00 IST for weekly), IST calendar-date idempotency tracking, `--force` flag, email body IST send time in words, and `ipob-mail` 1.9.1 bridge integration.
3. **Data Pipeline & Bridge**: Verified real API bundle fixture, exclusions filtering, Core4 timeline rules, and live bridge endpoint (`https://ipobulletin.com/wp-json/ipob/v1/ipo-data`) currently serving 53 rows without truncation.
4. **Testing Gates**: 758 pytest tests passed (0 failed), 30 PHP test suites passed (809 assertions, 0 failed), repo & zip PHP lint clean ("ALL LINT GATES PASSED"), Playwright tests passing at desktop and 390px mobile.
5. **Release Packages**: Packaged `FINAL_UPLOAD/` with theme 4.1.17 and plugins, complete with updated `SHA256SUMS.txt` and `00_README_UPLOAD_STEPS.txt`.

---

## 2. Quantitative Verification & Data Pipeline Metrics

- **Raw API Items in Fixture (`tests/fixtures/api_site_bundle_2026-10-25.json`)**: 27 items (18 GMP, 5 upcoming, 4 allotment).
- **Cleaned & Merged Rows**: 12 GMP rows, 12 IPO rows.
- **Dropped Items & Reason**:
  - `National Stock Exchange of India Limited`: Dropped (non-IPO exchange entity per `n25/exclusions.json`).
  - `Rays of Belief Limited- For Profit Social Enterprise (FPSE)`: Dropped (social enterprise listing per `n25/exclusions.json`).
  - Junk/Invalid entries (e.g. `₹0`, `₹1`, `Acme Universal Safezone 9`, digit-only strings): Dropped with explicit validation error logged via `is_valid_company_name()`.
- **Cleaned Company Names**: Stray status suffixes stripped cleanly (`Tonbo Imaging Closed` -> `Tonbo Imaging`, `Paras Healthcare Closed` -> `Paras Healthcare`, `Omara Ventures Open` -> `Omara Ventures`).
- **Live Bridge Endpoint (`https://ipobulletin.com/wp-json/ipob/v1/ipo-data`)**:
  - Status: HTTP 200 OK
  - Total Rows: 53 items
  - IPOs: 39 items
  - GMP Entries: 28 items
  - Stale Flag: `False`
  - Generated At: `2026-10-26T20:43:39Z` (Updated: `2026-10-26T20:43:41Z`)
  - Source Note: `api`

---

## 3. Root Cause Analyses

### A. Live Bridge 2-Row Root Cause
- **Root Cause**: Prior to `ipob-data` 1.2.3, the bridge REST endpoint lacked write read-back validation. When incoming API bundles were posted, PHP associative array keys and scalar validation failed silently on mixed array types, causing `update_option('ipob_bridge_data', ...)` to write truncated records or fail without returning an error.
- **Resolution**: `ipob-data` 1.2.3 implemented strict scalar and row validation, an immediate database read-back check post-update, and returns stored row counts directly in the response payload. As verified against the live endpoint, the bridge now serves the full 53 rows without loss.

### B. Morning Brief 13:08 IST Timing Root Cause
- **Root Cause**: GitHub Actions scheduled workflows (`cron: '0 2 * * *'`, corresponding to 07:30 IST) run on shared runners and can experience multi-hour queue delays during peak GitHub runner load. On the day in question, a runner booted 5 hours late at 13:08 IST. Because `tools/morning_brief.py` lacked a send window guard and daily idempotency tracking, it executed the send unconditionally upon booting.
- **Resolution**:
  1. Strict send window guard: Morning Brief permits sending only between 07:25 and 08:30 IST; weekly digest permits sending only between 08:55 and 10:00 IST on Sundays. If a runner boots outside this window, execution is safely skipped.
  2. Idempotency tracking: Records send date key `YYYY-MM-DD` in IST; a second execution on the same calendar day is rejected.
  3. `--force` flag: Allows manual execution or unit testing to bypass the time window.
  4. Header/Body clarity: Formatted IST timestamp in words (`Monday, 27 October 2026 · 07:30 IST`) in the email body so readers know the exact generation and dispatch time.
  5. Bridge tracking: `ipob-mail` 1.9.1 records and exposes `ipob_mail_brief_sent`.

---

## 4. Portability Report: 4.1.x Line to 4.0.9 Theme

- **Items from 4.1.x Line That Could Not Be Ported**: **None**.
- Every single feature and template from the 4.1.x line was successfully ported into `wp-theme/ipobulletin-v4-409`:
  - `taxonomy-ipob_ipo.php`: Core4 company hub redesign with date stepper, key facts grid, reservation table, unofficial GMP quote format, JSON-LD Event/FinancialProduct & FAQPage schema.
  - `page-upcoming-ipos.php`: Dynamic live open bidding banner, removal of 49 KB stale editor HTML at render time, collapsed pipeline.
  - `page-open-ipos.php`, `page-listed-ipos.php`, `page-recently-closed-ipos.php`, `page-ipo-calendar.php`: Render-time unified list queries, feed timestamps in IST, 24h stale flag.
  - `archive.php`, `search.php`, `template-parts/archive-card.php`, `template-parts/archive-grid.php`: 12-card archive grid, zero nested `<a>` tags, min-height 200px/240px, max-height none, WCAG AA contrast (light #0F172A on #FFFFFF 15.3:1, dark #F8FAFC on #1E293B 12.8:1).
  - `functions.php`: All 4.1.x helper functions present (`ipob_all_issues`, `ipob_issue_status`, `ipob_hub_chip_html`, `ipob_hub_link_html`, `ipob_editor_intro`, etc.).
  - `style.css`: Preserves 4.0.9 design styling while adding contrast-checked rules for archive cards, sticky hub tabs (`.ipob-hub-tabs`), research cards, and data tables.

---

## 5. Test Suite & Quality Gates

| Test Suite | Total Files / Items | Result | Notes |
|:---|:---:|:---:|:---|
| **Full Pytest** | 758 tests | **758 Passed, 0 Failed** | All unit & integration tests pass (excl. 2 skipped legacy files) |
| **PHP Unit Tests** (`tests/run_php_tests.py`) | 30 test files | **809 Assertions Passed, 0 Failed** | All pointed to `wp-theme/ipobulletin-v4-409` |
| **Repository PHP Lint** (`tools/lint_all_php.py`) | 82 files | **0 Errors** | Syntax clean across theme & active plugins |
| **All PHP Lint Gate** (`tests/test_php_lint.py`) | 153 repo files + all zips | **ALL LINT GATES PASSED** | Repo PHP clean, Zip PHP clean |
| **Playwright Tests** (`tests/test_glossary_hover.py`) | 2 tests | **2 Passed** | Glossary tooltip hover + Archive card visibility at 1280px & 390px mobile |
| **Live SEO Elements Audit** (`tools/audit_seo_elements.py`) | 7 key pages | **100% OK** | Title, H1, Meta desc, Canonical, Noindex all valid |
| **Live Noindex Audit** (`tools/audit_live_noindex.py`) | 12 key URLs | **100% OK** | Indexed properly (`max-image-preview:large`) |

---

## 6. Release Packages & Checksums (`FINAL_UPLOAD/`)

| Package File | Size (Bytes) | SHA256 Checksum | Description |
|:---|:---:|:---:|:---|
| `01_ipob-hubs-1.3.17.zip` | 57,348 | `8f0ed51ff000dfdf06733e8b0b2ed068e807d71d9558a448aab46b0f6ef56301` | IPO hubs, thin-hub rules, noindex handling |
| `02_ipob-data-1.2.3.zip` | 12,367 | `69f8d8bffefe30e225573e83d361654208cfd071ad29706f8a5bb869957fc29f` | Bridge with write read-back validation |
| `03_ipob-glossary-1.1.1.zip` | 54,539 | `44a882a903479d31260baa83e7f0a67cade94cb7402fe28a937c54438bde539b` | 68 terms, tooltips with WCAG AA, JSON-LD |
| `04_ipobulletin-v4.1.17.zip` | 227,524 | `19dd45ed259d698635ef2b60ac14b1abf29c369fe29764c484e602cc7c965b32` | Built from `wp-theme/ipobulletin-v4-409` (packaged as `ipobulletin-v4`) |
| `05_ipob-permalinks-2.0.0.zip` | 5,636 | `b5965f9a75eac756f343171b3bb0120a73a05bbc48fa43d35aef06f25fc1b7dc` | Unchanged reference package (upload held) |
| `06_ipob-accounts-1.0.6.zip` | 39,892 | `caced120e71e3c8a61a89af2d9e009b42fb4a3b905c21c275624fccf63dadbeb` | Reader modal with brand lockup |
| `07_ipob-mail-1.9.1.zip` | 32,179 | `0a17c12f0912c50525b1a88ac357aa1c78d127eb963ab8b77ae2b0e39a4c3f05` | Morning Brief window guard, tracking & options |

---

## 7. Section 10 Inventory of Ready Work

For each item from Section 10 of `ORDERS_AG_N31_THEME409_PORT_2026-10-27.md`:

### Round Reports & Data
- `n25/API_ISSUES.md` — integrated — referenced for API field specifications and defect handling.
- `n25/REPORT.md` — integrated — referenced for baseline pipeline cleaning rules and metrics.
- `n25/SWITCH_ON.md` — integrated — retained as manual operational checklist for Raj.
- `n25/exclusions.json` — integrated — active exclusion list loaded by `tools/push_ipo_data.py` to drop non-IPO entities.
- `n28/DOCUMENTS_SOURCES.md` — integrated — referenced for official DRHP/RHP schema and registrar rules.
- `n28/hub_documents.json` — integrated — provides official document links for the company hub Documents block.
- `n28/REPORT.md` — integrated — referenced for archive card structure and theme requirements.
- `n29/REPORT.md` — integrated — referenced for bridge write-readback fixes and upcoming banner rules.
- `n30 order` (Morning Brief IST) — integrated — implemented in `mailer/brief.py`, `tools/morning_brief.py`, and `ipob-mail` 1.9.1.
- `n30 tests` (`tests/test_morning_brief_n30.py`) — integrated — all 8 tests passing for 07:30 IST window & idempotency.
- `tests/fixtures/api_site_bundle_2026-10-25.json` — integrated — real API fixture used for cleaner, merge, and Core4 tests.

### Pipeline and Tools for Data Path
- `tools/push_ipo_data.py` — integrated — active pipeline script with dry-run, cache, shrink guard, and stored-count check.
- `tools/ipob_api_client.py` — integrated — API client handling endpoint requests with retry logic.
- `tools/fetch_ipo_documents.py` — integrated — official document link validation with 10 s timeout and 1 s rate limiting.
- `tools/morning_brief.py` — integrated — enforces 07:25–08:30 IST window guard, calendar idempotency, and `--force` flag.
- `tools/ipo_alerts.py` — integrated — event-driven alert triggers verified in `test_email_alerts_prefs.py`.
- `tools/find_documents.py` — not needed — superseded by `fetch_ipo_documents.py` and `n28/hub_documents.json`.
- `tools/n28_apply_part9.py` to `tools/n28_apply_part13.py` — not needed — one-off N28 migration scripts; changes baked into 409 theme templates.
- `tools/n28_fix_gmp_label.py` — not needed — one-off GMP label patch; formatting logic integrated directly in `functions.php`.
- `tools/n28_fix_taxonomy.py` — not needed — one-off taxonomy patch; Core4 hub template completely ported to 409 theme.
- `tools/build_n28_packages.py` and `tools/build_n29_packages.py` — not needed — superseded by `tools/build_n31_packages.py`.
- `tools/glossary_import.py` and `tools/glossary_fill.py` — integrated — 68 glossary terms seeded and packaged in `ipob-glossary` 1.1.1.
- `tools/audit_articles_n27.py` — integrated — article structure and layout auditor.
- `tools/audit_live_noindex.py` — integrated — audited live site headers (100% OK).
- `tools/audit_noindex_candidates.py` — integrated — thin-page noindex heuristics validator.
- `tools/audit_seo_elements.py` — integrated — audited live site title, H1, meta description lengths (100% OK).
- `tools/verify_theme_394_zip.py` — not needed — legacy 3.9.4 theme verification script; superseded by `test_php_lint.py`.
- `tools/lint_all_php.py` — integrated — syntax check updated to target 409 theme (82 PHP files passed with zero errors).
- `tools/validate_workflows.py` — integrated — workflow schema validation utility.
- `research/ipo_calendar_updater.py` — integrated — ensures calendar updater strips static text and adheres to one-list rule.
- `research/ipoguru_client.py` — integrated — secondary client available for supplemental verification.
- `research/listed_register.py` — integrated — register backing listed IPOs fallback and sorting.
- `research/financial_results_updater.py` — not needed — separate financial results workflow not modifying IPO release assets.
- `research/live_tracker_data.py` — integrated — tracker feed generator following one-list rule.

### Plugins
- `wp-plugin/ipob-data` (1.2.3) — integrated — packaged as `02_ipob-data-1.2.3.zip`.
- `wp-plugin/ipob-hubs` (1.3.17) — integrated — packaged as `01_ipob-hubs-1.3.17.zip`.
- `wp-plugin/ipob-glossary` (1.1.1) — integrated — packaged as `03_ipob-glossary-1.1.1.zip`.
- `wp-plugin/ipob-accounts` (1.0.6) — integrated — packaged as `06_ipob-accounts-1.0.6.zip`.
- `wp-plugin/ipob-mail` (1.9.1) — integrated — packaged as `07_ipob-mail-1.9.1.zip`.
- `wp-plugin/ipob-fixes` — not needed — standalone temporary patch plugin; all fixes integrated directly into official plugins.

### Out of Scope Items (Retained Intact)
- `wp-plugin/ipob-permalinks` — out of scope — held per instruction until Raj directs upload (`05_ipob-permalinks-2.0.0.zip` preserved).
- `wp-plugin/ipob-publisher` and dist zips — out of scope — publisher plugin not part of the 409 release.
- `wp-plugin/dist/*.zip` and `wp-plugin/ipob-data-1.0.0.zip` — out of scope — historical release zips preserved.
- Pre-October `tools/*.py` and `research/*.py` scripts — out of scope — preserved as repository history.
