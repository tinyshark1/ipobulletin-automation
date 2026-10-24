# Data Sources for Stock Landing Pages (A4)

Stock landing pages (`/stocks/<company-slug>/`) display a key facts table. Each
field below is populated **only** from the sources listed. Fields without a
licensed or open source are **omitted** (never left blank, never scraped).

| Field              | Source (in repo / data / API)                              | Live? | Notes |
|--------------------|-------------------------------------------------------------|-------|-------|
| Company name       | `data/entity_map.json` → `stocks[].name`                    | Open  | NSE/BSE tick data via NSEPy; local cache refreshed daily |
| NSE symbol          | `data/entity_map.json` → `stocks[].nse_symbol`              | Open  | Used as the `<company-slug>` segment |
| BSE code            | `data/entity_map.json` → `stocks[].bse_code` (if present)   | Open  | — |
| ISIN                | `data/entity_map.json` → `stocks[].isin`                    | Open  | ISO 6166 format |
| Sector / industry   | `data/entity_map.json` → `stocks[].sector`                  | Open  | As reported in company filings |
| Exchange            | Hard-coded: NSE / BSE (from `nse_symbol` / `bse_code` presence) | — | NSE if symbol present, BSE if code present |
| Listing date        | `data/entity_map.json` → `stocks[].listing_date`            | Open  | YYYY-MM-DD |
| Market cap          | `api.ipobulletin.com/stocks/<symbol>/metrics` (IPOB own data) | Closed* | *IPOB's own computed data; not third-party scraped |
| Last price          | `api.ipobulletin.com/stocks/<symbol>/price`                 | Closed* | *From NSE/BSE via IPOB cache; not scraped live |
| 52-week high/low     | `api.ipobulletin.com/stocks/<symbol>/range`                 | Closed* | *From NSE/BSE via IPOB cache |

## Sources with no open/licensed data available

| Field               | Why none                          | Candidate sources for Raj to approve |
|---------------------|-----------------------------------|--------------------------------------|
| P/E ratio           | Not in local cache                | NSE API (paid), Trendlyne (paid)     |
| Dividend yield      | Not in local cache                | NSE API, BSE India                   |
| ROE / ROCE          | Not in local cache                | Screener.in (open), Trendlyne (paid) |
| Debt-to-equity      | Not in local cache                | Screener.in (open)                   |

## Candidate open / licensed sources to request

1. **Screener.in** — free registration, provides quarterly financials,
   ratios (ROE, ROCE, debt/equity, P/E). API rate-limited but suitable
   for daily updates of ~200 listed companies.
2. **NSE India** `nseindia.com` — official market data API (requires
   NDA for programmatic access). Provides real-time price, market cap,
   52-week range, and corporate actions.
3. **Trendlyne** — commercial platform with REST API for Indian equities.
   Richer data but paid subscription.
