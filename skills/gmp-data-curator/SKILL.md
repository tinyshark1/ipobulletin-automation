---
name: gmp-data-curator
description: Curates, validates, and standardizes Grey Market Premium (GMP) data across multiple independent trackers, enforcing dual-sourcing, timestamping, and statutory risk warnings.
---

# GMP Data Curator (`gmp-data-curator`)

Use this skill whenever sourcing, validating, reporting, or updating **Grey Market Premium (GMP)** data across **IPO Bulletin (`ipobulletin.com`)**, the live `/gmp-updates/` hub, automated post tables, and subscriber alerts.

## Companion Files
- [`gmp_curation_guide.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/gmp-data-curator/gmp_curation_guide.md) — Operational reference for GMP calculation formulas, Kostak rates, Subject to Sauda, and tracker reconciliation.

---

## 1. Five Core Curation Protocols

### Protocol 1: Dual-Sourcing & Cross-Verification
1. **At Least 2 Independent Trackers**: GMP data must never rely on a single unofficial portal. Every published GMP figure must be verified against at least two established trackers:
   - Primary: IPO Guru API (`https://www.ipoguru.in/api/v2`) & Chittorgarh.
   - Secondary: IPOWatch.
2. **Outlier Detection Rule**:
   - Calculate percentage divergence:
     $$\text{Divergence} = \frac{|\text{GMP}_1 - \text{GMP}_2|}{\max(\text{GMP}_1, \text{GMP}_2)}$$
   - If divergence exceeds **20%**, do not pick the higher figure. Report either the conservative lower bound or an explicit range (e.g. `₹45–₹52 per share`).

### Protocol 2: Strict Timestamping & Staleness Controls
1. **Mandatory Timestamp**: Every table, widget, and article referencing GMP must explicitly print the observation timestamp:
   `Last updated: <DD Month YYYY, HH:MM IST>`
2. **Staleness Guard (> 24 Hours)**:
   - If market quotes have not changed for $> 24$ hours, add a staleness note: `Quotes unchanged from previous session`.
   - If no verified trades are reported in the market, explicitly state `"No active trades reported"` or `"Subject to Sauda only"`. **Never invent or extrapolate numbers.**

### Protocol 3: Plain-English Investor Jargon Rules
Explain technical grey market terms once in clear investor English:
- **Grey Market Premium (GMP)**: An unofficial cash premium traded over-the-counter between retail participants before official exchange listing.
- **Estimated Listing Price**: $\text{Cap Price} + \text{GMP}$ (always label as *expected/indicative based on grey market activity*, never as guaranteed).
- **Kostak Rate**: The fixed sum paid by a buyer to purchase an investor's entire IPO application before allotment, irrespective of whether shares are allotted.
- **Subject to Sauda**: An agreement where profit is paid to the seller only if the IPO application successfully receives share allotment.

### Protocol 4: Mandatory Statutory Grey Market Warning
Every article or page presenting GMP figures must carry the following statutory warning block:
```html
<div class="ipo-gmp-warning">
  <p><strong>Important Note on Grey Market Data:</strong> Grey market transactions are unofficial, unregulated over-the-counter trades conducted outside the purview of the Securities and Exchange Board of India (SEBI), NSE, and BSE. Grey market premiums (GMP) are purely speculative indicators driven by demand-supply dynamics among market operators, can change rapidly, and do not constitute any assurance or guarantee of actual listing day gains or stock performance. Investors must base bidding decisions strictly on fundamental valuation and company financials disclosed in the Red Herring Prospectus (RHP).</p>
</div>
```

### Protocol 5: Empty-State & Negative GMP Handling
1. **Discount to Price Band**: If the grey market trades at a discount to the issue price (negative GMP), report it accurately as a discount (e.g. `-₹10 (-5.2%)`). Never hide discounts.
2. **Empty Tabs Guard**: The `/gmp-updates/` page and homepage GMP tab must never render blank tables or `"No data"` voids. When active IPOs are between bidding and listing, display current grey market activity with confirmed price bands and dates.

---

## 2. Quality Checklist

| Parameter | Validation Rule |
|---|---|
| **Dual Source** | Cross-verified against at least 2 independent trackers |
| **Outliers** | Divergences $>20\%$ expressed as range or conservative lower bound |
| **Timestamp** | IST timestamp (`DD Month YYYY, HH:MM IST`) prominently displayed |
| **Non-Guaranteed** | No wording implies assured listing gains or definitive price targets |
| **Risk Warning** | Unregulated grey market disclaimer present |
| **Plain English** | GMP, Kostak, and Sauda explained without corporate jargon |

---

## 3. Examples

### Bad Example (Violation):
> **Headline**: *Waaree Energies GMP Rockets to ₹1,500! Massive 100% Listing Gains Guaranteed!*
> **Text**: *The stock will definitely list at ₹3,000 on NSE. Apply maximum retail lots.*
> **Why it fails**: Violates dual-sourcing, makes illegal performance guarantee, omits timestamp, omits risk disclaimer.

### Good Example (Compliant):
> **Headline**: *Waaree Energies IPO: GMP At ₹1,450–₹1,500, Price Band ₹1,427–₹1,503 & Timeline*
> **Text**: *As of October 16, 2026 (11:30 AM IST), unofficial grey market quotes range between ₹1,450 and ₹1,500 across market trackers, indicating strong retail interest ahead of bidding. Note that grey market premiums are unregulated and subject to market volatility.*
