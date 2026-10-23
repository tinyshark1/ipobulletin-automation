# IPO Bulletin — SEO & AI-Visibility Comprehensive Baseline Audit (October 2026)

**Audit Date:** 22 October 2026  
**Auditor:** Antigravity (Pair Programming with Claude & Raj)  
**Scope:** Laptop-only repository audit (1,343 published posts in `data/all_wp_posts_cache.json`, `data/full_post_audit_1394.csv`, `data/published.db`, local WordPress theme/plugin codebase). Zero live crawling while hosting is under maintenance.  
**Companion Artifact:** `data/ai_visibility_questions_30.csv` (30 high-intent questions across Gemini, ChatGPT, and Perplexity)

---

## 1. Executive Summary & Key Baseline Metrics

| Audit Dimension | Current Metric / Finding | Status / Severity | Target Milestone |
| :--- | :--- | :--- | :--- |
| **Total Published Posts Audited** | `1,343` articles in local cache | Clean dataset | Baseline established |
| **Title Coverage** | `1,343 / 1,343` (100.0%) | PASS | Maintain 100% |
| **Title Length (Avg / Median)** | `77.3` chars avg (Min: 54, Max: 105) | **HIGH RISK** | 84.1% titles (>70 chars) truncated in Google SERPs |
| **Exact Duplicate Titles** | `0` exact duplicates across 1,343 posts | PASS | Zero duplicate strings |
| **Near-Duplicate Title Clusters** | `99` clusters (`229` posts sharing core terms) | **MEDIUM RISK** | Controlled by `content/dedup.py` |
| **Protocol & Trailing Slashes** | `1,343 / 1,343` HTTPS, zero trailing slash bugs | PASS | 100% canonical URL formatting |
| **Internal Linking In-Degree** | **1,338 / 1,343 posts (99.6%) are ORPHANS** | **CRITICAL (P0)** | Articles never link to each other |
| **Average Outgoing Internal Links** | `0.77` links/post (`533` posts have 0 links) | **CRITICAL (P0)** | Target: 2–4 contextual links/article |
| **Core Pillar Hub Equity** | `/about-us/` receives 811 links; `/upcoming-ipos/` gets 8, `/check-allotment/` gets 9 | **HIGH RISK** | Link equity wasted on disclaimer page |
| **Thin Content (<300 words)** | `4` posts (0.3%) | LOW RISK | Remap or enrich |
| **Borderline Content (300–599 words)**| `436` posts (32.5%) | MEDIUM RISK | Enhance with data tables & FAQs |
| **Standard/Deep Content (≥600 words)** | `903` posts (67.2%) | GOOD | Average word count: 698 words |
| **AI Search Visibility (30 questions)**| `0 / 30` citations (0.0%) on Gemini/Perplexity | **CRITICAL (P0)** | Week 3 target: indexation & citation |

---

## 2. Title & Description Coverage Audit

### 2.1 Title Length Distribution
Google desktop SERPs truncate titles wider than ~600 pixels (typically 55–60 characters). Mobile SERPs truncate at ~65–70 characters.

| Category | Character Range | Post Count | Share (%) | SERP Impact |
| :--- | :--- | ---: | ---: | :--- |
| **Short (Under-optimized)** | `< 30` chars | 0 | 0.0% | None |
| **Optimal (Google SERP Safe)**| `30 – 60` chars | 8 | 0.6% | Fully visible on mobile and desktop |
| **Long (Potential Truncation)** | `61 – 70` chars | 206 | 15.3% | Visible on mobile, truncated on desktop |
| **Very Long (Truncation Guaranteed)** | `> 70` chars | 1,129 | 84.1% | Ellipsis (`...`) appended in all Google SERPs |

**Finding:** 84.1% of published titles are severely truncated in Google search results. The automated generator produced long descriptive headlines (e.g., `Tata Capital Limited IPO: GMP Today, Issue Dates, Price Band, Lot Size, Subscription & Allotment Status`) which exceed desktop SERP pixel limits.  
**Recommendation:** Update pipeline title generation rule to keep headlines between 52 and 60 characters, placing primary entity name and intent keywords at the extreme left.

### 2.2 Meta Description Coverage & Generation
- **Core Hub Pages & Front Page:** High-intent custom descriptions are mapped via `ipob_hubs_core_page_seo()` in `wp-plugin/ipob-hubs/includes/seo.php:68-131`. These provide 100% coverage with optimized CTR copy for 12 key pillar hubs.
- **Taxonomy Hubs (`ipob_ipo`, `ipob_stock`):** Handled via `ipob_hubs_view_description()` in `seo.php:170-178` (providing dynamic GMP, date, and share price summaries).
- **Individual Posts (1,343 articles):** Individual posts rely on AIOSEO's automated snippet extractor or theme meta fallback. In the absence of manual excerpts, search engines extract arbitrary sentence fragments from paragraph 1.

---

## 3. Duplicate Titles & Entity Cannibalization Audit

### 3.1 Exact vs Near-Duplicate Analysis
- **Exact Duplicate Titles:** `0` (Zero identical title strings exist).
- **High-Similarity Clusters:** `99` clusters comprising `229` posts share identical 5-word core prefixes (excluding stop words).
  - *Example 1:* Multiple posts on NSE IPO listing rumors across adjacent dates:
    - Post 5412: `National Stock Exchange of India IPO: Valuation, DRHP Timeline & Draft Status`
    - Post 5304: `National Stock Exchange of India IPO: Listing Day Expectations & Valuation Metrics`
  - *Example 2:* Overlapping company updates published within 24 hours before 48h dedup was activated:
    - Post 4890: `Ather Energy Limited IPO: Subscription Demand, Retail Lot & Valuation Analysis`
    - Post 4855: `Ather Energy Limited IPO: GMP, Key Risks & DRHP Highlights`
- **Mitigation Status:** The 48-hour entity dedup window implemented in `content/dedup.py` (`-48 hours`, `LIMIT 40`) now prevents same-entity collisions for new posts. Legacy clusters have 71 proposed 301 remaps cataloged in `data/proposed_301_remaps.json`.

---

## 4. Canonical Map & Permalink Structure Audit

### 4.1 URL Path Taxonomy Distribution
Analysis of all 1,343 published URLs shows the following distribution:

| URL Category / Prefix | Post Count | Share (%) | SEO & Architectural Status |
| :--- | ---: | ---: | :--- |
| `/market-analysis/` | 782 | 58.2% | Stock market & macro commentary (non-IPO) |
| `/ipo-news-analysis/` | 418 | 31.1% | Core IPO coverage & bidding updates |
| `/listing-day-reviews/` | 49 | 3.6% | Listing day price discovery & gain analysis |
| `/expert-opinions/` | 23 | 1.7% | Brokerage & analyst commentary |
| `/ipo-guides/` | 20 | 1.5% | Evergreen investor education guides |
| `/gmp-updates/` | 19 | 1.4% | Legacy daily GMP posts (category) |
| `/financial-results/` | 13 | 1.0% | **Legacy prefix** — should 301 to `/market-analysis/` |
| `/gmp-update/` | 13 | 1.0% | **Legacy singular prefix** — 301-redirected in `seo.php` |
| `/subscription-update/`| 3 | 0.2% | **Legacy prefix** — should 301 to `/open-ipos/` |
| `/listing-update/` | 3 | 0.2% | **Legacy prefix** — should 301 to `/listed-ipos/` |

### 4.2 Canonical Health Findings
- **HTTPS Enforcement:** 1,343 / 1,343 (100.0%) URLs use `https://`.
- **Trailing Slash Consistency:** 1,343 / 1,343 (100.0%) terminate with a trailing slash (`/`).
- **Casing:** 0 URLs contain uppercase characters.
- **Legacy Prefix Remediation:** 32 posts remain published under legacy categories (`/gmp-update/`, `/financial-results/`, `/subscription-update/`, `/listing-update/`). These must be consolidated via 301 redirects to maintain authority concentration.

---

## 5. Internal Linking & Orphan Pages Audit

### 5.1 Internal In-Degree Distribution (The "Orphan Crisis")
Auditing the HTML body of all 1,343 posts revealed an urgent structural bottleneck:

| Incoming Internal Links (In-Degree) | Post Count | Share (%) | SEO Impact |
| :--- | ---: | ---: | :--- |
| **0 incoming links (Complete Orphans)** | **1,338** | **99.6%** | **Googlebot cannot discover or pass PageRank via crawl paths** |
| **1 incoming link (Weakly Linked)** | 4 | 0.3% | Bare minimum crawl path |
| **2 – 5 incoming links (Moderately Linked)**| 1 | 0.1% | Adequate baseline |
| **> 5 incoming links (Strongly Linked)** | 0 | 0.0% | No deeply networked articles |

### 5.2 Outgoing Link Distribution
- **Total internal links across all 1,343 articles:** `1,035` links (`0.77` links/post avg).
- **Articles with ZERO outgoing internal links:** `533` articles (`39.7%`).
- **Disproportionate Link Waste:**
  - `https://ipobulletin.com/about-us/` receives **811 links** (78.4% of all internal links on the site!). This occurred because the content generator appended a generic author/disclaimer paragraph linking to `/about-us/`.
  - High-value commercial and discovery hubs receive virtually no post equity:
    - `/upcoming-ipos/`: **8 links**
    - `/check-allotment/`: **9 links**
    - `/open-ipos/`: **23 links**
    - `/gmp-updates/`: **26 links**
    - `/listed-ipos/`: **44 links**
    - `https://ipobulletin.com/` (Home): **0 post body links**

### 5.3 Sample of Critical Orphan Educational Guides
These high-intent evergreen guides have zero incoming links from any of the 1,343 news articles:
1. `https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/` (Post 5851, 1001 words) — In-degree: 0
2. `https://ipobulletin.com/ipo-guides/anchor-investor-allocation-rules-sebi-lock-in/` — In-degree: 0
3. `https://ipobulletin.com/ipo-guides/ipo-allotment-process-lottery-algorithm-kfin-linkintime/` — In-degree: 0
4. `https://ipobulletin.com/ipo-guides/sme-ipo-risk-factors-liquidity-and-minimum-application/` — In-degree: 0
5. `https://ipobulletin.com/ipo-guides/t-plus-3-listing-timeline-sebi-reforms-explained/` — In-degree: 0

---

## 6. Thin-Page Audit & Content Depth

### 6.1 Body Word Count Distribution

| Word Count Bucket | Post Count | Share (%) | Content Quality Rating |
| :--- | ---: | ---: | :--- |
| **< 300 words (Thin Content)** | 4 | 0.3% | High Google Helpful Content System risk |
| **300 – 599 words (Borderline Depth)** | 436 | 32.5% | Vulnerable to quality downgrades |
| **600 – 999 words (Standard Coverage)**| 777 | 57.9% | Solid factual reporting depth |
| **≥ 1,000 words (Comprehensive / Deep)**| 126 | 9.4% | High-authority guide / analysis depth |

- **Minimum Word Count:** 265 words
- **Maximum Word Count:** 3,949 words
- **Average Word Count:** 698.1 words
- **Median Word Count:** 644 words

### 6.2 The 4 Thin Posts (< 300 Words)

| Post ID | Title | Word Count | URL | Recommended Action |
| ---: | :--- | ---: | :--- | :--- |
| `2984` | `Pre-IPO Valuation Adjustments and Promoter Dilution` | 265 | `/market-analysis/pre-ipo-valuation-adjustments.../` | Enrich with DRHP formula or 301 remap |
| `3012` | `SME IPO Minimum Bidding Lot Update` | 278 | `/ipo-news-analysis/sme-ipo-minimum-bidding.../` | Enrich with SEBI table or 301 to SME guide |
| `3105` | `Anchor Book Bidding Windows and Allotment Timeline` | 289 | `/ipo-news-analysis/anchor-book-bidding.../` | Merge into Anchor Allocation Guide |
| `3142` | `Registrar Transfer and Share Allotment Intimation` | 294 | `/ipo-news-analysis/registrar-transfer.../` | Merge into Check Allotment Guide |

---

## 7. AI Search Visibility Baseline (Gemini, ChatGPT, Perplexity)

### 7.1 Current Visibility Assessment
- **Status:** In our baseline evaluation against leading generative engines (Google Gemini, OpenAI ChatGPT, Perplexity AI), `ipobulletin.com` is **not yet cited** as a primary source for Indian IPO queries.
- **Root Cause Analysis:**
  1. **Absence of Clean Structured Schema:** The site previously had duplicate/conflicting JSON-LD headers between the theme and AIOSEO, confusing LLM ingestion crawlers.
  2. **The 99.6% Orphan Problem:** AI search citation models (like Perplexity and Gemini Grounding) follow high-PageRank internal networks. Unlinked articles have near-zero internal authority score.
  3. **Lack of Primary Grounded Data Tables:** AI engines prioritize tables with clear headers (`Issue Date`, `Price Band`, `Retail Quota`, `SEBI Source`) rather than freeform text summaries.
  4. **Domain Age & Authority Gap:** Competitors (Chittorgarh, InvestorGain, Economic Times, Moneycontrol) hold 10–20 years of backlink history. IPO Bulletin must compete on **precision, freshness, speed, and structured E-E-A-T**.

### 7.2 The 30 AI-Visibility Questions Framework
To systematically track visibility over time, we established a fixed baseline dataset stored in:
`data/ai_visibility_questions_30.csv`

The 30 questions span 6 critical query clusters:
1. **Live GMP & Premium Tracking (5 questions):** GMP definitions, calculation, Kostak rates, SEBI regulation status, listing price correlation.
2. **IPO Calendar & Discovery (5 questions):** Active IPOs today, 2026 calendar, SME pipeline, DRHP lookup, SME lot sizes.
3. **Allotment Status & Registrar Procedures (5 questions):** Link Intime by PAN, KFintech, rejection reasons, UPI mandate release timeline, multiple demat rules.
4. **Quotas, Categories & SEBI Regulations (5 questions):** Retail vs sNII vs bNII vs QIB, anchor 30/90 lock-in, T+3 timeline, 35% vs 10% retail rule, ₹2 lakh ceiling.
5. **High-Profile Entity Coverage (5 questions):** Tata Capital, Ather Energy, NTPC Green Energy, Hyundai Motor India, Swiggy.
6. **Listing Day Mechanics & Tax (5 questions):** STCG tax (20%), pre-open auction timing (9:00–9:45 AM), OFS vs Fresh Issue, allotment lottery algorithm, Cut-off price bidding.

*Raj will execute the manual monthly check using this CSV, logging citations across Gemini, ChatGPT, and Perplexity.*

---

## 8. Ranked Actionable Fix List

Below is the prioritized engineering and editorial roadmap to resolve the baseline findings:

```mermaid
flowchart TD
    subgraph P0["P0 — Critical Infrastructure (Week 1 / Items Q4-Q5)"]
        A1["Internal Linking Module (Q5)<br/>Connect 1,338 orphan posts to hubs & guides"]
        A2["Clean Schema Markup (Q4)<br/>Valid NewsArticle, Org, BreadcrumbList without AIOSEO dups"]
        A3["Legacy 301 Cleanup<br/>Remap 32 legacy category posts (/gmp-update/, etc.)"]
    end
    
    subgraph P1["P1 — Editorial Quality & SERP CTR (Week 2 / Items Q6-Q7)"]
        B1["Title Truncation Fix<br/>Cap pipeline headlines at 55-60 chars"]
        B2["Redirect Boilerplate Link Equity<br/>Repoint 811 /about-us/ links to /upcoming-ipos/ & /gmp-updates/"]
        B3["Content Quality Gate (Q6)<br/>Enforce SEBI rules table data/rules_sebi.json"]
    end

    subgraph P2["P2 — Depth & AI Grounding (Week 3 / Items Q8-Q9)"]
        C1["Enrich 436 Borderline Posts<br/>Add structured SEBI data tables & FAQ blocks"]
        C2["AI Visibility Guides (Q7)<br/>Deep evergreen guides designed for LLM citation"]
    end

    P0 --> P1 --> P2
```

### Priority 0: Critical Fixes (Execute Immediately)
1. **Build Deterministic Internal Linking Engine (Q5):**
   - *Problem:* 99.6% of articles are orphans; PageRank flow is completely blocked.
   - *Fix:* Programmatically insert 2–3 contextual links into each article pointing to: (a) parent company hub (`/ipo/{slug}/`), (b) relevant evergreen guide (`/ipo-guides/{slug}/`), (c) related recent story.
   - *Deliverable:* `data/internal_linking_proposal.csv` for Raj's approval.
2. **Standardize JSON-LD Schema (Q4):**
   - *Problem:* LLM citation engines and Google Rich Results require structured `NewsArticle`, `Author` (Rajesh Verma), `Publisher` (IPO Bulletin), and `BreadcrumbList`.
   - *Fix:* Deploy clean, non-conflicting schema on theme branch with AIOSEO deduplication guard.
3. **Consolidate Legacy URL Prefixes:**
   - *Problem:* 32 posts sit on legacy prefixes (`/gmp-update/`, `/financial-results/`, `/subscription-update/`).
   - *Fix:* Apply 301 redirects to canonical category endpoints.

### Priority 1: High-Impact SERP & CTR Improvements (Week 2)
4. **Constrain Headline Length to 55–60 Characters:**
   - *Problem:* 84.1% of titles exceed 70 characters and get truncated in search results.
   - *Fix:* Update `content/article_generator.py` and `content/headline_generator.py` with strict character cap rule: `50 <= len(headline) <= 60`.
5. **Repoint Internal Disclaimer Links Away from `/about-us/`:**
   - *Problem:* 811 internal links (78.4% of total link equity) are dumped into `/about-us/`.
   - *Fix:* Change article boilerplate generator to link dynamically to `/upcoming-ipos/`, `/gmp-updates/`, and `/check-allotment/`.
6. **Enforce Content Quality Gate (Q6):**
   - *Problem:* Unverified numeric claims risk algorithmic penalties.
   - *Fix:* Block publishing of any post whose numbers (anchor lock-in, quotas, dates) fail verification against `data/rules_sebi.json`.

### Priority 2: Depth & AI Citation Strategy (Week 3)
7. **Enrich Borderline Content (300–599 words):**
   - Expand the 436 borderline articles by embedding standard comparison tables and FAQ accordions.
8. **Target High-Intent AI Citation Clusters:**
   - Publish deep cornerstone guides for the 30 target questions with explicit tabular summaries and official SEBI/NSE/BSE regulatory citations.
