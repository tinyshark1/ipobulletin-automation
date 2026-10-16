# IPO Data Verification & Quality Audit Checklist

Operational checklist for verifying IPO issue parameters across **IPO Bulletin (`ipobulletin.com`)**.

## 1. Primary Source Verification

- [ ] **Exchange Confirmation**: Confirmed on NSE Issue Information or BSE Public Issues portal.
- [ ] **Prospectus Grounded**: Issue parameters verified against the official RHP/DRHP cover page on SEBI.
- [ ] **Registrar Confirmed**: Registrar name verified against RHP Section 1 ("General Information").

## 2. Parameter Mathematical Integrity

- [ ] **Issue Size Equation**: Fresh Issue + OFS = Total Issue Size (exact crore sum).
- [ ] **Price Band Spread**: Floor price strictly less than Cap price (unless 100% fixed price). Cap price $\le 1.20 \times \text{Floor Price}$ (SEBI 20% band rule).
- [ ] **Retail Lot Math**: Cap Price $\times$ Lot Size $\le ₹2,00,000$.
- [ ] **HNI Application Thresholds**:
  - Small HNI (sNII): Minimum bid value $> ₹2,00,000$ and $\le ₹10,00,000$.
  - Big HNI (bNII): Minimum bid value $> ₹10,00,000$.

## 3. Timeline Chronological Order

- [ ] **Date Sequencing**: $\text{Open Date} < \text{Close Date} \le \text{Basis of Allotment} \le \text{Credit/Refund} \le \text{Listing Date}$.
- [ ] **Holiday Checks**: Verify that close dates and listing dates do not fall on exchange trading holidays.
- [ ] **Active Status Alignment**:
  - If current time is between Open and Close $\rightarrow$ Marked `active` / `open`.
  - If Close date passed $\rightarrow$ Marked `closed`.
  - If Listing date passed $\rightarrow$ Marked `listed`.

## 4. Entity & URL Hygiene

- [ ] **Exchange Symbol**: Official NSE/BSE trading ticker populated (e.g. `ACMETOOLS`).
- [ ] **Hub Link Verified**: Post or table record links directly to the corresponding `/ipo/<slug>/` or `/stock/<symbol>/` hub.
- [ ] **Zero Placeholder Cells**: No "N/A", "TBA", or arbitrary blank strings in published summary rows.
