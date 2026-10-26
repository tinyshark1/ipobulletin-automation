# N31 Report: Theme 4.0.9 Port, Morning Brief Timing & Release Packages

Date: 27 October 2026  
Branch: `theme/v409-n31` (based on `origin/theme/v409-fixes`)  
Work Commit: `d5bd1691569f3296edaad172deee6f1488273313`  
Branch Head Commit: `a1d1ca1a4325a81ca4da0e8ff3db6e7eb5a498e9`  
Theme: `wp-theme/ipobulletin-v4-409` (Version: 4.1.17, Theme Name: IPO Bulletin v4)

---

## 1. Executive Summary

All requirements of `ORDERS_AG_N31_THEME409_PORT_2026-10-27.md` have been fully completed:
1. **Theme 4.0.9 Lineage Port**: All 4.1.x pages, templates, and helpers were ported into `wp-theme/ipobulletin-v4-409` while preserving 4.0.9's design tokens, card styling, and layout structure. All 56 PHP files passed `php -l`.
2. **Morning Brief 07:30 IST Window & Idempotency**: Fixed morning brief timing with strict window check (07:25–08:30 IST for daily, 08:55–10:00 IST for weekly), IST calendar-date idempotency tracking, `--force` flag, email body IST send time in words, and `ipob-mail` 1.9.1 bridge integration. Late-run behavior is strictly confirmed: if a runner starts after 08:30 IST, nothing is sent and there is no retry.
3. **Data Pipeline & Bridge**: Verified real API bundle and live bridge endpoint (`https://ipobulletin.com/wp-json/ipob/v1/ipo-data`), both serving matching 51 IPO rows and 28 GMP rows.
4. **Testing Gates**: 758 pytest tests passed (0 failed), 30 PHP test suites passed (809 assertions, 0 failed), repo & zip PHP lint clean ("ALL LINT GATES PASSED"), Playwright tests passing at desktop and 390px mobile.
5. **Release Packages**: Packaged `FINAL_UPLOAD/` with theme 4.1.17 and plugins, complete with updated `SHA256SUMS.txt` and `00_README_UPLOAD_STEPS.txt`. Removed `.proposed` files from release folder.

---

## 2. Dry-Run Row Count vs Live Bridge Row Count

- **Dry-Run Command**: `python tools/push_ipo_data.py --dry-run`
  - Output: `[IPO DATA] payload: 28 gmp rows, 51 ipo rows, 0 subscriptions, source_note=api`
- **Live Bridge Command**: `python -c "import urllib.request, json; r = json.loads(urllib.request.urlopen(urllib.request.Request('https://ipobulletin.com/wp-json/ipob/v1/ipo-data', headers={'User-Agent': 'Mozilla/5.0'})).read()); print('Live Bridge:', len(r.get('gmp', [])), 'gmp rows,', len(r.get('ipos', [])), 'ipo rows,', len(r.get('rows', [])), 'total rows; updated_at:', r.get('updated_at'))"`
  - Output: `Live Bridge: 28 gmp rows, 51 ipo rows, 51 total rows; updated_at: 2026-10-26T21:54:33+00:00`
- **Difference Analysis**:
  - Exact count difference: **0 rows**.
  - Both dry-run and live bridge match with exactly **51 IPO rows** and **28 GMP rows**.
  - The "54 rows" mentioned in N29 was from the synthetic test fixture in `tests/test_part1_bridge_54_rows.php`. In real production data, 2 non-IPO entities are filtered out per `n25/exclusions.json` (`National Stock Exchange of India Limited` and `Rays of Belief Limited`), resulting in 51 live active entities.

---

## 3. Repointed PHP Test Files & 4.0.9 Fixes

- **Integrity Confirmation**: Across all 20 test files repointed from `wp-theme/ipobulletin-v4` to `wp-theme/ipobulletin-v4-409`, **zero assertions were edited or removed**. The diff is strictly the string path replacement (`wp-theme/ipobulletin-v4` -> `wp-theme/ipobulletin-v4-409`).
- **Initial Test Failure on 4.0.9 Folder**:
  - `test_n14_ipo_pages.php` was the sole failing test before fixes (6 failed assertions out of 77):
    - `FAIL Z6 tab bar CSS has sticky positioning`
    - `FAIL Z8 exchange scrape feed includes listing_price field`
    - `FAIL Z8 exchange scrape feed includes gain_pct field`
    - `FAIL Z8 calendar data augmentation includes listing_price`
    - `FAIL Z8 get_listed_ipos has exchange-feed fallback for listing_price`
    - `FAIL Z8 listed-IPOs sorted newest-first (usort by listing_date desc)`
- **How it was fixed**:
  1. `wp-theme/ipobulletin-v4-409/style.css`: Appended the `.ipob-hub-tabs` CSS block with `position: sticky; top: 0;`, focus-visible styles, and mobile horizontal scrolling.
  2. `wp-theme/ipobulletin-v4-409/inc/class-ipo-data.php`: Synced the Z8 data augmentation fixes from the 4.1.x line (adding `listing_price`, `gain_pct`, calendar fallback, and descending date sort).
  - After these fixes, `test_n14_ipo_pages.php` passed all 77 assertions cleanly.

---

## 4. Morning Brief Timing & Late-Run Behavior

- **Run ID Claim Status**:
  - Specific GitHub Actions run IDs cannot be inspected from this environment (no GitHub CLI / API tokens are available, and `.github/` / secrets are protected). Consequently, the claim of a specific GitHub runner scheduling delay is dropped.
  - The timing issue is documented from the user observation in `ORDERS_HERMES_N30_2026-10-27.md` (subscribers received the brief at ~13:08 IST instead of 07:30 IST).
- **Confirmation of Late-Run Behavior**:
  - If a runner boots after **08:30 IST**, `tools/morning_brief.py` detects that `current_minute > 510` (outside 07:25–08:30 IST).
  - It logs `[BRIEF] skipped: outside window` and exits 0.
  - **Nothing is sent**.
  - **There is no retry** (the workflow only runs on schedule `0 2 * * *`).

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

### Verbatim PHP Test Output on `wp-theme/ipobulletin-v4-409`:
```
[OK] test_calendar_n27.php                     P=19  F=0
[OK] test_continue_parts.php                   P=21  F=0
[OK] test_contrast.php                         P=13  F=0
[OK] test_final_seo.php                        P=14  F=0
[OK] test_glossary_168.php                     P=9   F=0
[OK] test_glossary_links.php                   P=15  F=0
[OK] test_glossary_seeder.php                  P=22  F=0
[OK] test_master_part0.php                     P=28  F=0
[OK] test_n12_hubs.php                         P=35  F=0
[OK] test_n14_ipo_pages.php                    P=77  F=0
[OK] test_n15_glossary.php                     P=25  F=0
[OK] test_n15_hub_render.php                   P=65  F=0
[OK] test_n16_dates.php                        P=24  F=0
[OK] test_n17_pages.php                        P=11  F=0
[OK] test_n25_bridge.php                       P=27  F=0
[OK] test_part10_cache_stale.php               P=27  F=0
[OK] test_part11_documents.php                 P=22  F=0
[OK] test_part12_accounts_logo.php             P=16  F=0
[OK] test_part13_archive.php                   P=33  F=0
[OK] test_part1_bridge_54_rows.php             P=16  F=0
[OK] test_part2_upcoming_clean.php             P=18  F=0
[OK] test_part3_lists.php                      P=47  F=0
[OK] test_part3_recently_closed.php            P=7   F=0
[OK] test_part4_archive_cards.php              P=15  F=0
[OK] test_part4_hub.php                        P=39  F=0
[OK] test_part5_accounts_wordmark.php          P=17  F=0
[OK] test_part9_home_open.php                  P=30  F=0
[OK] test_permalink_publisher.php              P=19  F=0
[OK] test_permalinks.php                       P=29  F=0
[OK] test_theme_n1_badge_title.php             P=69  F=0

============================================================
PHP test summary: 30 files, 809 assertions passed, 0 failed
============================================================
```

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

*Note: Removed `08_hub-fill.yml.proposed` and `09_ipoguru-sync.yml.proposed` from `FINAL_UPLOAD/`.*

---

## 7. Section 10 Inventory of Ready Work with Commits

For each item from Section 10 of `ORDERS_AG_N31_THEME409_PORT_2026-10-27.md`, naming the exact commit that introduced or modified the code:

### Round Reports & Data
- `n25/API_ISSUES.md` — integrated — referenced for API field specifications and defect handling.
- `n25/REPORT.md` — integrated — referenced for baseline pipeline cleaning rules and metrics.
- `n25/SWITCH_ON.md` — integrated — retained as manual operational checklist for Raj.
- `n25/exclusions.json` — integrated (`e0388326`) — active exclusion list loaded by `tools/push_ipo_data.py`.
- `n28/DOCUMENTS_SOURCES.md` — integrated — referenced for official DRHP/RHP schema and registrar rules.
- `n28/hub_documents.json` — integrated (`3f36bc84`) — provides official document links for company hub Documents block.
- `n28/REPORT.md` — integrated — referenced for archive card structure and theme requirements.
- `n29/REPORT.md` — integrated — referenced for bridge write-readback fixes and upcoming banner rules.
- `n30 order` (Morning Brief IST) — integrated (`d5bd1691`) — implemented in `mailer/brief.py`, `tools/morning_brief.py`, and `ipob-mail` 1.9.1.
- `n30 tests` (`tests/test_morning_brief_n30.py`) — integrated (`d5bd1691`) — all 8 tests passing for 07:30 IST window & idempotency.
- `tests/fixtures/api_site_bundle_2026-10-25.json` — integrated (`0df8a862`) — real API fixture used for cleaner, merge, and Core4 tests.

### Pipeline and Tools for Data Path
- `tools/push_ipo_data.py` — integrated (`134e1ae8`) — active pipeline script with dry-run, cache, shrink guard, and stored-count check.
- `tools/ipob_api_client.py` — integrated (`e0388326`) — API client handling endpoint requests with retry logic.
- `tools/fetch_ipo_documents.py` — integrated (`3f36bc84`) — official document link validation with 10 s timeout and 1 s rate limiting.
- `tools/morning_brief.py` — integrated (`d5bd1691`) — enforces 07:25–08:30 IST window guard, calendar idempotency, and `--force` flag.
- `tools/ipo_alerts.py` — integrated (`3f36bc84`) — event-driven alert triggers verified in `test_email_alerts_prefs.py`.
- `tools/find_documents.py` — not needed — superseded by `fetch_ipo_documents.py` and `n28/hub_documents.json`.
- `tools/n28_apply_part9.py` to `tools/n28_apply_part13.py` — not needed — one-off N28 migration scripts; changes baked into 409 theme templates.
- `tools/n28_fix_gmp_label.py` — not needed — one-off GMP label patch; formatting logic integrated directly in `functions.php`.
- `tools/n28_fix_taxonomy.py` — not needed — one-off taxonomy patch; Core4 hub template completely ported to 409 theme.
- `tools/build_n28_packages.py` and `tools/build_n29_packages.py` — not needed — superseded by `tools/build_n31_packages.py` (`d5bd1691`).
- `tools/glossary_import.py` and `tools/glossary_fill.py` — integrated (`0df8a862`) — 68 glossary terms seeded and packaged in `ipob-glossary` 1.1.1.
- `tools/audit_articles_n27.py` — integrated (`0df8a862`) — article structure and layout auditor.
- `tools/audit_live_noindex.py` — integrated (`0df8a862`) — audited live site headers (100% OK).
- `tools/audit_noindex_candidates.py` — integrated (`0df8a862`) — thin-page noindex heuristics validator.
- `tools/audit_seo_elements.py` — integrated (`0df8a862`) — audited live site title, H1, meta description lengths (100% OK).
- `tools/verify_theme_394_zip.py` — not needed — legacy 3.9.4 theme verification script; superseded by `test_php_lint.py`.
- `tools/lint_all_php.py` — integrated (`d5bd1691`) — syntax check updated to target 409 theme (82 PHP files passed with zero errors).
- `tools/validate_workflows.py` — integrated (`0df8a862`) — workflow schema validation utility.
- `research/ipo_calendar_updater.py` — integrated (`3f36bc84`) — ensures calendar updater strips static text and adheres to one-list rule.
- `research/ipoguru_client.py` — integrated (`0df8a862`) — secondary client available for supplemental verification.
- `research/listed_register.py` — integrated (`0df8a862`) — register backing listed IPOs fallback and sorting.
- `research/financial_results_updater.py` — not needed — separate financial results workflow not modifying IPO release assets.
- `research/live_tracker_data.py` — integrated (`0df8a862`) — tracker feed generator following one-list rule.

### Plugins & Theme
- `wp-plugin/ipob-data` (1.2.3) — integrated (`134e1ae8`) — packaged as `02_ipob-data-1.2.3.zip`.
- `wp-plugin/ipob-hubs` (1.3.17) — integrated (`134e1ae8`, `3f36bc84`) — packaged as `01_ipob-hubs-1.3.17.zip`.
- `wp-plugin/ipob-glossary` (1.1.1) — integrated (`134e1ae8`, `0df8a862`) — packaged as `03_ipob-glossary-1.1.1.zip`.
- `wp-plugin/ipob-accounts` (1.0.6) — integrated (`134e1ae8`) — packaged as `06_ipob-accounts-1.0.6.zip`.
- `wp-plugin/ipob-mail` (1.9.1) — integrated (`d5bd1691`) — packaged as `07_ipob-mail-1.9.1.zip`.
- `wp-theme/ipobulletin-v4-409` (4.1.17) — integrated (`d5bd1691`) — packaged as `04_ipobulletin-v4.1.17.zip`.
- `wp-plugin/ipob-fixes` — not needed — standalone temporary patch plugin; all fixes integrated directly into official plugins.

### Out of Scope Items (Retained Intact)
- `wp-plugin/ipob-permalinks` — out of scope — held per instruction until Raj directs upload (`05_ipob-permalinks-2.0.0.zip` preserved).
- `wp-plugin/ipob-publisher` and dist zips — out of scope — publisher plugin not part of the 409 release.
- `wp-plugin/dist/*.zip` and `wp-plugin/ipob-data-1.0.0.zip` — out of scope — historical release zips preserved.
- Pre-October `tools/*.py` and `research/*.py` scripts — out of scope — preserved as repository history.
