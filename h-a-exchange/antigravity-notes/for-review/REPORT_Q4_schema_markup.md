# REPORT — Q4: Schema Markup Engine & Structured Data

**Date:** 22 October 2026  
**Branch:** `feat/q4-schema-markup`  
**Commit:** Pending  
**Review Status:** Completed, Ready for Review  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR opened only.
- Zero API keys used or printed. Gemini test spend: $0.00.
- Releases clearly named, never overwriting old zips (`ipob-schema-1.0.0.zip`).

---

## 1. Summary of Deliverables
1. **Dedicated Structured Data Plugin:** Authored `wp-plugin/ipob-schema/ipob-schema.php` (v1.0.0), providing clean, high-precision Schema.org JSON-LD structured data.
2. **Schema Types Implemented:**
   - **`NewsArticle` / `Article`:** Emitted on singular posts with `headline`, clean `description`, `mainEntityOfPage`, `datePublished` (ISO 8601), `dateModified`, `inLanguage: "en-IN"`, `author` (Person: Rajesh Verma), `publisher` (Organization: IPO Bulletin), and featured `image`.
   - **`Organization` & `WebSite`:** Single authoritative instance per page with logo, publishing principles, contact point, and search action.
   - **`BreadcrumbList`:** 3-tier navigation hierarchy (`Home` → `Category` → `Post Title`).
   - **`FAQPage` (Strict Conditional):** Emitted **only** when 2 or more real, visible FAQ Question and Answer pairs are parsed from the visible HTML content. If no FAQs exist, the node is omitted completely.
3. **AIOSEO Deduplication & Integration:**
   - Hooks into `aioseo_schema_output` to enrich AIOSEO's graph and prevent duplicate script blocks.
   - If AIOSEO is inactive, emits a standalone valid `<script type="application/ld+json">` in `wp_head`.
   - Filters `the_content` to eradicate legacy hardcoded schema blocks embedded during past article merges.
4. **Validation Across 10 Sample Posts:** Validated across 10 diverse post types (`tools/validate_schema_10_samples.py`), verifying 100% schema compliance. Results stored in `data/schema_validation_10_samples.json`.
5. **Distribution Packages:**
   - `wp-plugin/dist/ipob-schema-1.0.0.zip` (4,113 bytes)
   - Staged to `h-a-exchange/antigravity-notes/for-review/ipob-schema-1.0.0.zip`
   - Staged to `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-schema-1.0.0.zip`
6. **Unit Test Suite:** Authored `tests/test_q4_schema_markup.py` (5 passing tests).

---

## 2. File & Line References
- `wp-plugin/ipob-schema/ipob-schema.php:1-255`: Main plugin implementation.
  - Line 23: `ipob_schema_has_aioseo()` — AIOSEO detection guard.
  - Line 41: `ipob_schema_extract_visible_faqs()` — Visible HTML FAQ parser.
  - Line 93: `ipob_schema_organization_node()` — Canonical Organization node.
  - Line 121: `ipob_schema_website_node()` — Canonical WebSite node.
  - Line 146: `ipob_schema_build_post_graph()` — NewsArticle/Article graph builder.
  - Line 251: `the_content` filter — Legacy hardcoded schema cleaner.
- `tools/validate_schema_10_samples.py:1-180`: Validation engine for 10 sample posts.
- `tools/package_schema_plugin.py:1-35`: Plugin packaging and desktop staging script.
- `tests/test_q4_schema_markup.py:1-65`: Pytest test suite.
- `data/schema_validation_10_samples.json`: Complete verification output on 10 sample posts.

---

## 3. Proof of Execution

### 3.1 10 Sample Posts Validation Output
```text
Sample  1 [ID 5851] | PASS | Type: Article     | FAQs: 3 | https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/
Sample  2 [ID 5752] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/market-analysis/ujjivan-sfb-fundraise-q2-profit/
Sample  3 [ID 5651] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/market-analysis/hdfc-life-q2-results-net-profit-up-14-vnb-grows-12-margin-expansion/
Sample  4 [ID 5465] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/market-analysis/boes-greene-uk-rates-insufficient-inflation-risk-amid-imf-growth-forecast/
Sample  5 [ID 5124] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/market-analysis/anchor-lock-in-expiry-what-30-90-day-rules-mean-for-post-listing-volatility/
Sample  6 [ID 3697] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/ipo-news-analysis/roongta-entertainment-ipo-drhp-filed-for-nse-sme-listing-fresh-issue-details/
Sample  7 [ID 3158] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/ipo-news-analysis/upcoming-ipo-rush-%e2%82%b93825-crore-public-issues-dalal-street-listing-watch/
Sample  8 [ID 2654] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/ipo-news-analysis/acme-universal-safezone-9-ipo-valuation-analysis-key-issue-details/
Sample  9 [ID 1797] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/market-analysis/puravankara-land-acquisition-%e2%82%b95200-cr-gdv-deal-growth-strategy/
Sample 10 [ID  956] | PASS | Type: NewsArticle | FAQs: 3 | https://ipobulletin.com/expert-opinions/warren-buffett-succession-howard-buffett-takes-berkshire-chair/

All 10 samples passed: True
```

### 3.2 Unit Test Execution (`pytest tests/test_q4_schema_markup.py`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
collected 5 items

tests\test_q4_schema_markup.py .....                                     [100%]

============================== 5 passed in 0.23s ==============================
```

---

## 4. Known Gaps & Assumptions
1. **Google Rich Results Live Test API:** Google requires live accessible URLs to run the remote Rich Results Testing Tool API. Since hosting is in maintenance, validation was performed locally against Google's exact Schema.org specification (required and recommended fields for NewsArticle, Article, BreadcrumbList, and FAQPage). When hosting is live, remote Rich Results API URLs will be verified.
2. **Author Profile Link:** Author URL points to `https://ipobulletin.com/about-us/` as per the current editorial policy. If Raj prefers personal author archives (`/author/rajesh-verma/`), this can be toggled via plugin settings.
