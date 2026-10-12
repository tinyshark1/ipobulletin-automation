---
name: neilpatel-seo-ai-visibility
description: Element-by-element SEO, Generative Engine Optimization (GEO), Answer Engine Optimization (AEO), and Search Everywhere Optimization skill modeled on Neil Patel (neilpatel.com / NP Digital) for IPO Bulletin (ipobulletin.com).
---

# Neil Patel SEO & AI Visibility Skill (`neilpatel-seo-ai-visibility`)

## Purpose
This skill translates the core SEO, **Generative Engine Optimization (GEO)**, **Answer Engine Optimization (AEO)**, and **Search Everywhere Optimization** methodologies from [neilpatel.com](https://neilpatel.com/) and NP Digital's 2026 research into **8 concrete, automated on-page and structured-data elements** for `ipobulletin.com`.

## When to Use
- Whenever generating, editing, or auditing articles in `content/article_generator.py`.
- Whenever building or updating JSON-LD structured data in `seo/ai_schema_builder.py` or `seo/neilpatel_elements.py`.
- Whenever optimizing hub pages (`/ipo-calendar/`, `/open-ipos/`, `/upcoming-ipos/`, `/gmp-updates/`, `/check-allotment/`, `/listed-ipos/`) and WordPress SEO headers (`wp-plugin/ipob-hubs/includes/seo.php`).

---

## Core Research Findings from Neil Patel / NP Digital Applied to IPO Bulletin

1. **What Content Performs Best in AI Search (NP Digital Study)**:
   - **Original Data & Proprietary Tables** achieve an **82% citation rate** across Google AI Overviews, Perplexity, and ChatGPT Search.
   - **Direct Comparison Matrices** (e.g., Peer P/E vs. Sector Benchmarks, Multi-Source GMP Comparison) achieve a **76% citation rate**.
   - **Atomic 40–60 Word Direct Answer Passages** placed immediately after question-based headings capture Featured Snippets and AI Overview summaries.
2. **Human vs. AI Content & Dwell-Time Signals (NP Digital Time-on-Page Study)**:
   - Pages that open with a scannable **Key Takeaways (TL;DR)** box, followed by right-aligned numerical tables and clear visual callouts, reduce bounce rates and increase reader time-on-page.
3. **Machine-Validated Authority (E-E-A-T for LLMs)**:
   - AI engines verify financial claims by checking whether an article's JSON-LD schema (`NewsArticle`) explicitly links to primary regulatory sources (`citation`: SEBI, NSE, BSE) and declares structured `Dataset` nodes for its tables.
4. **Search Everywhere & Topic Cluster Architecture**:
   - Ranking requires connecting every daily news "Spoke" article back to evergreen "Pillar Hubs" (`/ipo-calendar/`, `/open-ipos/`, `/gmp-updates/`, `/check-allotment/`, `/listed-ipos/`) with descriptive, intent-rich anchor text.
5. **Crawler Snippet & Discover Directives**:
   - Explicitly serving `max-image-preview:large, max-snippet:-1, max-video-preview:-1` in `robots` meta tags unlocks full-width Google Discover cards and unrestricted AI Overview passage extraction.

---

## The 8 Elements Overview

| Element # | Element Name | On-Page / Technical Implementation | Target Engine |
| :--- | :--- | :--- | :--- |
| **Element 1** | **Executive Key Takeaways Box (`<div class="ipo-key-takeaways">`)** | 3-bullet scannable investor summary right after the opening dateline paragraph | Dwell Time, Google Discover, AI Overviews |
| **Element 2** | **GEO Atomic Direct-Answer Lead (`<p class="ipo-direct-answer">`)** | 40–75 word self-contained dateline answer naming Entity, Event, ₹ Size, Price Band, and Exchange | Google AI Overviews, Perplexity, Gemini, Speakable |
| **Element 3** | **Original Data & Comparison Tables (`<table>` + `Dataset` Schema)** | Chronological Dates Table, Lot Economics Table, and Sector Peer Valuation Comparison Table | AI Search Citations (82% / 76% rate), Google Dataset Search |
| **Element 4** | **AEO Conversational Question Headings (6–10 Words)** | `<h2>` and `<h3>` headings phrased around real investor search intent followed by a 2-sentence direct answer | Featured Snippets, People Also Ask (PAA), Voice Search |
| **Element 5** | **Machine-Validated Authority & Primary Citations (`citation` + `mentions`)** | Inline links + JSON-LD `citation` array pointing to `nseindia.com`, `bseindia.com`, `sebi.gov.in` & named trackers | Google YMYL E-E-A-T, ChatGPT Search, Perplexity |
| **Element 6** | **Inline Financial Glossary & Defined Terms (`DefinedTerm`)** | Plain-English inline definitions of `RHP`, `DRHP`, `OFS`, `QIB`, `sNII`, `bNII`, `ASBA`, `T+3`, `RoNW` | Zero-Click Definitions, Beginner Investor Retention |
| **Element 7** | **Pillar-Spoke Topic Cluster Internal Linking** | 2–3 contextual internal links per article pointing to IPO Bulletin's live Pillar Hubs with descriptive anchors | Crawl Depth, PageRank Flow, Sitelinks |
| **Element 8** | **CTR Headline/Meta Formula & `max-snippet:-1` Directives** | 55–85 char Entity-First Headline + 140–160 char Meta Description + `max-image-preview:large, max-snippet:-1` | SERP CTR, Google Discover, AI Snippet Length |

---

## Skill Files & Code Integration
- **[elements_guide.md](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/neilpatel-seo-ai-visibility/elements_guide.md)**: Detailed element-by-element rules loaded automatically into `content/article_generator.py` (`build_system_instruction()`).
- **[ai_visibility_checklist.md](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/neilpatel-seo-ai-visibility/ai_visibility_checklist.md)**: Pre-publish verification checklist and scoring criteria.
- **[seo/neilpatel_elements.py](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/seo/neilpatel_elements.py)**: Python implementation that enforces, injects, extracts, and scores all 8 elements on every generated article.
- **[seo/ai_schema_builder.py](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/seo/ai_schema_builder.py)**: Injects `citation`, `about`, `mentions`, `.ipo-key-takeaways` speakable selectors, and `Dataset` schema nodes into the JSON-LD `@graph`.
