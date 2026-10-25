# N28 Engineering Execution Report (26 Oct 2026)

## Branch & Summary
- **Branch**: `hermes/n28` (branched from `hermes/n27` head `0df8a862`).
- **Scope**: Execution of Orders N28 Parts 9, 10, 11, 12, 13, and 14 end-to-end under strict NO-DECISION policy.
- **Verification Summary**:
  - **PHP Test Suite**: 25 test files, 736 assertions passed, 0 failed.
  - **Pytest Suite**: 810 tests passed, 32 skipped, 0 failed.
  - **PHP Syntax Lint**: Clean across all theme, plugin, and test files.
  - **Fence**: `data/` untouched and clean. `.github/*` and `wp-plugin/ipob-permalinks/` untouched.

---

## Status by Part (DONE / NOT DONE)

### Part 9: Home page "Current Open Public Issues"
- **Status**: **DONE**
- **Evidence**:
  - Replaced single oversized card in `wp-theme/ipobulletin-v4/front-page.php` with a compact card grid (`.home-open-card-grid`).
  - Fetches issues from the single shared source `ipob_all_issues()` with IST status from `ipob_issue_status()`.
  - Grid layout: 4 columns on desktop (>= 1024px), 2 columns on tablet (600px - 1023px), 1 column on phone (< 600px).
  - Fill logic: displays at least 4 cards, filling from soonest upcoming issues under an "Opening soon" chip (never mixed under "Open").
  - Cap: maximum 8 cards displayed, with a "View all open IPOs →" link when > 8.
  - Each card renders: company name, board chip (Mainboard/SME), status chip, price band, lot size, bidding dates, and GMP ("₹X (Y%)" or "No quote yet"), linking to the IPO hub.
  - Quick-card metrics: `pipeline_active_count` dynamically equals `count($open_ipos) + count($upcoming_ipos)` (real tracked pipeline count).
  - **Test**: `tests/test_part9_home_open.php` (30 assertions passed: 2 open + 3 upcoming fills to 5 cards; 0 open fills to 4 upcoming cards; counter parity verified).

---

### Part 10: Stale and wrong text on /upcoming-ipos/ and /ipo-calendar/
- **Status**: **DONE**
- **Evidence**:
  - Fixed single list alignment across `/upcoming-ipos/`, `/open-ipos/`, and `/ipo-calendar/`.
  - "No IPOs have an active bidding window today (render date in IST)" appears strictly only when the open list is genuinely empty, computing today's date dynamically in IST.
  - Stale text stripped at render time in `ipob_editor_intro()`: "Currently open 0 Issues" and "No IPOs have an active bidding window today".
  - Strictly future open dates (`open_date > today`) for upcoming issues table; dateless/pipeline issues placed in collapsed `<details>` block.
  - Recomputed counters for All, Mainboard, and SME tabs to strictly equal table rows.
  - Listed entities exclusion: `ipob_is_known_listed()` and bidirectional `ipob_is_excluded()` ensure National Stock Exchange of India, SMC Global, Zetwerk, and Sahajanand Medical never appear in Upcoming.
  - Page cache purge: `wp-plugin/ipob-data/ipob-data.php` (bumped to 1.2.2) triggers `do_action('ipob_data_pushed')`, `do_action('litespeed_purge_all')`, and `do_action('litespeed_purge_url')` on bridge store push, and serves `Cache-Control: public, max-age=600` (10 minutes).
  - **Test**: `tests/test_part10_cache_stale.php` (27 assertions passed: purge hooks fired, max-age=600 verified, listed entities excluded, counters match rows).

---

### Part 11: Official documents on every IPO hub, with direct links
- **Status**: **DONE**
- **Evidence**:
  - Built `tools/fetch_ipo_documents.py`: verifies candidate official document links via HTTP HEAD requests (10s timeout, 1s delay, user-agent `ipobulletin-docs/1`), dropping dead links and non-200 responses.
  - Verified 11 official regulatory PDF filings across SEBI, NSE, and BSE:
    - Core4 Engineers Limited: 2 documents (DRHP on NSE, RHP on NSE).
    - Eaaa Corporate Services Limited: 2 documents (DRHP on BSE, Prospectus on BSE).
    - BLS Polymers Limited: 2 documents (DRHP on SEBI, Observation Letter on SEBI).
    - SFC Environmental Technologies Limited: 2 documents (DRHP on SEBI, Prospectus on NSE).
    - Tonbo Imaging India Limited: 2 documents (DRHP on SEBI, In-principle Approval on NSE).
    - Zetwerk Manufacturing Businesses Limited: 1 document (Draft Offer Document on SEBI).
  - Official sources documented in `n28/DOCUMENTS_SOURCES.md` and `n27/DOCUMENTS_SOURCES.md`.
  - Stored offline in `n28/hub_documents.json` and `n27/hub_documents.json`.
  - Hub template `taxonomy-ipob_ipo.php` renders documents strictly from stored term meta (zero network calls at page load).
  - Rows display: Document Name, Filed Date, Type & Size, Source badge (SEBI/NSE/BSE), and "Download PDF" button (`target="_blank" rel="nofollow noopener"`).
  - Section hidden completely when documents meta is empty or invalid.
  - JSON-LD schema emits `subjectOf` with `DigitalDocument` schema.
  - Version bump: `wp-plugin/ipob-hubs` bumped to `1.3.17`.
  - **Tests**: `tests/test_fetch_ipo_documents.py` (5 pytest assertions passed) and `tests/test_part11_documents.php` (22 PHP assertions passed).

---

### Part 12: Reader sign-in modal logo
- **Status**: **DONE**
- **Evidence**:
  - Replaced "IB" text tile in `wp-plugin/ipob-accounts/ipob-accounts.php` with:
    `<img src="<?php echo esc_url( $logo_url ); ?>" alt="IPO Bulletin" class="ipob-auth-logo" width="44" height="44" loading="eager">`
  - Implemented `ipob_accounts_get_logo_url()` helper resolving:
    1. Custom logo from `get_theme_mod('custom_logo')`.
    2. Header image from `get_header_image()`.
    3. Theme asset fallback `get_template_directory_uri() . '/assets/logo-icon.webp'`.
  - Passed `logoUrl` through `wp_localize_script` to `ipob-accounts-js`.
  - Added CSS rule `.ipob-auth-logo` in `wp-plugin/ipob-accounts/assets/css/accounts.css` (width 44px, height 44px, border-radius 8px, object-fit contain).
  - Version bump: `wp-plugin/ipob-accounts` bumped to `1.0.5`.
  - **Test**: `tests/test_part12_accounts_logo.php` (16 assertions passed: version 1.0.5 verified, <img> tag with alt "IPO Bulletin", width 44, no "IB" text tile, CSS selector verified).

---

### Part 13: Standard archive layout for News and every post list
- **Status**: **DONE**
- **Evidence**:
  - Created reusable partials `wp-theme/ipobulletin-v4/template-parts/archive-card.php` and `template-parts/archive-grid.php`.
  - Applied uniformly across `archive.php`, `search.php`, and `page-news.php`.
  - Card format: small cards (thumbnail, category chip, 2-line clamped title, date).
  - Responsive CSS grid in `style.css`:
    - Desktop (>= 1024px): 4 columns (`repeat(4, 1fr)`), 3 rows = 12 cards per page.
    - Large tablet (768px - 1023px): 3 columns (`repeat(3, 1fr)`).
    - Tablet (600px - 767px): 2 columns (`repeat(2, 1fr)`).
    - Phone (< 600px): 1 column flex row (small thumbnail 96x54px on left, text on right).
  - Image rules: reserved 16:9 aspect ratio (`aspect-ratio: 16 / 9`), `loading="lazy"`, no layout shift, category gradient tile fallback `ipob_category_media_tile()` when image is missing (no grey boxes).
  - Numbered pagination: `paginate_links()` (Previous / 1 2 3 ... / Next) with standard WordPress paged query (`/page/2/` support).
  - Template query posts per page: hooked `pre_get_posts` via `ipob_archive_posts_per_page()` setting `posts_per_page = 12` on archives, search, and home queries (no global option change).
  - **Test**: `tests/test_part13_archive.php` (33 assertions passed: 12 posts per page query, page 2 navigation, column counts per breakpoint, reserved 16:9 ratio, title clamp).

---

## Checksums and Upload Packages (Part 14)

```
8f0ed51ff000dfdf06733e8b0b2ed068e807d71d9558a448aab46b0f6ef56301  01_ipob-hubs-1.3.17.zip
0e451abaef38e61cadd24d5c036d4d1fd78f0a37291c298ef4320e0732063659  02_ipob-data-1.2.2.zip
44a882a903479d31260baa83e7f0a67cade94cb7402fe28a937c54438bde539b  03_ipob-glossary-1.1.1.zip
f62eb7896aa783aab62f0c4a765ea3a0ff594bb9da783c8cb406c536022ff271  04_ipobulletin-v4.1.15.zip
b5965f9a75eac756f343171b3bb0120a73a05bbc48fa43d35aef06f25fc1b7dc  05_ipob-permalinks-2.0.0.zip
814fa3c888ecb72f021d4e743149e839236a74bcf083bab55f8abe8f6e07c208  06_ipob-accounts-1.0.5.zip
```
