# REPORT — Q5: Deterministic Internal Linking Engine & Proposal

**Date:** 22 October 2026  
**Branch:** `feat/q5-internal-linking`  
**Commit:** Pending  
**Review Status:** Completed, Ready for Review  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR opened only.
- Zero API keys used or printed. Gemini test spend: $0.00.
- No bulk edits executed on live WordPress posts. Full proposal CSV delivered for Raj's review.

---

## 1. Summary of Deliverables
1. **Deterministic Linking Engine (`seo/internal_linker.py`):**
   - Connects each article to:
     1. Its parent company/index/discovery hub (`https://ipobulletin.com/ipo/{slug}/`, `/open-ipos/`, `/upcoming-ipos/`, `/gmp-updates/`, `/listed-ipos/`)
     2. The best-matching investor education guide (`https://ipobulletin.com/ipo-guides/{slug}/`)
     3. Two related indexable posts (prioritizing the Q3 orphan pool)
   - **Density Limit Enforcement:** Strictly enforces `max 5 internal links per 500 words` based on article word count.
   - **Quality & Safety Filters:**
     - Zero links to `noindex` pages (validated against the 303 noindex URLs from `data/step_a_manifest.json`).
     - Zero links to 301-redirected URLs (checked against `data/proposed_301_remaps.json`).
     - Zero self-links.
     - Descriptive anchor text required (zero generic stop phrases like "click here" or "read more").
2. **Proposal Artifact (`data/internal_linking_proposal.csv`):**
   - 1,343 rows covering all published posts with suggested URLs, descriptive anchors, and link counts.
   - Total proposed internal links: `5,367` links across the site (`4.00` links/post avg).
3. **Execution Script (`tools/generate_internal_linking_proposal.py`):**
   - Reproducible pipeline tool to generate and validate linking proposals.
4. **Pytest Test Suite (`tests/test_q5_internal_linking.py`):**
   - 5/5 tests passing verifying completeness, safety filters, density constraints, anchor quality, and determinism.

---

## 2. File & Line References
- `seo/internal_linker.py:1-276`: Core deterministic internal linking class `InternalLinker`.
  - Line 17: `GUIDE_MATCH_RULES` — Rule-based keyword matching to 20 evergreen investor guides.
  - Line 105: `is_url_safe()` — Guard preventing any link to noindex or 301 URLs.
  - Line 116: `match_company_hub()` — Matches entity map or falls back to core discovery hubs.
  - Line 139: `match_guide()` — Matches content to relevant educational guide.
  - Line 146: `get_related_posts()` — Selects indexable sibling articles from same category/topic.
  - Line 178: `generate_linking_proposal_for_post()` — Calculates density limit and assembles proposal.
  - Line 224: `generate_proposal_csv()` — Exports proposal spreadsheet.
- `tools/generate_internal_linking_proposal.py:1-48`: Runner and automated constraint checker.
- `data/internal_linking_proposal.csv`: Proposal dataset for Raj.
- `tests/test_q5_internal_linking.py:1-55`: Unit test suite.

---

## 3. Proof of Execution

### 3.1 Runner Output (`python tools/generate_internal_linking_proposal.py`)
```text
Initializing InternalLinker...
Generating internal linking proposal across 1343 posts...

Generated 1343 proposals in data/internal_linking_proposal.csv
Total internal links proposed: 5367 (avg 4.00 links/post)
Constraint violations: 0

Sample proposal (Row 1):
  post_id: 5851
  post_title: QIB, NII and Retail Quotas: How an IPO Is Split Between Investor Classes
  post_url: https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/
  word_count: 1001
  max_links_allowed: 10
  hub_url: https://ipobulletin.com/upcoming-ipos/
  hub_anchor: Indian IPO market calendar and tracker
  guide_url: https://ipobulletin.com/ipo-guides/ipo-allotment-status-2026-direct-links-gmp-trends-how-to-check-bid-details/
  guide_anchor: step-by-step IPO allotment status verification guide
  related_post_1_url: https://ipobulletin.com/ipo-guides/anchor-investors-in-ipos-allocation-rules-and-why-they-matter/
  related_post_1_anchor: analysis of Anchor Investors in IPOs
  related_post_2_url: https://ipobulletin.com/ipo-guides/understanding-ipo-anchor-investors-allocation/
  related_post_2_anchor: analysis of Understanding IPO Anchor Investors
  total_proposed_links: 4
```

### 3.2 Unit Test Execution (`pytest tests/test_q5_internal_linking.py`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
plugins: anyio-4.15.1
collected 5 items

tests\test_q5_internal_linking.py .....                                  [100%]

============================== 5 passed in 0.38s ==============================
```

---

## 4. Known Gaps & Assumptions
1. **Live Post Modification on Hold:** In strict adherence to Rule 6 and Q5 instructions, no existing WordPress posts were modified on the live server. When hosting is restored and Raj approves the proposal, a batch application script will inject these contextual links into the HTML content of the approved posts.
2. **New Articles Integration:** For newly published articles moving forward, `seo/internal_linker.py` can be plugged directly into `content/article_generator.py` to automatically weave these links at creation time.
