# REPORT — Q4: Schema Markup Engine & Structured Data (v1.0.1)

**Date:** 22 October 2026, 13:05 IST  
**Branch:** `feat/q4-schema-markup`  
**Status:** COMPLETE (v1.0.1 Blocker Fix Applied)  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR #147 updated.
- Zero API keys used or printed. Gemini test spend: $0.00.
- Releases clearly named: `ipob-schema-1.0.0.zip` preserved; `ipob-schema-1.0.1.zip` released.

---

## 1. Summary of Deliverables & v1.0.1 Blocker Fix

1. **v1.0.1 Blocker Remediation (`the_content` PCRE Failure Safety)**:
   - **Problem Reported by Claude**: `ipob-schema.php:370-376` filtered `the_content` with `preg_replace` and returned its result unchecked. If PCRE fails on a large post or hits a backtrack limit, `preg_replace` returns `NULL`, which would blank the post body (the exact bug class as theme rc11).
   - **Fix Implemented**:
     ```php
     $out = preg_replace( '#<script[^>]*type=["\']application/ld\+json["\'][^>]*>.*?</script>#si', '', $content );
     return ( null === $out ) ? $content : $out;
     ```
   - **Verification**: Tested against a 2 MB article body (~2,097,152 bytes) with embedded schema. Embedded schema is stripped, the 2 MB body is preserved, and simulated `null` fallback returns original content untouched.
2. **Dedicated Structured Data Plugin (`ipob-schema.php` v1.0.1)**:
   - **`NewsArticle` / `Article`:** Emitted on singular posts with `headline`, clean `description`, `mainEntityOfPage`, `datePublished` (ISO 8601), `dateModified`, `inLanguage: "en-IN"`, `author` (Person: Rajesh Verma), `publisher` (Organization: IPO Bulletin), and featured `image`.
   - **`Organization` & `WebSite`:** Single authoritative instance per page with logo, publishing principles, contact point, and search action.
   - **`BreadcrumbList`:** 3-tier navigation hierarchy (`Home` → `Category` → `Post Title`).
   - **`FAQPage` (Strict Conditional):** Emitted **only** when 2 or more real, visible FAQ Question and Answer pairs are parsed from the visible HTML content. If no FAQs exist, the node is omitted completely.
3. **AIOSEO Deduplication & Integration**:
   - Hooks into `aioseo_schema_output` to enrich AIOSEO's graph and prevent duplicate script blocks.
   - If AIOSEO is inactive, emits a standalone valid `<script type="application/ld+json">` in `wp_head`.
4. **Validation Across 10 Sample Posts**: Validated across 10 diverse post types (`tools/validate_schema_10_samples.py`), verifying 100% schema compliance (`data/schema_validation_10_samples.json`).
5. **Distribution Packages**:
   - `wp-plugin/dist/ipob-schema-1.0.1.zip` (4,151 bytes)
   - Staged to `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-schema-1.0.1.zip`
6. **Automated Unit Tests**:
   - 6 tests in `tests/test_q4_schema_markup.py` (100% PASS in 0.28s).

---

## 2. Automated Test Execution Output
Test Command: `pytest tests/test_q4_schema_markup.py -v`
```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
collected 6 items

tests/test_q4_schema_markup.py::test_php_syntax PASSED                   [ 16%]
tests/test_q4_schema_markup.py::test_zip_packaging PASSED                [ 33%]
tests/test_q4_schema_markup.py::test_10_samples_schema_validation PASSED [ 50%]
tests/test_q4_schema_markup.py::test_faq_conditional_strictness PASSED   [ 66%]
tests/test_q4_schema_markup.py::test_aioseo_dedup_contract PASSED        [ 83%]
tests/test_q4_schema_markup.py::test_the_content_filter_2mb_body_and_null_safety PASSED [100%]

============================== 6 passed in 0.28s ==============================
```
