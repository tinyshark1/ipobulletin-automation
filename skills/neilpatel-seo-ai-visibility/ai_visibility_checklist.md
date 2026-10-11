# Neil Patel SEO & AI Visibility — 8-Element Pre-Publish Checklist (`ai_visibility_checklist.md`)

Use this checklist (automated via `seo/neilpatel_elements.py :: score_neilpatel_elements()`) to audit any IPO Bulletin article or hub page before or after publishing.

---

## Automated 8-Element Scoring Rubric (100 Points Total)

| # | Element | Check Criteria | Points |
| :--- | :--- | :--- | :--- |
| **1** | **Executive Key Takeaways Box** | Contains `<div class="ipo-key-takeaways">` with 3 factual `<li>` summary bullets near the top of the article. | **15 pts** |
| **2** | **GEO Atomic Direct-Answer Lead** | Opening `<p class="ipo-direct-answer">` starts with capitalized dateline (`MUMBAI` / `NEW DELHI`) and delivers a 35–95 word self-contained summary. | **15 pts** |
| **3** | **Original Data & Comparison Tables** | Contains $\ge 2$ clean HTML `<table>` elements with right-aligned numerical cells (`tabular-nums`) and zero empty/`N/A` rows; generates `Dataset` JSON-LD. | **15 pts** |
| **4** | **AEO Conversational Question Headings** | Contains $\ge 3$ question-phrased `<h3>` headings ending in `?` (ideally 6–12 words) each followed immediately by a `<p>` direct answer. | **15 pts** |
| **5** | **Machine-Validated Authority & Primary Citations** | Links to $\ge 1$ primary regulatory/exchange domain (`nseindia.com`, `bseindia.com`, `sebi.gov.in`, `rbi.org.in`) AND attributes $\ge 2$ named market sources; populates JSON-LD `citation`. | **15 pts** |
| **6** | **Inline Financial Glossary Definitions** | Explains at least 2 primary-market terms inline (`RHP`, `DRHP`, `OFS`, `Fresh Issue`, `QIB`, `sNII`, `bNII`, `ASBA`, `RoNW`, `P/E`). | **5 pts** |
| **7** | **Pillar-Spoke Topic Cluster Links** | Contains $\ge 2$ contextual internal links to `https://ipobulletin.com/...` Pillar Hubs (`/ipo-calendar/`, `/open-ipos/`, `/gmp-updates/`, `/check-allotment/`, `/listed-ipos/`). | **10 pts** |
| **8** | **CTR Title & Meta Excerpt Precision** | Title is 50–90 chars with Entity-Action separator (`:` or `—`); Meta Excerpt is 110–170 chars with concrete facts. | **10 pts** |

---

## Site-Wide Technical & AI Visibility Verification
- [x] **Robots Meta Directive (`wp-plugin/ipob-hubs/includes/seo.php`)**: Indexable pages emit `index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1`.
- [x] **JSON-LD Multi-Entity `@graph` (`seo/ai_schema_builder.py`)**: Includes `NewsArticle` (with `speakable`, `citation`, `about`, `mentions`), `BreadcrumbList`, `FAQPage`, `FinancialProduct`, and `Dataset`.
- [x] **Living Hub Pages (`research/ipo_calendar_updater.py`)**: `/ipo-calendar/` and `/open-ipos/` auto-refresh on schedule with an explicit `Last updated: <DD Mon YYYY, HH:MM IST>` freshness badge.
- [x] **SEBI Compliance Guardrails**: Neutral "What to check before applying" box and mandatory SEBI statutory disclaimer present on 100% of articles; zero buy/sell/subscribe verdicts.
