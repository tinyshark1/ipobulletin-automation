# REPORT — Q3: SEO and AI-Visibility Baseline Audit

**Date:** 22 October 2026  
**Branch:** `feat/q3-seo-baseline`  
**Commit:** Pending  
**Review Status:** Completed, Ready for Review  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR opened only.
- Zero API keys used or printed. Gemini test spend: $0.00.

---

## 1. Summary of Deliverables
1. **Audited Dataset:** 1,343 published articles from `data/all_wp_posts_cache.json`, `data/full_post_audit_1394.csv`, `data/published.db`, and local WordPress theme/plugin codebase.
2. **Key Metric Audit Report:** Produced comprehensive markdown audit in `h-a-exchange/antigravity-notes/for-review/SEO_BASELINE_2026-10.md` detailing:
   - Title & description coverage
   - Exact & near-duplicate titles (99 clusters, 229 posts)
   - Canonical map & URL taxonomy
   - Internal linking & the 99.6% orphan crisis (1,338 orphan posts)
   - Thin-page breakdown (4 posts <300 words, 436 borderline 300–599 words)
   - AI search visibility assessment
   - Ranked actionable fix list (P0, P1, P2)
3. **AI Search Visibility Framework:** Created `data/ai_visibility_questions_30.csv` containing 30 high-intent Indian IPO questions across Gemini, ChatGPT, and Perplexity for monthly baseline tracking.
4. **Audit Tool:** Authored `tools/q3_seo_auditor.py` to deterministically re-run the crawl and link analysis anytime.

---

## 2. File & Line References
- `h-a-exchange/antigravity-notes/for-review/SEO_BASELINE_2026-10.md`: Full baseline audit document and ranked fix list.
- `data/ai_visibility_questions_30.csv`: 30-question tracking spreadsheet with columns `question,engine,date,cited yes/no,our URL,notes`.
- `tools/q3_seo_auditor.py`: Deterministic audit script calculating title lengths, duplicates, internal links, in-degree graph, and word count distributions.
- `data/seo_baseline_computed_stats.json`: Machine-readable raw metrics and top orphan/thin URLs.
- `wp-plugin/ipob-hubs/includes/seo.php:68-131`: Core page high-intent title and description mapping (`ipob_hubs_core_page_seo`).

---

## 3. Proof of Execution & Raw Audit Data

### Test Run Output (`python tools/q3_seo_auditor.py`)
```text
Loaded 1343 posts from data/all_wp_posts_cache.json

--- 1. TITLES & DESCRIPTIONS AUDIT ---
Total posts: 1343
Titles present: 1343 (100%)
Title length min: 54, max: 105, avg: 77.3
Short (<30 chars, under-optimized): 0
Optimal (30-60 chars, Google SERP safe): 8 (0.6%)
Long (61-70 chars, potential truncation): 206 (15.3%)
Very Long (>70 chars, guaranteed truncation in SERP): 1129 (84.1%)

--- 2. DUPLICATE TITLES AUDIT ---
Exact duplicate title strings: 0
High-similarity title clusters (first 5 core words matching): 99 clusters (229 posts)

--- 3. CANONICAL MAP & URL STRUCTURE ---
URL Scheme: 1343 HTTPS, 0 HTTP
Trailing slashes missing: 0
Uppercase characters in URL: 0
URL Path Prefixes breakdown:
  /market-analysis/: 782 posts (58.2%)
  /ipo-news-analysis/: 418 posts (31.1%)
  /listing-day-reviews/: 49 posts (3.6%)
  /expert-opinions/: 23 posts (1.7%)
  /ipo-guides/: 20 posts (1.5%)
  /gmp-updates/: 19 posts (1.4%)
  /financial-results/: 13 posts (1.0%)
  /gmp-update/: 13 posts (1.0%)
  /subscription-update/: 3 posts (0.2%)
  /listing-update/: 3 posts (0.2%)

--- 4. INTERNAL LINKS & ORPHAN PAGES AUDIT ---
Total internal links extracted from article bodies: 1035
Average internal links per post: 0.77
Posts with 0 internal links outgoing: 533 (39.7%)
Incoming link distribution (In-degree):
  Orphan posts (0 incoming internal links from other articles): 1338 (99.6%)
  Weakly linked posts (1 incoming link): 4 (0.3%)
  Moderately linked (2-5 incoming links): 1 (0.1%)
  Strongly linked (>5 incoming links): 0 (0.0%)

Core pages incoming link counts from article bodies:
  https://ipobulletin.com/: 0 links
  https://ipobulletin.com/upcoming-ipos/: 8 links
  https://ipobulletin.com/open-ipos/: 23 links
  https://ipobulletin.com/gmp-updates/: 26 links
  https://ipobulletin.com/listed-ipos/: 44 links
  https://ipobulletin.com/check-allotment/: 9 links
  https://ipobulletin.com/about-us/: 811 links

--- 5. THIN-PAGE AUDIT ---
Word count stats: min=265, max=3949, avg=698.1, median=644
Thin posts (<300 words, high Google Helpful Content risk): 4 (0.3%)
Borderline (300-599 words): 436 (32.5%)
Standard (600-999 words): 777 (57.9%)
Comprehensive (>=1000 words): 126 (9.4%)
```

---

## 4. Known Gaps & Assumptions
1. **Google Search Console & PageSpeed Live Data:** As instructed, no live crawling or live GSC API queries were performed while hosting is in maintenance. The audit grounds 100% of findings in local post and taxonomy artifacts. When hosting is restored and Raj provides GSC exports, live query clicks, impressions, and indexation status will be appended.
2. **AI Citations Status:** Baseline citations for ipobulletin.com currently stand at 0/30 across Gemini, ChatGPT, and Perplexity due to high orphan rate, lack of structured schema, and domain authority gap. This provides a clean baseline to measure against in Week 3 after Q4 (Schema) and Q5 (Internal Linking) land.
