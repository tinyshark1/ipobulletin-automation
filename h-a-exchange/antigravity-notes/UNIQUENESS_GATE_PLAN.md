# Uniqueness & Value Gate Architecture Plan

## 1. Core Objectives
1. **Eliminate Duplicate Content & Thin Pages**: Google Search Console identified 367 "Crawled - currently not indexed" pages and 446 "Discovered - currently not indexed" URLs driven by multi-stage templated articles per IPO (e.g. NSE ×5, Anthropic ×6, Runwal ×4).
2. **One Living Article per IPO**: Rather than publishing 4-5 separate posts across an IPO's lifecycle (Price Band ➔ Day 1 ➔ Day 3 ➔ Allotment ➔ Listing), maintain **ONE canonical living article** per IPO and update it in-place.
3. **Mandatory Originality Anchor**: Every published piece must carry unique value beyond syndication feeds.

---

## 2. Architecture & Pipeline Changes

### A. Living Article Manager (`publisher/living_article.py`)
* **Lookup Before Generation**:
  1. Pipeline queries `published.db` and `/wp-json/wp/v2/posts?search={company}` for existing active articles on that entity.
  2. If an article exists from the current IPO cycle ($\le 30$ days old):
     - Pipeline transitions to **Update Mode** instead of **New Post Mode**.
* **In-Place Update (`PUT /wp/v2/posts/{id}`)**:
  1. Prepends a timestamped `<div class="ipob-live-update-badge">` and `What Changed` callout box:
     ```html
     <div class="ipob-timeline-update" style="border-left: 4px solid #0284c7; padding: 12px 16px; background: rgba(2,132,199,0.06); margin-bottom: 20px;">
       <strong>Update (16 Oct 2026, 17:00 IST):</strong> Day 3 bidding closed with 68.7x total subscription. Allotment expected 19 Oct.
     </div>
     ```
  2. Replaces/hydrates the embedded KPI table with the latest numbers (GMP, subscription multiples, allotment dates).
  3. Updates post modified timestamp, pings Bing IndexNow and WebSub hubs for re-crawling.
  4. Preserves SEO authority, backlinks, and existing Google rankings on a single strong URL.

---

### B. Must-Have Original Element Gate (`quality/prepublish_gate.py`)
The gate strictly blocks any article that does not contain at least **ONE** verified original anchor:
1. **Proprietary Calculated Data Table**:
   - Must contain `<table class="ipob-comparison-table">` with peer valuation multiples, historical listing day gains for the lead manager, or grey market implied listing price calculations.
2. **Direct Regulatory / RHP Verbatim Quote**:
   - Must quote Red Herring Prospectus (RHP), Draft Prospectus (DRHP), or SEBI observation letter with explicit document section citation (e.g. `Section IV: Objects of the Issue` or `Page 142: Risk Factors`).
3. **"What Changed" Differential Box**:
   - For recurring market updates, an explicit analysis block explaining the delta from yesterday's close or previous session.

---

### C. 90-Day Semantic Similarity Guard
* Rejection threshold: If title or lead paragraph has $>0.65$ similarity (token Jaccard + entity overlap) to any article published within the last 90 days, the post is blocked.
* If blocked and matches the same entity, the generator automatically switches to update the matching canonical post.

---

## 3. Implementation Steps & Branches
1. **Branch 1 (`ag/living-article-updater`)**:
   - Implement `find_canonical_ipo_post(company)` and `update_living_post(post_id, update_payload)`.
   - Update `run_pipeline.py` to route updates to existing posts instead of creating duplicates.
2. **Branch 2 (`ag/uniqueness-gate`)**:
   - Implement originality checks in `quality/publish_rules.py` and `quality/prepublish_gate.py`.
   - Add unit tests verifying living article routing, original element detection, and 90-day similarity rejections.
