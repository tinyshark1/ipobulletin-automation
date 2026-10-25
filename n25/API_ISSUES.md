# IPO Bulletin API Defect Report (N25)

Generated during N25 implementation on 25 Oct 2026 by testing `https://api.ipobulletin.com`.

## Summary of Findings
- Total raw rows inspected: 38 GMP + 40 Upcoming = 78 rows
- Total issues categorized: 17

## Detailed Defect List & Fixes for `ipo-bulletin-gcp`

### 1. [Stray Suffix in Name] Tonbo Imaging Closed (ID: 158)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Tonbo Imaging' and status stored in the 'status' column only.

### 2. [Stray Suffix in Name] Sahajanand Medical Closed (ID: 160)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Sahajanand Medical' and status stored in the 'status' column only.

### 3. [Stray Suffix in Name] Paras Healthcare Closed (ID: 167)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Paras Healthcare' and status stored in the 'status' column only.

### 4. [Stray Suffix in Name] Zetwerk Closed (ID: 159)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Zetwerk' and status stored in the 'status' column only.

### 5. [Stray Suffix in Name] Nityas Gems Closed (ID: 113)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Nityas Gems' and status stored in the 'status' column only.

### 6. [Stray Suffix in Name] Shah Investor's Closed (ID: 114)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Shah Investor's' and status stored in the 'status' column only.

### 7. [Stray Suffix in Name] German Green Steel Closed (ID: 115)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'German Green Steel' and status stored in the 'status' column only.

### 8. [Stray Suffix in Name] R.K.Fashion Open (ID: 116)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Open'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'R.K.Fashion' and status stored in the 'status' column only.

### 9. [Stray Suffix in Name] Omara Ventures Open (ID: 117)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Open'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Omara Ventures' and status stored in the 'status' column only.

### 10. [Stray Suffix in Name] Papadmalji Agro Closed (ID: 118)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Papadmalji Agro' and status stored in the 'status' column only.

### 11. [Stray Suffix in Name] Acme Universal Closed (ID: 120)
- **Field**: `ipo_name`
- **Defect**: Name ends with status suffix 'Closed'.
- **Recommended Fix in `ipo-bulletin-gcp`**: In ipo-bulletin-gcp crawler / scraper: strip status suffix when inserting/updating companies table. Company should be named 'Acme Universal' and status stored in the 'status' column only.

### 12. [Duplicate Company in GMP] Bonfiglioli Transmissions Limited (ID: 132)
- **Field**: `slug / ipo_name`
- **Defect**: Appears multiple times in GMP feed (IDs 157 and 132).
- **Recommended Fix in `ipo-bulletin-gcp`**: Enforce UNIQUE constraint on company/slug in the GMP scraper upsert, or merge multiple quotes by taking the latest observation.

### 13. [Duplicate Company in GMP] Paras Healthcare Limited (ID: 145)
- **Field**: `slug / ipo_name`
- **Defect**: Appears multiple times in GMP feed (IDs 156 and 145).
- **Recommended Fix in `ipo-bulletin-gcp`**: Enforce UNIQUE constraint on company/slug in the GMP scraper upsert, or merge multiple quotes by taking the latest observation.

### 14. [Non-IPO Exchange/Entity in IPO Feed] National Stock Exchange of India Limited (ID: 16)
- **Field**: `ipo_name`
- **Defect**: 'National Stock Exchange of India Limited' is an equity stock exchange or social enterprise listing, not a public IPO issue.
- **Recommended Fix in `ipo-bulletin-gcp`**: Filter out known exchanges and non-standard securities during the ingestion pipeline in ipo-bulletin-gcp.

### 15. [Non-IPO Exchange/Entity in IPO Feed] Rays of Belief Limited- For Profit Social Enterprise (FPSE) (ID: 36)
- **Field**: `ipo_name`
- **Defect**: 'Rays of Belief Limited- For Profit Social Enterprise (FPSE)' is an equity stock exchange or social enterprise listing, not a public IPO issue.
- **Recommended Fix in `ipo-bulletin-gcp`**: Filter out known exchanges and non-standard securities during the ingestion pipeline in ipo-bulletin-gcp.

### 16. [Incorrect Status Calculation] Core4 Engineers (ID: 152)
- **Field**: `status`
- **Defect**: Core4 Engineers has status 'upcoming', but dates (open 23 Oct, close 27 Oct) indicate it is currently 'open'.
- **Recommended Fix in `ipo-bulletin-gcp`**: Recalculate status dynamically in the API based on IST current date vs open_date and close_date, rather than storing a stale status.

### 17. [Null Attributes for Upcoming IPOs] 55 rows without dates, 78 without lot size (ID: Multiple)
- **Field**: `open_date, close_date, lot_size, price_band`
- **Defect**: Many upcoming IPO rows lack issue dates, lot size, or price bands, leaving website cards dependent on secondary fallbacks.
- **Recommended Fix in `ipo-bulletin-gcp`**: Schedule daily backfill job in ipo-bulletin-gcp from NSE/BSE filings and Chittorgarh/IPOGuru data to populate missing issue parameters.
