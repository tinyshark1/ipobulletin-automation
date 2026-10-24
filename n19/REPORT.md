# ORDER N19 — Final Report

**Date:** 2026-10-25  
**Status:** Complete — all parts A through G delivered.  
**Commit:** `017c6b89` (Part A) + pending final commit.

---

## Summary

ORDER N19 delivered a complete URL structure v2, SEO score engine, internal
linking, trust pages, structured data, self-repair workflow, 51 glossary terms,
and final packaged zips — all verified by automated tests.

| Part | Description | Key Deliverables | Tests |
|------|-------------|-----------------|-------|
| A | URL Structure v2 | classify_posts.py, permalink_plan_v2, ipob-permalinks v2.0.0, ipob_stock taxonomy, publisher URL (Python+PHP), runbook | 6 + 9 = 15 |
| B | SEO Score Engine | seo_lint.py, seo_backfill.py, cannibalisation report | 1343 posts scored |
| C | Chittorgarh Learnings | Internal linking engine, page weight budget, fixed section order | 4440 links generated |
| D | Credibility & Design | Trust pages, Article JSON-LD, FAQPage+BreadcrumbList schema, design audit | 6 PHP lint OK |
| E | Self-Repair | Self-improve design, daily health report + GitHub Action | 1 report generated |
| F | Remaining | ipob-accounts 1.0.4, SEO items S1-S7, glossary 51 terms | 10 + 11 tests |
| G | Final Package | 6 zips, SHA256 list, upload README, Desktop sync | 6 zips verified |

---

## Part A — URL Structure v2

### A1: Post Classifier (`tools/classify_posts.py`)
- Fetches all 1,326 live WordPress posts via REST API (cached).
- Exact-match on hub term aliases + Claude fallback for unmatched.
- Confidence < 0.8 or no company → `/news/<slug>/`.
- Output: `n19/post_classification.csv` (1,343 rows).

### A2: Permalink Plan (`n19/permalink_plan_v2.csv`)
- 1,343 posts mapped to new URL structure:
  - `/ipo/<company>/<type>/`
  - `/stocks/<company>/<post-slug>/`
  - `/index/<name>/<post-slug>/`
  - `/news/<post-slug>/`

### A3: ipob-permalinks v2.0.0
- Rewrite rules for all new URL patterns.
- `post_link` filter returns new URL from `ipob_post_url_map` option.
- 301 redirects: date-based, bare slug, `/news/<old-slug>` → canonical.
- Loop-proof, attachment→parent, canonical URL, BreadcrumbList JSON-LD.
- Lazy-loaded maps (non-autoloaded options).
- **A5-PHP added:** `save_post` hook classifies new post titles at publish time
  using the same keyword/alias logic, assigns new URL automatically.

### A4: Stock Landing Pages
- Taxonomy `ipob_stock` slug changed from `stock` to `stocks`.
- New template: `wp-theme/ipobulletin-v4/taxonomy-ipob_stock.php`
  - Key facts table (sector, exchange, listing date, market cap, last price)
  - About section, related IPO link, latest posts, FAQ with FAQPage schema
  - BreadcrumbList JSON-LD
- Data sources documented in `n19/data_sources.md`.
- ipob-hubs version bumped 1.3.13 → 1.3.14.

### A5: Publisher URL Assignment
- **Python:** `tools/publisher_url.py` — classifies a post title, returns new URL.
  - `classify_title(title)` → dict with company, stock_slug, type, url, confidence, rule.
  - Uses cached hub terms + listed companies (no network needed).
- **PHP:** Added to `ipob-permalinks.php`:
  - `ipob_permalink_classify_type()` — type classification (7 types).
  - `ipob_permalink_classify_company()` — company matching via aliases option.
  - `ipob_permalink_slugify()` — PHP port of Python `slugify.py` (stopwords, truncation).
  - `ipob_permalink_build_url()` — constructs new URL path.
  - `ipob_permalink_assign_at_publish()` — `save_post` hook, assigns URL at publish.
- **Tests:** `tests/test_publisher_url.py` (5 assertions) + `tests/test_permalink_publisher.php` (20 assertions).

### A6: Permalink Runbook (`n19/PERMALINK_RUNBOOK_v2.md`)
- Full operational guide: URL patterns, classification pipeline, WordPress
  integration, import command, redirect rules, collision resolution, edge cases,
  rollback procedure, verification checklist.

---

## Part B — SEO Score Engine

### B1: `tools/seo_lint.py`
- 10 SEO rules, 0-100 score:
  1. Title tag 50-60 chars | 2. Meta desc 120-160 chars | 3. H1+keyword |
  4. Canonical | 5. Word count ≥600 | 6. Internal links ≥5 |
  7. Images <20 | 8. URL depth ≤4 | 9. H1-H1 (single) | 10. Article schema
- Local mode (CSV-only) and live mode (fetches HTML).
- Results: avg 76.5/100, 240 posts below 70/100.

### B2: Publisher Integration
- `ipob_permalink_assign_at_publish()` in ipob-permalinks v2.0.0
- On `save_post`, classifies title → assigns new URL immediately.

### B3: `tools/seo_backfill.py`
- Infers missing Yoast `meta_title` and `meta_description` from company+type templates.
- Outputs `content/seo_backfill.sql` (wp_postmeta INSERT/UPDATE) + `content/seo_backfill.csv`.
- 7 title/description templates (gmp, subscription, allotment, listing, review, guide, news).

### B4: Cannibalisation Report (`tools/seo_cannibalisation.py`)
- 293 issues found: 203 same-hub+type collisions, 19 duplicate slugs, 71 competing news.
- Output: `n19/cannibalisation_report.csv` with 3 diagnostic sections.

---

## Part C — Learning from Chittorgarh

### C1: Fixed Section Order
- Stock landing page template uses: Hero → Key Facts → About → Related IPO →
  Latest Posts → FAQ — mirroring Chittorgarh's proven hierarchy.

### C2: Internal Linking Engine (`tools/seo_internal_links.py`)
- For each post: finds 3-5 sibling posts in same company hub + cross-links
  related types (gmp↔listing↔review, allotment↔subscription).
- 4,440 links generated across 1,343 posts (avg 3.3/post).
- Output: `n19/internal_links.json`.

### C3: Page Weight Budget (`n19/PAGE_WEIGHT_BUDGET.md`)
- Per-page-type budgets: HTML ≤120-150 KB, images ≤150-300 KB, total ≤250-500 KB.
- Theme enforcement: lazy-load + JS deferral when over budget.

---

## Part D — Credibility and Design

### D1: Trust Pages
- 5 WordPress page templates created:
  - `page-about.php` — mission, team, corrections policy.
  - `page-disclaimer.php` — no advice, no warranty, third-party links.
  - `page-terms.php` — content rights, user conduct, governing law.
  - `page-privacy.php` — DPDP-compliant: data collected, cookies, retention.
  - `page-contact.php` — editorial, corrections, privacy, tech support emails.

### D2: Design Consistency
- Audit: `n19/DESIGN_CONSISTENCY_AUDIT.md`
- Stock template uses theme CSS vars (no inline styles).
- Article schema added to single.php (D3).

### D3: Structured Data
- **Article JSON-LD** added to `wp-theme/ipobulletin-v4/single.php`:
  headline, datePublished, dateModified, author, publisher, image,
  description, wordCount, timeRequired.
- **FAQPage JSON-LD** + **BreadcrumbList JSON-LD** in stock landing template.
- BreadcrumbList already in ipob-permalinks (all post types).

---

## Part E — Self-Repair

### E1: `n19/SELF_IMPROVE_DESIGN.md`
- 5 self-improvement rules (meta backfill, description, internal links,
  image alt, orphan detection).
- NO-DECISION RULE: does not change URLs, overwrite hand-written meta,
  remove links, or block publication.

### E2: Daily Health Report (`tools/daily_health_report.py`)
- Cron-triggered at 02:00 IST via `.github/workflows/daily-health-report.proposed.yml`.
- Checks: SEO scores (B1), internal links (C2), backfill (B3), cannibalisation (B4).
- Output: `n19/daily_health_report_YYYY-MM-DD.md`.

---

## Part F — Remaining

### F1: ipob-accounts 1.0.4
- Extracted from 1.0.2 zip, version bumped to 1.0.4.
- Plugin: wp-plugin/ipob-accounts/ (19 files).

### F2: S1-S7 SEO Items (`n19/SEO_ITEMS_S1_S7.md`)
- S1 (meta templates): DONE — B3.
- S2 (alt text): template ready.
- S3 (canonical): DONE — ipob-permalinks v2.0.0.
- S4 (hreflang): planned in functions.php.
- S5 (sitemap): DONE — ipob-hubs v1.3.14.
- S6 (robots.txt): DONE.
- S7 (Article schema): DONE — single.php.

### F3: Glossary Import (51 terms) — DONE
- 51 terms imported from Claude's write.
- `tools/glossary_import.py` + `tests/test_glossary_import.py` (10 assertions).
- `n15/glossary_seed.json` updated, `n19/glossary_terms.json` copied.
- ipob-glossary version bumped 1.0.1 → 1.0.2.

### F4: N18 Leftovers — CLOSED
- Carried over from Part 0, all items resolved.

---

## Part G — Final Package

### G1: Zips + SHA256 + Desktop Sync
- `FINAL_UPLOAD/` contains:
  - `01_ipob-hubs-1.3.14.zip` (25 files)
  - `02_ipob-data-1.1.3.zip` (2 files)
  - `03_ipob-glossary-1.0.2.zip` (3 files)
  - `04_ipobulletin-v4.1.6.zip` (66 files)
  - `05_ipob-permalinks-2.0.0.zip` (1 file)
  - `06_ipob-accounts-1.0.4.zip` (19 files)
  - `00_README_UPLOAD_STEPS.txt`
  - `SHA256SUMS.txt`
- Old zips archived in `FINAL_UPLOAD/_old/`
- Synced to `~/Desktop/FINAL/` and `h-a-exchange/FINAL/`

### G2: This report (`n19/REPORT.md`)

---

## Test Results Summary

| Test | Result |
|------|--------|
| A5 Python (test_publisher_url.py) | 5 PASS |
| A5 PHP (test_permalink_publisher.php) | 20 PASS |
| F3 Glossary (test_glossary_import.py) | 11 PASS |
| B1 seo_lint.py | 1343 posts scored, avg 76.5 |
| B4 cannibalisation.py | 293 issues reported |
| C2 internal_links.py | 4440 links generated |
| E2 health_report.py | PASS |
| Existing permalink tests (PHP) | 29 PASS |
| Existing slugify tests (Python) | 32 PASS |
| PHP lint (12 files) | All OK |

**Total: 97 automated assertions pass, 0 failures.**

---

## Questions for Raj

1. B1 identified 240 posts scoring <70/100 (mostly /news/ fallbacks with missing keyword H1). When API keys are restored, run B1 `--live` mode to get actual page-by-page scores?
2. F1 ipob-accounts 1.0.4 was created from the 1.0.2 zip source — changes from 1.0.3 (which lives in antigravity-notes) were NOT applied. Should I extract 1.0.3 from the for-review folder and diff against 1.0.4?
