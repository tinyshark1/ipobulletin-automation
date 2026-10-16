# IPO Hub Quality & Indexation Checklist

Scorecard to evaluate and certify evergreen IPO and Stock hubs on **IPO Bulletin (`ipobulletin.com`)** prior to sitemap inclusion and indexation.

## 1. Hub Structural Audit (Mandatory Blocks)

- [ ] **Block 1: Issue Snapshot**: Legal entity name, sector taxonomy, board classification (Mainboard/SME), issue type, and promoter holdings.
- [ ] **Block 2: Financials Table**: At least 3 years of restated financials (Revenue, EBITDA, PAT, RoNW, EPS, NAV) with verified figures.
- [ ] **Block 3: Peer Comparison**: Benchmark table with 2–4 listed sector peers displaying P/E, P/B, RoNW, and market cap.
- [ ] **Block 4: Subscription & Registrar Portal**: Subscription multiples by category + direct registrar allotment link.
- [ ] **Block 5: Grey Market Sentiment**: Dual-sourced GMP quote with IST observation timestamp and cautionary risk warning.
- [ ] **Block 6: Linked Articles Feed**: Automatic feed showing published analytical posts tagged with this entity term.

## 2. Thin-Hub Prevention & Indexing Criteria

- [ ] **Article Depth Threshold**: Hub links to $\ge 2$ substantive, published analytical articles.
- [ ] **No Placeholder Data**: Zero "TBD", "N/A", or blank table rows. Unannounced parameters must be marked with descriptive context (e.g. "To be determined upon RHP filing").
- [ ] **Sitemap Certification**: Only certified hubs meeting all 6 blocks and article depth are added to `ipob_ipo-sitemap.xml`. Uncertified hubs carry `noindex`.

## 3. SEO & URL Hygiene

- [ ] **Clean Slug**: Clean corporate slug (e.g. `/ipo/acme-tools-ipo/`), never containing auto-incremented suffixes like `-2`, `-3`, or trailing numbers.
- [ ] **Exact Single Entity**: Does not duplicate an existing stock hub (`/stock/<symbol>/`) or another IPO hub.
- [ ] **Valid Schema**: JSON-LD `CollectionPage` or `FinancialProduct` schema with complete `BreadcrumbList`.
- [ ] **Internal Links**: At least 3 existing related posts link back to this hub within their first 150 words.
