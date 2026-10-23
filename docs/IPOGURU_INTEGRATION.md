# IPO Guru Developer API (v2) Integration Architecture & Operational Runbook

**Target Repository**: `tinyshark1/ipobulletin-automation`  
**Base URL**: `https://www.ipoguru.in/api/v2`  
**Authentication**: Passed via request header: `X-API-KEY: ${{ secrets.IPOGURU_API_KEY }}`  
**Cache Location**: `data/ipoguru_cache.json`  

---

## 1. Endpoint Analysis: Maximizing Value per Call

On the Free Evaluation Tier (10 requests/day, 1 req/min limit, reset midnight IST), minimizing API calls is essential. The v2 API exposes:

1. **`GET /api/v2/gmp?status=open` (Single Highest-Leverage Call)**:
   - Returns live Grey Market Premium (GMP), estimated listing prices, percentage changes, and status for all active and upcoming Mainboard and SME issues in a single response.
   - Used to populate the Live GMP Tracker and Article GMP infoboxes.
2. **`GET /api/v2/ipos?status=open` (Calendar & Dates)**:
   - Returns open/upcoming IPOs with parsed issue dates (open, close, allotment, listing), price bands, lot sizes, and issue sizes.
3. **`GET /api/v2/ipos/{slug}` (Detail & Subscription Drill-down)**:
   - Returns category-wise subscription multiples (QIB, NII, Retail, Employee, Total) and registrar information for a specific IPO issue.

---

## 2. Daily Call Budget & Scheduling

To maintain a 100% safety buffer and avoid ever hitting the 10 requests/day ceiling:
- **Maximum Scheduled Calls**: **4–6 calls per day** (leaving 4 spare calls for ad-hoc checks or network retries).
- **Hard Code Guard**: Hard ceiling of **8 calls/day** in `research/ipoguru_client.py`. Any call attempt beyond 8 is automatically blocked.
- **Rate Guard**: Minimum 60-second gap enforced between consecutive calls.

### Execution Schedule:
| Time (IST) | Trigger Context | Targeted Endpoints | Budget Impact |
| :--- | :--- | :--- | :---: |
| **06:45 / 08:30 IST** | `daily-maintenance.yml` | `/gmp?status=open` + `/ipos?status=open` | 2 calls |
| **13:30 IST** | `ipoguru-sync.yml` | `/gmp?status=open` (+ up to 1-2 active slugs) | 1–2 calls |
| **17:30 IST** | `ipoguru-sync.yml` | `/gmp?status=open` (final close GMP) | 1 call |
| **Total Daily Usage** | | | **4–5 calls / day** (Safe margin: 5–6 calls remaining) |

> [!IMPORTANT]
> **Zero Impact on Hourly Publishing Runs**: Hourly article publishing (`publish.yml`) and frontend rendering **NEVER** call the live IPO Guru API directly. They read strictly from `data/ipoguru_cache.json`. If the key is missing or the API is unreachable, the system transparently falls back to existing sources and never halts publishing.

---

## 3. GitHub Actions Minutes Impact

- **Morning Sync (06:45 IST)**: Executed inside `daily-maintenance.yml` -> **0 extra minutes**.
- **Midday & Evening Sync (13:30 & 17:30 IST)**: Executed via `.github/workflows/ipoguru-sync.yml`:
  - 2 runs/day × 30 days = 60 runs/month.
  - Typical job duration: ~20 seconds (~1 min billed).
  - **Estimated Actions Usage Added**: **~45–60 minutes / month** (well within our 1,800 min/mo budget).

---

## 4. Editorial Grounding & Terms of Service Audit

### Primary Source Integrity
1. **Fact Grounding**: Primary facts, financial numbers, issue sizes, dates, and valuations in published articles remain strictly anchored to official regulatory filings:
   - **NSE & BSE India** exchange disclosures
   - **SEBI** filings and official circulars
   - **RHP & DRHP** offer documents
2. **IPO Guru Role**: Secondary cross-verification, live GMP sentiment tracking, and supplementary subscription multiples.

### IPO Guru Terms of Service & Commercial Usage
- **Intellectual Property**: IPO Guru materials are proprietary. The Free Evaluation Tier is intended for personal/developer testing. Commercial scaling requires a paid tier (~₹99 to ₹499/month).
- **Attribution**: IPO Guru terms require proper attribution when utilizing their data feeds.
- **Attribution Policy**:
  - The cache declares `"attribution_url": "https://www.ipoguru.in/"` and `"attribution_notice": "Data cross-referenced with IPO Guru (https://www.ipoguru.in/)."`.
  - The live GMP tracker credits official exchange data and grey-market consensus dealers with clear disclaimers that GMP is unofficial.

---

## 5. Cache contract 2.0.0 (N8, 24 Oct 2026)

**Order of calls.** The day's first sync calls `/ipos?status=open` **before** `/gmp?status=open`.
Lot size, issue dates and issue size only exist on the calendar rows, and the calendar call is the one that
was being skipped: the cache of 23 Oct 18:34 IST carried `calls_today: 2` with GMP only and `"ipos": []`, so
every homepage card lost its lot size and dates while the GMP number still sat in the same file.

**One calendar call a day.** `_meta.calendar_date_ist` records the day the calendar last returned rows;
later runs the same day refresh GMP only (`_meta.calendar_updated_at` shows when the rows landed).

**The 60 s guard vs one run.** `sync_ipoguru(..., wait_between_calls=True)` (the CLI default,
`--no-wait` to disable) sleeps out the remainder of the guard instead of dropping the second call, so a single
scheduled run can refresh the calendar and the GMP together. The library default stays `False` so tests never
sleep.

**An empty answer never wipes good data.** When `/ipos` or `/gmp` returns nothing, the previous rows are kept
and `_meta.ipos_stale_since` / `_meta.gmp_stale_since` is stamped with the first empty answer of the run.
`_meta.last_good_counts` keeps the size of the last good payload. `tools/sync_ipoguru.py` prints both markers
and the names of calendar rows that carry no lot size.

**Row shape (GMP table).** Each row now also carries `slug`, `price_band`, `gmp_percent`, `gmp_label`
("Updated 23 Oct 2026, 6:00 PM IST", taken from the GMP's own `updated_at`, not the file's), `unofficial: true`,
`lot_size`, `lot_label` ("12 Shares" or "To be announced") and `lot_source`.

**Matching.** Issues are matched on the normalised company name **or** the slug, so IPO Guru's "Jio Platforms"
and the site's "Jio Platforms Limited" resolve to the same row (`norm_name()`, `slug_key()`, `keys_for()`).
Lot sizes are read from any of `lot_size`, `lotSize`, `lot`, `minQty`, `min_qty`, `minimum_lot`, `min_lot`,
`board_lot`, in that order.

**Lot-size fallback chain.** IPO Guru calendar row -> any other feed row for the same issue -> `To be announced`
(never `n/a` for an open issue whose size is genuinely unpublished).
