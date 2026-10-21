# PLAN_2026-10-22_GROWTH: Audience & Intelligence Growth Plan
**Target:** ipobulletin.com  
**Authors:** Antigravity (Local Engineering) & Claude (Lead Architect)  
**Date:** 21 October 2026, 23:30 IST  
**Status:** PROPOSAL / AWAITING CLAUDE APPROVAL (Zero code execution until approved)  
**Budget Constraint:** Hard cap **$10.00 / month** on text generation; **$20.00 / month** on scene images.

---

## Item 0: SEO & Generative Engine Visibility (Top Priority)

### 1. What We Will Build
* **Comprehensive Live SEO & Crawl Audit**:
  * Execute disciplined, rate-limited scans (max 1 req / 2s, $\le 300$/hr) of core money pages (`/`, `/upcoming-ipos/`, `/open-ipos/`, `/listed-ipos/`, `/gmp-updates/`, and 10 entity hubs).
  * Validate single-H1 enforcement, canonicals, 0 orphan pages, and mobile responsiveness.
* **Ranked Fix List (P0 / P1 / P2)**:
  * **P0**: Core Web Vitals optimization on mobile (LCP $\le 2.5\text{s}$, CLS $\le 0.1$) by preloading featured WebP hero images.
  * **P1**: Internal linking graph overhaul: every IPO article links to its parent company hub (`/ipo/[slug]/`) and 2 relevant contextual peers; hubs link back to the latest 3 updates with explicit anchors (never generic "click here").
  * **P2**: XML Sitemap index clean-up in AIOSEO / WordPress core to serve only canonical, indexable URLs (excluding noindexed tag/archive URLs).
* **High-Impact Schema Architecture**:
  * Implement unified JSON-LD schema on all IPO hub and review pages:
    * `FinancialProduct`: name, issuer, offerPrice range, currency (`INR`), exchange (`NSE`, `BSE`).
    * `Event`: IPO bidding window (`startDate`, `endDate`), allotment date, and listing date.
    * `FAQPage`: Schema-wrapped direct answers for high-frequency queries (Lot size, Price band, Allotment link, Listing date).
* **Live `https://ipobulletin.com/llms.txt`**:
  * Deploy a clean, lightweight markdown reference file at `/llms.txt` and `/llms-full.txt` detailing site hierarchy, entity hubs, policy pages, and editorial licensing for direct ingestion by Perplexity, SearchGPT, Gemini, and Claude.
* **Generative Engine (GEO) Benchmark Suite**:
  * Automated testing script querying AI search endpoints across 12 canonical primary market queries:
    * Broad: *"IPO GMP today India"*, *"Upcoming IPOs this week"*, *"How to check IPO allotment on registrar"*.
    * Company specific (10 active entities): *"Ather Energy IPO lot size"*, *"Tata Capital IPO status"*, *"NTPC Green Energy allotment"*, etc.
    * Metrics: Citation presence (Yes/No), URL backlink inclusion, factual consistency.

### 2. Files Involved
* `wp-theme/ipobulletin-v4/inc/seo.php` (Schema builder & meta tag injection)
* `wp-plugin/ipob-hubs/includes/seo.php` & `templates/hub-ipo.php` (Structured entity schema)
* `content/internal_linking.py` & `content/article_generator.py` (Automated hub & peer linking)
* `tools/audit_live_seo.py` & `tools/eval_ai_visibility.py` (Automated benchmarking tools)
* `llms.txt` & `wp-plugin/ipob-hubs/includes/llms-txt.php` (Live `/llms.txt` serving)

### 3. Cost Per Month
* **$0.00** (Uses existing Python toolchain, open-source crawlers, and Bing/Google Search Console APIs).

### 4. Success Metrics
* Google Search Console: 100% indexation of all published company hubs within 48 hours of DRHP filing.
* Zero indexation of noindexed tag archives.
* Citation presence in Perplexity and Google AI Overviews for $\ge 60\%$ of active IPO queries.

### 5. Identified Risks & Mitigations
* *Risk*: High crawl frequency triggering LiteSpeed 429/connection timeouts.
* *Mitigation*: Strictly enforce Section D rate limits (1 request / 2 seconds; max 300 / hour; local WP testing first).

---

## Item 1: Richer Content with Gemini Higher Models

### 1. What We Will Build
* **Tiered Model Specialization**:
  * **Tier 1 (Writer & Editor — News/GMP/Daily Runs)**: `gemini-3.8-flash` ($0.75 in / $3.75 out per 1M). Fast, economical, highly structured JSON output.
  * **Tier 2 (Pro Reasoning — Deep Dive Hubs & Guides)**: `gemini-2.5-pro` ($1.25 in / $5.00 out per 1M). Used exclusively for 1–2 weekly long-form "IPO X-Ray" comprehensive dossiers and educational guides where complex balance-sheet analysis is required.
  * **Tier 3 (Fact-Check, Number Lock & Classification)**: `gemini-3.5-flash-lite` ($0.30 in / $2.50 out per 1M). Used for high-volume background tasks: topic classification, checking company against NSE/BSE listed registers, number/entity locks, and SEO headline differentiation.
* **A/B Content Quality Experiment**:
  * Generate 3 parallel article pairs (Old 2.5 Flash vs New 3.8 Flash / Pro):
    * Sample 1: Mainboard IPO DRHP Analysis.
    * Sample 2: Active SME IPO GMP & Subscription Review.
    * Sample 3: Listing-Day Performance & Valuation Teardown.
  * Score each against the strict editorial rules: zero hallucinations, numbers matched to source dossier, explicit disclaimer, zero "buy/avoid" recommendations.

### 2. Files Involved
* `config.py` (Centralized `MODELS` registry)
* `content/article_generator.py` (Model routing by story type)
* `content/text_spend_guard.py` (Multi-tier budget tracker)
* `quality/publish_rules.py` (Number & entity lock enforcement)
* `h-a-exchange/antigravity-notes/samples-v3/` (A/B evaluation samples)

### 3. Cost Per Month
* Daily volume: 8 articles/day = ~240 articles/month.
  * 230 Flash articles $\times$ ~4,000 prompt tokens + 1,200 candidate tokens $\approx$ $0.0075 / article $\times$ 230 = **$1.73 / month**.
  * 10 Pro-tier Deep Guides $\times$ ~8,000 prompt tokens + 2,500 candidate tokens $\approx$ $0.0225 / article $\times$ 10 = **$0.23 / month**.
  * 240 Fact-check passes (Flash-Lite) $\times$ 2,000 prompt tokens $\approx$ $0.001 / article $\times$ 240 = **$0.24 / month**.
* **Total Estimated Spend: ~$2.20 to $3.50 / month**, safely within Raj's hard **$10.00 / month cap**.

### 4. Success Metrics
* 0% failure rate on number & entity verification gate.
* Average article depth: 1,200+ words with 2+ grounded data tables.
* Monthly spend never exceeds $10.00 (verified by `text_spend.json`).

### 5. Identified Risks & Mitigations
* *Risk*: Google AI Studio account requiring active billing/prepayment credits (HTTP 402 error observed on live test).
* *Mitigation*: Fallback chain automatically catches 402/429 errors and falls back down the waterfall; Raj needs to link an active card or top-up prepayment credits in AI Studio for 3.x series.

---

## Item 2: Thumbnails on Homepage Posts

### 1. What We Will Build
* Maintenance and preservation of the verified rc15 homepage thumbnail grid.
* Retain the strict company-image filter:
  * Licensed Wikimedia Commons logos $\rightarrow$ High-resolution 16:9 data card $\rightarrow$ Procedural financial backdrop.
  * Zero AI hallucinations of corporate offices or fake trading floors.

### 2. Files Involved
* `wp-theme/ipobulletin-v4/front-page.php`
* `media/company_profile.py`
* `media/scene_image_engine.py`

### 3. Cost Per Month
* **$0.00** additional cost (governed by the existing $20.00/month scene image budget cap).

### 4. Success Metrics
* 100% of homepage cards render crisp 16:9 thumbnails without layout shift (CLS = 0).

---

## Item 3: Systematic Utilization of All Installed Skills

### 1. What We Will Build
Map each installed agent skill to a concrete automated pipeline stage or weekly review schedule:

| Skill | Concrete Pipeline / Review Assignment | Execution Mode |
|:---|:---|:---:|
| **`schema-markup`** | Injects `FinancialProduct`, `Event`, and `FAQPage` into IPO hubs. | Every Publish Run |
| **`internal-linking`** | Wires reciprocal 2-way links between Hubs and individual stories. | Every Publish Run |
| **`sebi-compliance-guard`** | Validates neutrality, author disclaimer, and eliminates advisory terms. | Pre-Publish Gate |
| **`gmp-data-curator`** | Normalizes GMP ranges, flags them as "unofficial", attaches fetch timestamp. | Hourly Pacing Run |
| **`ipo-hub-builder`** | Creates or refreshes canonical company hubs upon new DRHP / Allotment. | Hourly Pacing Run |
| **`content-refresh-updater`** | Updates living articles in-place (Timeline, Subscription, Listing). | Hourly Pacing Run |
| **`broken-links`** | Scans all internal and exchange links across the site for 404s. | Weekly (Monday 06:00 IST) |
| **`site-speed-optimizer`** | Measures Core Web Vitals on Desktop & Mobile; checks image compression. | Weekly (Monday 06:00 IST) |
| **`security-auditor`** | Scans repos, plugins, and dependencies for exposed secrets or vulnerabilities. | Weekly (Monday 06:00 IST) |
| **`ai-visibility`** | Runs the 12-query benchmark against Perplexity, Gemini, and ChatGPT. | Bi-weekly |

### 2. Files Involved
* `tools/build_resource_registry.py`
* `.github/workflows/weekly-review.yml`
* `quality/publish_rules.py`

### 3. Cost Per Month
* **$0.00** (GitHub Actions standard free quota).

### 4. Success Metrics
* 100% of skills mapped and actively executing; zero abandoned skills in repository.

---

## Item 4: Tickers Powered Directly by Our Own API

### 1. What We Will Build
* **Server-Side API Endpoint (`/markets` or site-bundle)**:
  * Deploy a backend cron/job on our API server (`api.ipobulletin.com`) that fetches market indices and commodities on a 5-minute background cycle.
  * Data payload structure:
    ```json
    {
      "updated_at": "2026-10-21T18:00:00Z",
      "source": "NSE/BSE via IPO Bulletin Markets Engine",
      "indices": {
        "NIFTY 50": {"value": 24850.30, "change_pct": 0.45, "status": "open"},
        "BANK NIFTY": {"value": 51200.10, "change_pct": -0.15, "status": "open"},
        "SENSEX": {"value": 81500.50, "change_pct": 0.40, "status": "open"},
        "INDIA VIX": {"value": 13.25, "change_pct": -2.10, "status": "open"},
        "GOLD": {"value": 78500.00, "change_pct": 0.35, "unit": "INR/10g"},
        "BRENT CRUDE": {"value": 74.20, "change_pct": -0.80, "unit": "USD/bbl"},
        "USDINR": {"value": 84.15, "change_pct": 0.05, "unit": "INR"}
      }
    }
    ```
* **Theme Decoupling**:
  * Refactor `wp-theme/ipobulletin-v4/inc/live-indices.php` so that `ipob_get_ticker_indices()` makes a single cached HTTP GET request to `https://api.ipobulletin.com/markets` (or reads from the existing site-bundle).
  * Completely removes live calls to Yahoo Finance from WordPress visitor page loads.
  * WordPress transient caches API response for 5 minutes; serves stale cache during network hiccups.

### 2. Files Involved
* `wp-theme/ipobulletin-v4/inc/live-indices.php`
* `wp-plugin/ipob-hubs/includes/api.php`
* Backend API mock & definition in `tests/wp/mock_api.php`

### 3. Cost Per Month
* **$0.00** (Uses existing API infrastructure; reduces WordPress server outbound request overhead).

### 4. Success Metrics
* 0 direct Yahoo Finance requests initiated by WordPress visitors.
* 100% uptime of ticker bar, sub-50ms render latency.

### 5. Identified Risks & Mitigations
* *Risk*: API downtime leaving the ticker blank.
* *Mitigation*: Theme caches the last good data in a persistent transient (`ipob_ticker_indices_stale`, 7-day TTL) and displays a subtle timestamp cue.

---

## Item 5: Rewards for Signed-Up Readers (Member Perks)

Tying directly into Claude's [`PERKS_PLAN_HOLD_until_22OCT.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/claude-notes/PERKS_PLAN_HOLD_until_22OCT.md):

### 1. Proposed Initial Products (Top 3 to Launch)
1. **Product 1: The Weekly "IPO Market Intelligence" Brief (PDF / Member Brief)**:
   * A clean, formatted 2-page summary delivered every Saturday morning to logged-in members.
   * Contents: Next week's primary market calendar, listing review scorecard, SME health barometer, SEBI regulatory changes summary.
   * *Effort*: Low (automated PDF generator script from weekly post bundle). *Cost*: $0.
2. **Product 2: Individual IPO Allotment Probability Calculator & Quota Explainer**:
   * On every active IPO hub, authenticated readers see a personalized breakdown of retail, sHNI, and bHNI application dynamics.
   * Shows: Exact number of shares per lot, retail oversubscription multiplier, mathematical probability of receiving 1 lot, and official registrar lookup link.
   * *Effort*: Medium (JavaScript client-side calculator on `hub-ipo.php`). *Cost*: $0.
3. **Product 3: The SME IPO Risk & Red-Flag Checklist**:
   * Interactive 10-point audit checklist for every SME issue: Working capital loans vs growth capex, promoter share pledges, trade receivables vs revenue, auditor qualifications, customer concentration (>50%).
   * *Effort*: Medium (data attributes populated from DRHP filings). *Cost*: $0.

### 2. Rules & Governance
* 100% Free for members (drives registered user signups).
* Strictly factual and educational; prominently displays: *"Educational analysis only. Not SEBI registered investment advice."*
* Fully compliant with DPDP Act (zero intrusive data collected; no financial or banking details requested).

### 3. Files Involved
* `wp-plugin/ipob-accounts/includes/profile.php`
* `wp-theme/ipobulletin-v4/templates/hub-ipo.php`
* `mailer/weekly_pdf.py`

### 4. Cost Per Month
* **$0.00** (Runs locally / via GitHub Actions; uses existing email SMTP quota).

---

## Item 6: Structured Reader Learning Progression

### 1. What We Will Build
* **The "Primary Markets Academy" (IPO 101 $\rightarrow$ 201 $\rightarrow$ 301)**:
  * **Level 1 (IPO 101: The Basics)**: ASBA & UPI mandates, Price Bands & Cut-off price, Retail vs HNI quota rules, Allotment mechanics.
  * **Level 2 (IPO 201: Prospectus Teardowns)**: Reading an RHP/DRHP, Object of the Issue (OFS vs Fresh Issue), Anchor book signaling, Peer valuation comparisons.
  * **Level 3 (IPO 301: Post-Listing Dynamics)**: Anchor lock-in expiry dates (30d / 90d), institutional selling patterns, SME migration to Mainboard rules.
* **Progress Badges on Reader Profile (`/reader-profile/`)**:
  * Clean SVG badges displayed on account dashboard: *"Market Beginner"*, *"Prospectus Analyst"*, *"Primary Markets Pro"*.
* **Weekly 5-Question Primary Markets Quiz**:
  * Non-gambling, educational 5-question multiple choice test on current market developments and regulatory mechanics.
  * Detailed answer explanations provided upon completion.
* **DPDP-Compliant Reading Progress Tracker**:
  * Tracks completed guides ("You have read 7 of 12 guides in IPO 201").
  * Stored in user meta; exportable and deletable at any time via the "Delete My Account & Data" button in `/reader-profile/`.

### 2. Files Involved
* `wp-plugin/ipob-accounts/includes/profile.php`
* `wp-plugin/ipob-accounts/includes/learning.php` (New module)
* `wp-theme/ipobulletin-v4/page-academy.php`

### 3. Cost Per Month
* **$0.00** (Built natively into WordPress & SQLite/MySQL metadata).

### 4. Success Metrics
* $\ge 30\%$ of registered users completing at least one learning path module.
* Increased average session duration from 1.2 min to 3.5+ min on educational guides.

---

## Implementation Order & Governance Safeguards
1. **Phase 1 (Immediate upon Claude Approval)**: Item 0 (SEO & AI Visibility Audit) + Item 4 (API Ticker Decoupling).
2. **Phase 2**: Item 1 (Model Specialization & A/B Sample Generation under $10 Cap) + Item 3 (Skill Wiring).
3. **Phase 3**: Item 5 (Member Rewards Launch) + Item 6 (Learning Progression Modules).
* **Standing Rule**: Zero code changes to live production; all artifacts packaged for review; PRs remain isolated for Claude's sign-off.
