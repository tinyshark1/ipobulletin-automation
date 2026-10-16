---
name: ipo-hub-builder
description: Builds, structures, and maintains evergreen IPO and stock hub pages (/ipo/<slug>/, /stock/<symbol>/) with lifecycle milestones, financial data tables, linked articles, and schema.
---

# IPO Hub Builder (`ipo-hub-builder`)

Use this skill to design, build, populate, and audit evergreen IPO and stock hub pages on **IPO Bulletin (`ipobulletin.com`)**. Hub pages (`/ipo/<slug>/` and `/stock/<symbol>/`) serve as the core topical authority architecture that search engines rank long-term.

## Companion Files
- [hub_quality_checklist.md](hub_quality_checklist.md) — Pre-indexation quality scorecard, thin-hub prevention rules, and required structural blocks.

---

## 1. Six-Stage IPO Lifecycle Timeline

Every IPO hub page tracks the issuing company through a structured 6-stage lifecycle:

```
[1. DRHP Filed] ──> [2. SEBI Approved] ──> [3. Price Band & Dates]
                                                     │
[6. Results & Peers] <── [5. Listing Day] <── [4. Bidding & Allotment]
```

1. **DRHP Filed**: Initial draft prospectus filed with SEBI. Hub captures preliminary issue size, fresh issue vs OFS breakdown, lead managers, and business model summary.
2. **SEBI Approved**: Observation letter received from SEBI. Status transitions from `drhp` to `approved`.
3. **Issue Announced**: Confirmed price band (`₹X–₹Y`), lot size, bidding dates (open/close), basis of allotment date, and tentative listing date.
4. **Bidding & Allotment**: Daily subscription breakdown (QIB, NII, Retail multiples), registrar details with one-click allotment check widget, and live GMP updates.
5. **Listing Day**: Debut quote on NSE/BSE, listing gain/discount percentage, initial trading volume, and market capitalisation.
6. **Listed Stock Transition**: Historical IPO data preserved in an archival accordion; live exchange ticker, quarterly earnings, P/E multiples, and sector peer comparisons become active.

---

## 2. Mandatory Hub Data Elements

Every indexed hub must contain verified data across six standardized blocks:

### Block 1: Issue Snapshot & Identity
- Company legal name, brand name, and registered headquarters.
- Industry sector taxonomy (e.g. EV, IT Software, Quick Commerce, FMCG).
- Board classification: `Mainboard` or `SME (NSE Emerge / BSE SME)`.
- Issue Type: 100% Book Built or Fixed Price.
- Promoter holding: Pre-issue vs Post-issue shareholding percentage.

### Block 2: Financial Performance Ratios
Clean tabular financial summary across the last 3 fiscal years (sourced directly from RHP Restated Financial Statements):
- Total Revenue / Income (₹ Cr).
- EBITDA & EBITDA Margin (%).
- Profit After Tax (PAT) & Net Margin (%).
- Return on Net Worth (RoNW / RoE) (%).
- Net Asset Value (NAV) per share & Basic EPS.
- Price-to-Earnings (P/E) Multiple calculated at the upper price band.

### Block 3: Peer Group Valuation Comparison
Comparison table benchmarking the issuer against 2–4 listed industry peers:
- Peer Name, CMP, P/E Ratio, P/B Ratio, RoNW (%), and Market Cap.

### Block 4: Subscription & Registrar Allotment Portal
- Table displaying subscription demand by category (QIB, Non-Institutional/HNI, Retail Individual).
- Registrar name with direct URL link to their allotment search status page.

### Block 5: Grey Market Sentiment (GMP) Tracker
- Dual-sourced GMP quote with `Last updated: <timestamp IST>` tag and cautionary risk warning.

### Block 6: Linked Articles & Topical News Stream
- Reverse-chronological listing of all articles published on IPO Bulletin tagged with this hub term (`ipob_ipo` or `ipob_stock`).

---

## 3. Thin-Hub Prevention & Indexing Criteria

To protect crawl budget and avoid Search Console "Crawled – currently not indexed" quality flags:
1. **Minimum Content Threshold**: A hub page is marked `noindex` and excluded from `ipob_ipo-sitemap.xml` unless it meets:
   - Confirmed issue parameters (or filed DRHP details with key financials).
   - At least **2 published, in-depth analytical articles** linked to the hub.
2. **Junk & Duplicate Hub Elimination**:
   - Never create duplicate hub slugs (e.g. `acme-tools-ipo` vs `acme-tools-ltd-3`).
   - Generic phrase hubs without an underlying issuing corporate entity (e.g. `/ipo/fintech-ipo/`, `/ipo/asba-process-ipo/`) are strictly prohibited and redirected to `/ipo/` or relevant section pages.

---

## 4. Internal Linking & Schema Architecture

1. **Bi-Directional Linking**:
   - Every article covering an IPO must include a prominent contextual link to its hub page within the first 150 words:
     `"...according to the latest disclosures filed on the [Acme Tools IPO Hub](https://ipobulletin.com/ipo/acme-tools-ipo/)..."`
   - The hub must link back to all associated analytical pieces.
2. **Schema Markup**:
   - Emit valid JSON-LD `CollectionPage` or `FinancialProduct` schema with `BreadcrumbList` connecting Home $\rightarrow$ Upcoming IPOs $\rightarrow$ Entity Hub.
