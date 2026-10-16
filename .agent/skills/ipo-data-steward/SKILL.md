---
name: ipo-data-steward
description: Stewards and reconciles core IPO and stock parameters across primary exchange feeds, regulatory filings, live homepage tabs, and API endpoints.
---

# IPO Data Steward (`ipo-data-steward`)

Use this skill to inspect, verify, reconcile, and audit the accuracy of IPO calendar data, issue parameters, and exchange status across **IPO Bulletin (`ipobulletin.com`)**, the live `/upcoming-ipos/`, `/open-ipos/`, `/listed-ipos/` archives, homepage tabs, and `api.ipobulletin.com`.

## Companion Files
- [data_verification_checklist.md](data_verification_checklist.md) — Operational audit protocol and verification checklist for IPO dates, issue sizes, price bands, and lifecycle status transitions.

---

## 1. Primary Source Hierarchy

All core IPO parameters published on IPO Bulletin must adhere to the strict primary-source authority chain:

1. **Exchange Portals (Supreme Authority)**:
   - NSE Issue Information (`nseindia.com/market-data/issue-information`)
   - BSE IPO Portal (`bseindia.com/markets/publicIssues/`)
2. **Regulatory Prospectus Filings**:
   - Red Herring Prospectus (RHP) & Draft Red Herring Prospectus (DRHP) filed with SEBI (`sebi.gov.in`).
3. **Official Registrar Disclosures**:
   - Link Intime, KFintech, Bigshare Services, Cameo, Skyline, Maashitla allotment portals.
4. **Secondary Trackers (Cross-Check Only)**:
   - IPO Guru, Chittorgarh, IPOWatch. Secondary trackers are utilized solely for cross-checking sentiment or detecting breaking announcements; parameters are never finalized without exchange or prospectus confirmation.

---

## 2. Five Critical Data Fields & Verification Rules

### 1. Issue Timeline Dates
- **Bidding Dates**: Explicit Open Date and Close Date (`YYYY-MM-DD`). Never extrapolate dates from unverified news reports.
- **Basis of Allotment Date**: Expected date registrar finalizes allocation.
- **Refunds & Demat Credit Date**: Expected date for unblocking ASBA funds and crediting shares.
- **Listing Date**: Confirmed exchange debut date.

### 2. Issue Structure (Fresh Issue vs Offer for Sale)
- **Total Issue Size**: Total value in ₹ Crores.
- **Fresh Issue Component**: Capital raised for company balance sheet expansion (new equity).
- **Offer for Sale (OFS) Component**: Proceeds directed to selling shareholders/promoters (zero capital to company).
- Both components must sum exactly to the total issue size:
  $$\text{Total Issue Size} = \text{Fresh Issue} + \text{OFS}$$

### 3. Price Band & Lot Size
- **Floor Price & Cap Price**: Explicit lower and upper bounds (e.g. `₹371 to ₹390 per share`).
- **Minimum Bid Lot**: Exact number of shares per lot (e.g. `38 shares`).
- **Minimum Retail Application Amount**: $\text{Cap Price} \times \text{Lot Size}$ (e.g. `₹390 × 38 = ₹14,820`), strictly within the SEBI retail threshold ($\le ₹2,00,000$).
- **Small HNI (sNII) Minimum**: Lowest multiple exceeding $₹2,00,000$ (e.g. 14 lots).
- **Big HNI (bNII) Minimum**: Lowest multiple exceeding $₹10,00,000$ (e.g. 68 lots).

### 4. Board & Exchange Classification
- **Mainboard**: Listed on NSE EQ and BSE A/B groups.
- **SME Board**: Listed on NSE Emerge or BSE SME. SME issues carry higher minimum application thresholds (typically $\ge ₹1,00,000$ to $₹1,25,000$ per lot).

### 5. Lifecycle Status Transition Rules
- `upcoming`: Issue filed DRHP/RHP or announced, but bidding has not opened.
- `active` / `open`: Bidding window open (10:00 IST Day 1 to 17:00 IST Close Day).
- `closed`: Bidding ended; awaiting allotment or listing.
- `listed`: Shares actively trading on NSE/BSE secondary markets.

---

## 3. Discrepancy Reconciliation Protocol

When data feeds disagree:

1. **Date Shift or Postponement**:
   - If an issuer extends bidding dates (common in SME issues or undersubscribed book-building), update the `close_date` immediately and tag the issue with a prominent notice: `Bidding extended through <New Date>`.
2. **Price Band Revisions**:
   - If an issuer lowers or raises price band (triggering mandatory 3-day bidding extension under SEBI ICDR), update floor and cap prices, re-compute retail lot value, and log the revision.
3. **Outlier or Conflicted Numbers**:
   - If secondary trackers show differing issue sizes, inspect the Cover Page of the RHP filed on SEBI's portal to confirm exact rupee values.

---

## 4. Fictional Entity Example

### Scenario: Acme Tools Ltd Mainboard IPO
- **Legal Entity**: Acme Tools Limited
- **Exchange Symbol**: `ACMETOOLS` (NSE) / `543999` (BSE)
- **Issue Size**: ₹600.00 Cr (Fresh Issue: ₹450.00 Cr; OFS: ₹150.00 Cr)
- **Price Band**: ₹371 to ₹390 per share
- **Lot Size**: 38 shares
- **Retail Minimum**: ₹14,820 (1 lot)
- **Registrar**: Link Intime India Private Limited
- **Timeline**: Bidding Nov 4–Nov 6, Allotment Nov 7, Listing Nov 11
