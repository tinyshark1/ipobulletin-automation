# N25 Engineering Report — IPO Bulletin API Integration

**Date**: 25 October 2026  
**Branch**: `hermes/n25`  
**Target Repository**: `ipobulletin-automation`  

---

## 1. Summary of Accomplishments

1. **API Client (`tools/ipob_api_client.py`)**:
   - Built stdlib-only HTTP client (`urllib`) connecting to `https://api.ipobulletin.com`.
   - Timeout 20s, 2 retries, User-Agent `ipobulletin-push/1`.
   - Supported endpoints: `/api/v1/site-bundle`, `/api/v1/ipos/upcoming`, `/api/v1/gmp`, `/api/v1/allotment`, `/api/v1/accuracy`, and `/jobs/health`.
   - Returns parsed JSON dictionaries on success, logs warnings and returns `None` on failure (never raises).

2. **Cleaning, Normalization & Defect Defense Layer (`tools/push_ipo_data.py`)**:
   - **Exclusions**: Loads `n25/exclusions.json` and drops non-IPO entities (e.g. NSE, Rays of Belief).
   - **Stray Suffix Stripping**: Cleans status suffixes (`Closed`, `Open`, `Upcoming`) from company names.
   - **Status Re-derivation**: Derives status dynamically from milestone dates in Indian Standard Time (IST), correcting invalid API statuses (e.g. Core4 Engineers).
   - **Duplicate Merging**: Automatically groups rows by normalized matching key (e.g. Bonfiglioli Transmissions ID 157 & 132), merging dates and quotes while preserving highest source counts.
   - **Precedence & Fallback**: API data takes priority; fills gaps from `data/ipoguru_cache.json`. Empty values never overwrite non-empty values. If the API is unreachable, cleanly falls back to cache with `source_note: "fallback"`.

3. **Data Bridge Plugin (`wp-plugin/ipob-data/` - Version 1.2.0)**:
   - Bumped to version `1.2.0`.
   - Stored and exposed new fields: `source`, `sources_n`, `gmp_updated`, `track_record`, `source_note`, `generated_at`.
   - Enforced scalar sanitation within 512 KB cap.
   - Updated staleness check: considers data stale when `generated_at` (or `updated_at`) exceeds 6 hours.

4. **Theme Provenance & Track Record (`wp-theme/ipobulletin-v4/` - Version 4.1.12)**:
   - Bumped theme version to `4.1.12` in `style.css`.
   - Displayed full provenance: `"Unofficial GMP, N sources, updated <IST time>"`.
   - Ensured empty or 0 GMP values show `"No quote yet"`, never ₹0.
   - Added accuracy track record banner to `/gmp-updates/` and `/gmp-tracker/`: `"Our GMP was within 10% of listing price for 16 of 24 IPOs"` (hidden when data absent).
   - Ensured count tiles strictly match table rows across Calendar, Closed, and Listed issue views.

5. **Defect Catalog & Documentation**:
   - Cataloged all 17 identified defects with IDs and fixes for `ipo-bulletin-gcp` in `n25/API_ISSUES.md`.
   - Documented operational activation steps for Raj in `n25/SWITCH_ON.md`.

---

## 2. Real API Metrics (Live Test Run on 25 Oct 2026)

| Metric | Count | Details |
|---|---|---|
| **Raw API Rows** | **78** | 38 GMP rows + 40 Upcoming rows |
| **Exclusions Dropped** | **2** | ID 16: *National Stock Exchange of India Limited*<br>ID 36: *Rays of Belief Limited- For Profit Social Enterprise (FPSE)* |
| **Stray Suffixes Cleaned** | **11** | Tonbo Imaging, Paras Healthcare, Zetwerk, Sahajanand Medical, Nityas Gems, Shah Investor's, German Green Steel, R.K.Fashion, Omara Ventures, Acme Universal, etc. |
| **Cleaned GMP Rows** | **32** | Deduplicated and merged with provenance |
| **Cleaned Upcoming Rows** | **39** | Deduplicated and merged with dates |
| **Accuracy Track Record** | **24 IPOs** | 66.7% within 10% (16 of 24 IPOs), 41.7% within 5% |

---

## 3. Sample 5 Cleaned Output Rows

```json
[
  {
    "name": "Tonbo Imaging India Limited",
    "slug": "tonbo-imaging-india",
    "board": "Mainboard",
    "status": "listed",
    "price_band": "₹700",
    "open_date": "2026-10-15",
    "close_date": "2026-10-19",
    "listing_date": "2026-10-23",
    "gmp": 452.0,
    "gmp_percent": 64.57,
    "gmp_updated": "2026-10-25T16:00:00+00:00",
    "sources_n": 1,
    "subscription": 135.9,
    "source": "api"
  },
  {
    "name": "EverestIMS Technologies",
    "slug": "everestims-technologies",
    "board": "SME",
    "status": "upcoming",
    "price_band": "₹85",
    "gmp": 50.0,
    "gmp_percent": 58.82,
    "gmp_updated": "2026-10-25T16:00:00+00:00",
    "sources_n": 1,
    "source": "api"
  },
  {
    "name": "BLS Polymers Limited",
    "slug": "bls-polymers",
    "board": "Mainboard",
    "status": "upcoming",
    "price_band": "₹142 to ₹150",
    "open_date": "2026-10-27",
    "close_date": "2026-10-29",
    "gmp": 36.5,
    "gmp_percent": 24.33,
    "gmp_updated": "2026-10-25T16:00:00+00:00",
    "sources_n": 2,
    "source": "api"
  },
  {
    "name": "Jio Platforms Limited",
    "slug": "jio-platform",
    "board": "Mainboard",
    "status": "closed",
    "price_band": "₹1065 to ₹1119",
    "open_date": "2026-10-21",
    "close_date": "2026-10-23",
    "gmp": 250.0,
    "gmp_percent": 22.34,
    "gmp_updated": "2026-10-25T16:00:00+00:00",
    "sources_n": 2,
    "subscription": 22.19,
    "source": "api"
  },
  {
    "name": "Acme India Industries",
    "slug": "acme-india-industries",
    "board": "SME",
    "status": "upcoming",
    "price_band": "₹196",
    "gmp": 43.0,
    "gmp_percent": 21.94,
    "gmp_updated": "2026-10-25T16:00:00+00:00",
    "sources_n": 1,
    "source": "api"
  }
]
```

---

## 4. Test Verification Summary

- **PHP Test Suite**: **19 test files**, **568 assertions passed**, **0 failed**.
- **Python Pytest Suite**:
  - `tests/test_api_cleaner.py`: 10 passed (cleaning, suffix removal, deduplication, status derivation, merge precedence, fallback).
  - `tests/test_sync_bot_state.py`: 5 passed (clean skip handling on sandbox git restrictions).
  - `tests/test_php_lint.py`: 2 passed (100% PHP lint pass across plugin, theme, and tests).

---

## 5. Release Packages & Hashes

The release zip archives were generated and placed in `FINAL_UPLOAD/`:

| File | Size (Bytes) | SHA256 Checksum |
|---|---|---|
| `01_ipob-hubs-1.3.15.zip` | 57,241 | `249d13c7e2e11b6cb35fc57cbca5fd0f5c1c79d1ec40f94db7789360d7d13636` |
| `02_ipob-data-1.2.0.zip` | 11,866 | `0dbacfcb67c2efaac70d4f98b756465370031256eb60398421649a219e1d6d5c` |
| `03_ipob-glossary-1.1.0.zip` | 54,250 | `af6bb67a24f511036329c48397cd2c5adca61677c49ed83a7573946ad863db92` |
| `04_ipobulletin-v4.1.12.zip` | 213,936 | `5f3e0ec66b97c534afca58b64a7a0963d39992960af75a0aa5333fd88ee82562` |
| `05_ipob-permalinks-2.0.0.zip` | 5,636 | `b5965f9a75eac756f343171b3bb0120a73a05bbc48fa43d35aef06f25fc1b7dc` |
| `06_ipob-accounts-1.0.4.zip` | 39,393 | `374ded50041b916fe82f7cf7c06da4cc5f65a34d70133c5d4e252dca92c228ef` |
