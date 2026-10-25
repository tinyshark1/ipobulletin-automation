# IPO Bulletin — Company Profile Document Fetch Requirements (N27 §4)

## Overview & Governance Rules
Per N27 specifications:
- **Zero Invention**: Fields without verified regulatory backing must never be guessed or populated with placeholder values.
- **Strictly Licensed / Regulatory Sources**: Information must originate exclusively from the company's official regulatory filings:
  - Red Herring Prospectus (RHP) / Draft Red Herring Prospectus (DRHP) filed with SEBI.
  - Final Prospectus registered with RoC and filed with exchanges (BSE / NSE).
  - Exchange notices, circulars, and anchor allotment filings.
  - Wikidata (CC0) for founding year, headquarters city, official domain.
- **Competitor Ban**: No scraping from third-party aggregators (Chittorgarh, Moneycontrol, IPOWatch, etc.) or Wikipedia prose.

---

## Active & Upcoming Hubs Requiring Regulatory Filing Documents

The following active and upcoming IPO hubs currently lack offline DRHP/RHP PDF filings in `n15/pdf/` or regulatory text for automated extraction and number verification. Approving the regulatory document download will allow `tools/hub_fill.py` to extract and verify the `company_profile` JSON.

| Company / Hub Name | Board | Filing Needed | Primary Official Source | Target Status |
| :--- | :--- | :--- | :--- | :--- |
| **A-One Steels India Limited** (`a-one-steels-india-ipo`) | SME | RHP / Prospectus | BSE SME / RoC | Pipeline |
| **Abakkus Asset Manager Limited** (`abakkus-asset-manager-ipo`) | Mainboard | DRHP | SEBI / NSE | Upcoming |
| **ABH Healthcare Limited** (`abh-healthcare-ipo`) | SME | DRHP / RHP | NSE Emerge | Upcoming |
| **Accelevation Limited** (`accelevation-ipo`) | SME | DRHP / RHP | BSE SME | Pipeline |
| **Acrobatic Infrastructure Limited** (`acrobatic-infrastructure-ipo`) | SME | Prospectus | BSE SME | Pipeline |
| **Action Construction Equipment Limited** (`action-construction-equipment-ipo`) | Mainboard | Offer Circular | NSE / BSE | Active |
| **Advance Agrolife Limited** (`advance-agrolife-ipo`) | SME | DRHP / RHP | NSE Emerge | Upcoming |
| **Afcons Infrastructure Limited** (`afcons-infrastructure-ipo`) | Mainboard | RHP | SEBI / NSE / BSE | Upcoming |
| **Airox Technologies Limited** (`airox-technologies-ipo`) | Mainboard | DRHP | SEBI | Pipeline |
| **Akums Drugs and Pharmaceuticals Limited** (`akums-drugs-and-pharmaceuticals-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Allied Blenders and Distillers Limited** (`allied-blenders-and-distillers-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Amkay Products Limited** (`amkay-products-ipo`) | SME | Prospectus | BSE SME | Listed |
| **Ather Energy Limited** (`ather-energy-ipo`) | Mainboard | DRHP | SEBI | Upcoming |
| **Bajaj Housing Finance Limited** (`bajaj-housing-finance-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Brainbees Solutions (FirstCry) Limited** (`firstcry-brainbees-solutions-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Hyundai Motor India Limited** (`hyundai-motor-india-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **NTPC Green Energy Limited** (`ntpc-green-energy-ipo`) | Mainboard | DRHP / RHP | SEBI / NSE | Upcoming |
| **Ola Electric Mobility Limited** (`ola-electric-mobility-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Premier Energies Limited** (`premier-energies-ipo`) | Mainboard | RHP / Prospectus | NSE / BSE | Listed |
| **Swiggy Limited** (`swiggy-ipo`) | Mainboard | DRHP / RHP | SEBI / NSE | Upcoming |
| **Waaree Energies Limited** (`waaree-energies-ipo`) | Mainboard | RHP | NSE / BSE | Upcoming |
| **Zetwerk Manufacturing Businesses Limited** (`zetwerk-ipo`) | Mainboard | DRHP | SEBI | Upcoming |

---

## Approved Fetch Procedure

When Raj approves the document fetch:
1. PDFs should be placed into `n15/pdf/{hub-slug}.pdf`.
2. Run `python tools/hub_fill.py --pdf-dir n15/pdf` to run offline extraction with `gemini-3.8-flash` and automated numerical source verification.
3. Every figure (revenue, PAT, borrowings, market cap, employee count) will be verified against the source text before writing to the database. Fields failing number verification are omitted.
