---
name: evergreen-guide-writer
description: Authors and maintains the core educational IPO guide library (UPI application, GMP mechanics, anchor lock-in, lot size math, allotment odds, taxation).
---

# Evergreen Guide Writer (`evergreen-guide-writer`)

Use this skill to research, structure, author, and maintain the cornerstone educational IPO library on **IPO Bulletin (`ipobulletin.com`)** (under the `/ipo-guides/` directory). These deep, authoritative guides serve as permanent search magnets, establishing topical authority, organic backlink gravity, and investor trust.

## Companion Files
- [guide_structure_template.md](guide_structure_template.md) — Standardized editorial architecture, structural components, FAQ schema template, and annual maintenance checklist for educational guides.

---

## 1. The Seven Pillar Educational Guides

Every guide in the foundational curriculum covers an essential retail investor knowledge domain:

### 1. How to Apply for an IPO via UPI (Unified Payments Interface)
- Step-by-step ASBA process through broker portals (Groww, Zerodha, Upstox, Angel One).
- UPI Mandate generation, authorization window, and bank approval process.
- Fund blocking vs deduction mechanics; handling failed mandates, timeouts, and revocation.

### 2. Understanding Grey Market Premium (GMP) & OTC Sentiment
- What the grey market is: unofficial over-the-counter transactions prior to exchange listing.
- Core concepts: Cap Price + GMP = Indicative listing price; Kostak rates vs Subject to Sauda.
- Clear risks: Unregulated status, operator volatility, and why bidding decisions must rely on fundamental RHP analysis.

### 3. Anchor Investors & Institutional Allotment
- Role of institutional anchors in building early price confidence.
- SEBI regulatory lock-in timelines: 50% shares locked for 30 days, remaining 50% locked for 90 days.
- Historical volatility patterns when anchor lock-in expires.

### 4. IPO Lot Size, Price Band & Cut-off Price
- Price band dynamics: Floor price vs Cap price (maximum 20% spread under SEBI ICDR regulations).
- Lot size formula: Balancing share count to fit within the retail limit ($\le ₹2,00,000$).
- Why retail applicants should always tick the "Cut-off Price" checkbox during book-building.

### 5. Mainboard vs SME IPOs: Structure, Rules & Risk
- Mainboard (NSE/BSE) vs SME Platforms (NSE Emerge / BSE SME).
- Eligibility thresholds, track record requirements, and issue size minimums.
- Post-listing liquidity differences, semi-annual reporting vs quarterly reporting, and higher minimum trading lot values ($\ge ₹1,00,000$).

### 6. Retail Allotment Process & Odds Calculation
- The SEBI computerized lottery mechanism for oversubscribed retail books.
- The "Minimum-Lot Allotment Rule": Why bidding for 10 lots gives the exact same allotment probability as 1 lot when an issue is oversubscribed.
- High Net-Worth Individual (sNII and bNII) proportionate allotment rules.

### 7. Taxation of IPO Listing Gains & Capital Gains
- Short-Term Capital Gains (STCG) on shares sold on listing day (Section 111A).
- Long-Term Capital Gains (LTCG) on shares held past 12 months (Section 112A threshold and tax rate).
- Securities Transaction Tax (STT) impact and tax filing disclosure best practices.

---

## 2. Structural & Quality Standards

1. **Word Count & Depth**: 1,200 to 1,800 words of comprehensive, plain-English investor education.
2. **Step-by-Step Clarity**: Use numbered procedural walkthroughs, concrete calculation formulas, and clear comparison tables.
3. **No Advice or Speculation**: Guides explain *mechanisms*, *rules*, and *regulations*; they never tell readers which stocks to buy or avoid.
4. **Fictional Scenario Modeling**: Use fictional entities ("Acme Tools Ltd", price band ₹371–₹390, lot size 38 shares) for all calculation examples.
5. **Annual Review Protocol**: Each guide must display an annual review badge: `Reviewed & updated for Indian market regulations: <Month Year>`.
6. **Structured Schema**: Every guide must include valid JSON-LD `HowTo` or `FAQPage` schema.
