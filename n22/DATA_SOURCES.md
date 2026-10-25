# N22 §3.3 — IPO Data Sources

## Primary Feeds

| Feed | Type | Purpose | Stale TTL |
|------|------|---------|-----------|
| NSE India IPO API | Official exchange | Open/upcoming/closed/listed IPO master list | 15 min |
| BSE India IPO API | Official exchange | Cross-reference + missing SME issues | 15 min |
| SEBI filings (RHP/DRHP) | Official regulator | Pipeline (DRHP→RHP filing stage) | 1 hour |

## Secondary / Fallback Feeds

| Feed | Type | Purpose | Stale TTL |
|------|------|---------|-----------|
| IPO-Guru | Private aggregator | GMP (grey market premium) + subscription | 30 min |
| Investorgain | Private aggregator | GMP cross-check + fallback | 30 min |
| Trendlyne | Private aggregator | Allotment status verification | 30 min |

## WordPress Integration

| Component | Source | Notes |
|-----------|--------|-------|
| `IPOB_Data::get_merged_snapshot()` | `wp-content/plugins/ipob-data/` | Merges all feeds, dedupes by normalised name |
| `ipob_ipoguru_rows()` | `wp_options` key `ipob_data` | Bridge rows the snapshot may miss |
| Hub term meta (`ipob_ipo` taxonomy) | WordPress term meta | Fallback source for §3.3 render-time fallback |

## Render-Time Resolution (§3.1)

List pages (`/open-ipos/`, `/upcoming-ipos/`, `/listed-ipos/`, `/recently-closed-ipos/`) call
`ipob_all_issues()` → `IPOB_Data::get_merged_snapshot()` + `ipob_ipoguru_rows()`, then filter by
`ipob_issue_status()` (Asia/Kolkata timezone). This is the **single source of truth** — no page
table may be built from any other data.

## Fallback (§3.3)

When the merged snapshot has no closed or listed rows, `ipob_fallback_closed_listed()` builds them
from `ipob_ipo` hub term meta (close_date, listing_date, price_band, lot_size, gmp, subscription).
This ensures Recently Closed and Listed pages are never empty.
