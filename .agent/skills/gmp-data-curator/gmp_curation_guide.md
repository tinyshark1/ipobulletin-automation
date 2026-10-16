# Grey Market Premium (GMP) Curation & Verification Guide

Comprehensive guide for curating and publishing Grey Market data on **IPO Bulletin (`ipobulletin.com`)**.

## 1. Key Metrics & Calculation Formulas

| Metric | Definition | Formula | Example |
|---|---|---|---|
| **Cap Price** | Upper limit of the confirmed SEBI price band | From RHP | ₹500 |
| **GMP** | Unofficial per-share premium in over-the-counter trades | Market average | ₹125 |
| **Estimated Listing Price** | Indicative debut price based on grey market sentiment | $\text{Cap Price} + \text{GMP}$ | ₹625 |
| **Estimated Gain (%)** | Percentage upside indicated by grey market quote | $(\text{GMP} / \text{Cap Price}) \times 100$ | $+25.0\%$ |
| **Kostak Rate** | Fixed profit per entire application (irrespective of allotment) | OTC rate per application | ₹500 |
| **Subject to Sauda** | Profit payable only upon confirmed retail allotment | OTC contract rate | ₹3,500 |

## 2. Divergence & Outlier Reconciliation

When trackers report diverging quotes:

1. **Tracker A**: ₹80 | **Tracker B**: ₹82
   - Divergence: $|80 - 82| / 82 = 2.4\% \le 20\%$
   - Action: Safe to publish either average or range `₹80–₹82`.
2. **Tracker A**: ₹60 | **Tracker B**: ₹95
   - Divergence: $|60 - 95| / 95 = 36.8\% > 20\%$
   - Action: Flag outlier. Inspect trade volumes. Publish conservative lower bound ₹60 or range: `₹60–₹95 (sources differ across market centers)`. Never invent an arbitrary intermediate figure.

## 3. Negative Premium (Discount) Reporting

When an IPO trades below its cap price:
- Cap Price: ₹200
- Grey Market Quote: ₹185
- GMP: `-₹15`
- Estimated Listing Price: `₹185 (-7.5% discount)`
- Never hide discount quotes. Transparent reporting of negative premiums protects retail investors from bidding into overvalued issues.
