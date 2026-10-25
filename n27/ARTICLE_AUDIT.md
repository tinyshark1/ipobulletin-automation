# Article Quality Audit — Tables with Stale Dates & Non-IPO Entities (N27 §7)

**Audit Timestamp**: 2026-10-26 01:19:08 IST
**Scope**: 30 newest published articles scanned from WordPress REST API.
**Rule**: Scan for milestone/data tables containing dates older than 12 months (>12 months from Oct 2026, i.e. 2025 or earlier) or entities not present in official IPO database.
**Action Policy**: Report-only. Posts are NOT modified in this run. Reported for Raj and Claude review.

---

## Summary of Findings

- **Total posts scanned**: 30
- **Posts containing tables**: 30
- **Posts flagged with anomalies**: 30

---

## Flagged Articles

### Post #6679: [Sensex Plunges 1,605 Points: Top 10 Stocks Shed ₹1.55 Lakh Cr Market Cap](https://ipobulletin.com/2026/10/sensex-plunges-points-top-stocks.html)
- **Published Date**: 2026-10-25T19:29:34
- **URL**: `https://ipobulletin.com/2026/10/sensex-plunges-points-top-stocks.html`
- **Table 1** (5 rows):
  - **Header**: `Event / Market Milestone | Calendar Date / Measure`
  - **Unmatched Entities / Companies**: `Market Milestone, Calendar Date, Measure, Market Capitalization Assessment Date, October, BSE Sensex Net Weekly Point Decline, Total Top, Valuation Depletion`
- **Table 2** (6 rows):
  - **Header**: `Market Segment / Firm Metric | Impact Observation`
  - **Unmatched Entities / Companies**: `Market Segment, Firm Metric, Impact Observation, Leading Valuation Laggard, HDFC Bank, Bajaj Finance, Top Resilient Counter, Tata Consultancy Services`

### Post #6671: [Indian IPO Pipeline in Focus: Valuation Scrutiny Rises Across New Issues](https://ipobulletin.com/2026/10/indian-ipo-pipeline-focus-valuation.html)
- **Published Date**: 2026-10-25T18:16:04
- **URL**: `https://ipobulletin.com/2026/10/indian-ipo-pipeline-focus-valuation.html`
- **Table 1** (6 rows):
  - **Header**: `Event / Milestone | Exact Calendar Date / Status`
  - **Dates >12 Months Old**: `2025, August 26, 2025, November 11, 2025`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, NSE Global Top, Exchange Ranking Confirmed, August, Tenneco India Market Review, Analysis, November, Zepto Appetite Testing`

### Post #6665: [Peter Lynch Stock Strategy: Core Rules for Evaluating Business Fundamentals](https://ipobulletin.com/2026/10/peter-lynch-stock-strategy-core.html)
- **Published Date**: 2026-10-25T17:29:23
- **URL**: `https://ipobulletin.com/2026/10/peter-lynch-stock-strategy-core.html`
- **Table 1** (6 rows):
  - **Header**: `Analytical Dimension | Core Investor Evaluation Criteria`
  - **Unmatched Entities / Companies**: `Analytical Dimension, Core Investor Evaluation Criteria, Business Model Clarity, Ability, Balance Sheet Solvency, Examination, Earnings Consistency, Valuation Alignment`

### Post #6572: [FPIs Offload ₹48,056 Cr in Equities: Crude Surge Past $100 Hits Market Liquidity](https://ipobulletin.com/2026/10/fpis-offload-equities-crude-surge.html)
- **Published Date**: 2026-10-25T13:28:50
- **URL**: `https://ipobulletin.com/2026/10/fpis-offload-equities-crude-surge.html`
- **Table 1** (5 rows):
  - **Header**: `triggers Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, Brent, Saudi Arabia, October, Sensex, Nifty, BPCL, HPCL`
- **Table 2** (6 rows):
  - **Header**: `Market Indicator / Data Point | Recorded Metric`
  - **Unmatched Entities / Companies**: `Market Indicator, Data Point, Recorded Metric, FPI Equity Net Outflow, October MTD, Crore, Brent Crude Peak Price, Interday`

### Post #6567: [Primary Market Liquidity: 5 Offerings Seek ₹2,581 Cr as Mega Debut Looms](https://ipobulletin.com/2026/10/primary-market-liquidity-offerings-seek.html)
- **Published Date**: 2026-10-25T12:31:13
- **URL**: `https://ipobulletin.com/2026/10/primary-market-liquidity-offerings-seek.html`
- **Table 1** (6 rows):
  - **Header**: `Milestone / Company triggers | Confirmed Calendar Date`
  - **Unmatched Entities / Companies**: `Confirmed Calendar Date, October, MK Sons Fine Jewels, Bombay Coated Issues Window`
- **Table 2** (6 rows):
  - **Header**: `Metric / Operational Parameter | Corroborated Details`
  - **Unmatched Entities / Companies**: `Metric, Operational Parameter, Corroborated Details, Total Planned Capital Mobilization, Crore, Number, Active Mainboard Offerings, Issues`

### Post #6548: [MK Sons Fine Jewels IPO: Price Band ₹153–₹162, ₹275 Cr Size &#038; Dates](https://ipobulletin.com/2026/10/mk-sons-fine-jewels-ipo.html)
- **Published Date**: 2026-10-25T09:30:06
- **URL**: `https://ipobulletin.com/2026/10/mk-sons-fine-jewels-ipo.html`
- **Table 1** (6 rows):
  - **Header**: `Event / Milestone | Confirmed Calendar Date`
  - **Unmatched Entities / Companies**: `Confirmed Calendar Date, SEBI Draft Red Herring Prospectus, DRHP, Filing, Price Band Formal Announcement, October, Issue Opening Date, Basis`
- **Table 2** (6 rows):
  - **Header**: `Issue Parameter | Offer Detail`
  - **Unmatched Entities / Companies**: `Issue Parameter, Offer Detail, Total Issue Size, Crore, Price Band, Lower, Upper Cap, Market Lot Size`

### Post #6542: [IPO Valuation Guide: How to Benchmark P/E Multiples Against Listed Peers](https://ipobulletin.com/2026/10/ipo-valuation-guide-benchmark-p.html)
- **Published Date**: 2026-10-25T08:33:48
- **URL**: `https://ipobulletin.com/2026/10/ipo-valuation-guide-benchmark-p.html`
- **Table 1** (8 rows):
  - **Header**: `Lifecycle Milestone | Regulatory Standard Timeline`
  - **Unmatched Entities / Companies**: `Lifecycle Milestone, Regulatory Standard Timeline, RHP Registration, Registrar, Companies, Anchor Investor Bidding Window, Public Bidding Window Opens, Institutional`
- **Table 2** (5 rows):
  - **Header**: `Valuation Parameter | Calculation & Value`
  - **Unmatched Entities / Companies**: `Valuation Parameter, Calculation, Value, Issue EPS, Lakh, Issue, Upper Band, Post`
- **Table 3** (4 rows):
  - **Header**: `Company / Entity (Illustrative) | P/E Multiple | RoNW (%) | Operational Focus`
  - **Unmatched Entities / Companies**: `Illustrative, Multiple, RoNW, Operational Focus, Example Manufacturing, IPO Post, Issue, Peer Alpha Limited`

### Post #6536: [BLS Polymers IPO: ₹255 Cr Issue, Issue Size, Dates &#038; DRHP Details](https://ipobulletin.com/2026/10/bls-polymers-ipo-issue-issue.html)
- **Published Date**: 2026-10-25T07:29:59
- **URL**: `https://ipobulletin.com/2026/10/bls-polymers-ipo-issue-issue.html`
- **Table 1** (7 rows):
  - **Header**: `Event / triggers Milestone | Exact Calendar Date`
  - **Dates >12 Months Old**: `2025, December 23, 2025`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, SEBI Clearance Received, December, Price Band, Issue Size Announcement, October, Public Offer Opening Date, Offer Closing Date`
- **Table 2** (6 rows):
  - **Header**: `Parameter | Verified Detail`
  - **Unmatched Entities / Companies**: `Parameter, Verified Detail, Total Gross Issue Size, Crore, Price Band, Per Equity Share, Lot Size, Number`

### Post #6415: [IPO Allotment Math: How Heavy Oversubscription Impacts Retail Probability](https://ipobulletin.com/2026/10/ipo-allotment-math-heavy-oversubscription.html)
- **Published Date**: 2026-10-24T19:36:46
- **URL**: `https://ipobulletin.com/2026/10/ipo-allotment-math-heavy-oversubscription.html`
- **Table 1** (7 rows):
  - **Header**: `Primary Market Milestone | Statutory Settlement Timeline`
  - **Unmatched Entities / Companies**: `Primary Market Milestone, Statutory Settlement Timeline, Issue Closing, Bidding Window Shutdown, UPI Mandate Confirmation Cut, Finalization, Basis, Allotment`
- **Table 2** (7 rows):
  - **Header**: `Illustrative Parameter | Hypothetical Value`
  - **Unmatched Entities / Companies**: `Illustrative Parameter, Hypothetical Value, Hypothetical Total Retail Quota, Issue, Crore, Minimum Bid Lot Value, Total Minimum Lots Available, Allotment`

### Post #6408: [Antala Industries IPO: ₹23.33 Cr Issue Size, Price Band ₹63–₹67 &#038; Lot Details](https://ipobulletin.com/2026/10/antala-industries-ipo-issue-size.html)
- **Published Date**: 2026-10-24T18:29:48
- **URL**: `https://ipobulletin.com/2026/10/antala-industries-ipo-issue-size.html`
- **Table 1** (7 rows):
  - **Header**: `Event / triggers Milestone | Confirmed Calendar Date`
  - **Unmatched Entities / Companies**: `Confirmed Calendar Date, IPO Opening Date, October, Price Band Declaration, Basis, Allotment Finalisation, Pending, Initiation`
- **Table 2** (7 rows):
  - **Header**: `Issue Parameter | Verified Parameter Details`
  - **Unmatched Entities / Companies**: `Issue Parameter, Verified Parameter Details, Price Band, Fresh Issue Shares, Total Issue Size, Upper Band, Crore, Standard Bid Lot Size`

### Post #6402: [IPO Subscription Reading: How QIB, NII &#038; Retail Demand Works](https://ipobulletin.com/2026/10/ipo-subscription-reading-qib-nii.html)
- **Published Date**: 2026-10-24T17:32:46
- **URL**: `https://ipobulletin.com/2026/10/ipo-subscription-reading-qib-nii.html`
- **Table 1** (5 rows):
  - **Header**: `Investor Category | Standard Mainboard Quota | Application Limit (₹)`
  - **Unmatched Entities / Companies**: `Investor Category, Standard Mainboard Quota, Application Limit, Qualified Institutional Buyers, Small Non, Institutional Investors, Above, Lakh`
- **Table 2** (7 rows):
  - **Header**: `Issue Phase Milestone | Regulatory Operational Timeline`
  - **Unmatched Entities / Companies**: `Issue Phase Milestone, Regulatory Operational Timeline, Anchor Investor Bidding, Allocation, Working Day, Public Bidding Window Opens, Bidding Review Window, Final Bidding Window Closes`
- **Table 3** (5 rows):
  - **Header**: `Category | Shares Offered | Illustrative Bids Received | Subscription Multiple`
  - **Unmatched Entities / Companies**: `Category, Shares Offered, Illustrative Bids Received, Subscription Multiple, Qualified Institutional Buyers, Institutional Investors, Retail Individual Investors, Total Public Offering`

### Post #6376: [NSE Network Security Review: Brokers Urged to Form AI Threat Task Force](https://ipobulletin.com/2026/10/nse-network-security-review-brokers.html)
- **Published Date**: 2026-10-24T13:28:44
- **URL**: `https://ipobulletin.com/2026/10/nse-network-security-review-brokers.html`
- **Table 1** (5 rows):
  - **Header**: `Milestone / Institutional Event | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Institutional Event, Exact Calendar Date, SK Hynix Global Semiconductor Sell, Escalates, October, Global Tech Credit Spreads Widen, Month Peak, Domestic Hardware`
- **Table 2** (6 rows):
  - **Header**: `Security Parameter / Operational Focus | Operational Requirement / Metric`
  - **Unmatched Entities / Companies**: `Security Parameter, Operational Focus, Operational Requirement, Metric, Primary Regulatory Authority, Exchange Board, Exchange Operational Lead, Key Target Vulnerability`

### Post #6363: [BSE 500 Market Sell-Off: 13 Equities Slump 15% to 25% Over 5 Sessions](https://ipobulletin.com/2026/10/bse-market-sell-off-equities-slump.html)
- **Published Date**: 2026-10-24T12:28:40
- **URL**: `https://ipobulletin.com/2026/10/bse-market-sell-off-equities-slump.html`
- **Table 1** (4 rows):
  - **Header**: `Milestone / triggers Event | Confirmed Calendar Date`
  - **Unmatched Entities / Companies**: `Confirmed Calendar Date, Historical, Session Small, Cap Drawdown Screening, March, Secondary Market Extended Selling Window Tracked, ACE Equity BSE, Consecutive Losers Report Print`
- **Table 2** (5 rows):
  - **Header**: `Market Screener Metric | Screening Output`
  - **Unmatched Entities / Companies**: `Market Screener Metric, Screening Output, Benchmark Universe Evaluated, Number, Stocks Declining, Straight Sessions, Subset, Severe Consecutive Losers`

### Post #6333: [Global Tech Stocks in Focus: Fed Rate Path, Megacap Earnings &#038; AI Valuations](https://ipobulletin.com/2026/10/global-tech-stocks-focus-fed.html)
- **Published Date**: 2026-10-24T09:28:53
- **URL**: `https://ipobulletin.com/2026/10/global-tech-stocks-focus-fed.html`
- **Table 1** (6 rows):
  - **Header**: `Event / triggers Milestone | Market Focus Area`
  - **Unmatched Entities / Companies**: `Market Focus Area, Alphabet Q3 Earnings Print, Cloud Margins, Ad Revenue, Microsoft Q1 FY27 Disclosures, Azure Growth, AI Capex, Amazon Financial Results`

### Post #6326: [Dow Sinks 600 Points: Tech Valuations &#038; Fed Policy Fears Weigh on Equities](https://ipobulletin.com/2026/10/dow-sinks-points-tech-valuations.html)
- **Published Date**: 2026-10-24T08:30:08
- **URL**: `https://ipobulletin.com/2026/10/dow-sinks-points-tech-valuations.html`
- **Table 1** (5 rows):
  - **Header**: `Event / triggers Milestone | Calendar Date`
  - **Unmatched Entities / Companies**: `Calendar Date, Wall Street, Point Drop Close, Friday, October, Dalal Street Trading Opens Post, Selloff, Monday`
- **Table 2** (5 rows):
  - **Header**: `Index / Indicator | Daily Movement | Key Sector Driver`
  - **Unmatched Entities / Companies**: `Index, Indicator, Daily Movement, Key Sector Driver, Dow Jones Industrial Average, Heavy Industrials, Legacy Tech, Negative`

### Post #6321: [Apple iPhone Duo Display Cracks: Hardware Risks &#038; Supply Chain Scrutiny](https://ipobulletin.com/2026/10/apple-iphone-duo-display-cracks.html)
- **Published Date**: 2026-10-24T07:28:31
- **URL**: `https://ipobulletin.com/2026/10/apple-iphone-duo-display-cracks.html`
- **Table 1** (5 rows):
  - **Header**: `Event / Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, Commercial Retail Deliveries Commence, October, First User Display Rupture Reported, Hour Failure Window, Apple Initiates Internal Diagnostics, Unit Retrieval Process, Formal Engineering Diagnostic Report`

### Post #6295: [Carver Roboweld IPO: Key Offer Details, Issue Size, Dates &#038; DRHP Details](https://ipobulletin.com/2026/10/carver-roboweld-ipo-key-offer.html)
- **Published Date**: 2026-10-23T19:28:52
- **URL**: `https://ipobulletin.com/2026/10/carver-roboweld-ipo-key-offer.html`
- **Table 1** (7 rows):
  - **Header**: `Event / triggers Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, Initial Primary Market Documentation, Tracking, October, Anchor Investor Bidding Date, Pending, IPO Opening Date, Public Subscription`
- **Table 2** (5 rows):
  - **Header**: `Parameter | Verified Detail`
  - **Unmatched Entities / Companies**: `Parameter, Verified Detail, Issuer Name, Industry Classification, Industrial Automation, Robotic Welding Equipment, Issue Status, Issue Filing`

### Post #6288: [Nifty Drops to 22,600: Breakdown of Sensex 4-Day Fall &#038; Market Levels](https://ipobulletin.com/2026/10/nifty-drops-breakdown-sensex-4-day.html)
- **Published Date**: 2026-10-23T18:28:38
- **URL**: `https://ipobulletin.com/2026/10/nifty-drops-breakdown-sensex-4-day.html`
- **Table 1** (5 rows):
  - **Header**: `Event / Market Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Market Milestone, Exact Calendar Date, Sensex Rises, Points, Morning Trade Before Reversal, Wednesday, October, Benchmark Indices Extend Decline`
- **Table 2** (6 rows):
  - **Header**: `Market Parameter | Value / Level`
  - **Unmatched Entities / Companies**: `Market Parameter, Value, Level, Nifty, Closing Level, BSE Sensex Closing Level, Losing Streak Count, Sessions`

### Post #6281: [Infosys Declares ₹26 Dividend: Record Date, Payout &#038; Shareholder Yield](https://ipobulletin.com/2026/10/infosys-declares-dividend-record-date.html)
- **Published Date**: 2026-10-23T17:30:41
- **URL**: `https://ipobulletin.com/2026/10/infosys-declares-dividend-record-date.html`
- **Table 1** (5 rows):
  - **Header**: `Dividend Event / Milestone | Calendar Date`
  - **Unmatched Entities / Companies**: `Dividend Event, Calendar Date, Board Meeting, Declaration, October, Record Date, Shareholder Eligibility, November`
- **Table 2** (6 rows):
  - **Header**: `Distribution Metric | Financial Figure`
  - **Unmatched Entities / Companies**: `Distribution Metric, Financial Figure, Declared Dividend Type, Interim Dividend, Interim Dividend Amount Per Share, Prior Final Dividend Amount, June, Cumulative Two`

### Post #6261: [Smallcap &#038; Midcap Indices Slump 4%: Valuation Red Flags Behind the Selloff](https://ipobulletin.com/2026/10/smallcap-midcap-indices-slump-valuation.html)
- **Published Date**: 2026-10-23T13:29:16
- **URL**: `https://ipobulletin.com/2026/10/smallcap-midcap-indices-slump-valuation.html`
- **Table 1** (4 rows):
  - **Header**: `Event / Milestone | Date / Period`
  - **Unmatched Entities / Companies**: `Period, Nifty Smallcap, Week High Record, Prior Peak Cycle, Weekly De, Momentum Accelerates, October, Broader Market Capitulation Day Low`
- **Table 2** (3 rows):
  - **Header**: `Market Benchmark | Intraday Move (%) | 4-Session Weekly Change (%) | Drawdown from 52-Wk High (%)`
  - **Unmatched Entities / Companies**: `Market Benchmark, Intraday Move, Session Weekly Change, Drawdown, Wk High, Nifty Smallcap, Nifty Midcap`

### Post #6232: [IPO Refund Process: UPI Mandate Unblock &#038; T+3 Timeline Explained](https://ipobulletin.com/2026/10/ipo-refund-process-upi-mandate.html)
- **Published Date**: 2026-10-23T11:54:53
- **URL**: `https://ipobulletin.com/2026/10/ipo-refund-process-upi-mandate.html`
- **Table 1** (6 rows):
  - **Header**: `Event / triggers Milestone | Timeline (Relative to Issue Closure)`
  - **Unmatched Entities / Companies**: `Timeline, Relative, Issue Closure, Issue Closing Date, Basis, Allotment Finalized, Refunds Initiated, UPI Mandate Revoked`
- **Table 2** (5 rows):
  - **Header**: `Parameter | Illustrative Detail`
  - **Unmatched Entities / Companies**: `Parameter, Illustrative Detail, Application Method, Fund Status During Application, Blocked, Mandate Expiry, Regulatory Oversight`

### Post #6241: [Listing-Day Price Bands and Circuit Limits for New Shares](https://ipobulletin.com/2026/10/listing-day-price-bands-and-circuit-limits-for-new-shares.html)
- **Published Date**: 2026-10-23T11:42:04
- **URL**: `https://ipobulletin.com/2026/10/listing-day-price-bands-and-circuit-limits-for-new-shares.html`
- **Table 1** (7 rows):
  - **Header**: `Milestone / Parameter | Illustrative Value | Calculation Basis`
  - **Unmatched Entities / Companies**: `Parameter, Illustrative Value, Calculation Basis, Allotment, Issue Price, Open Price Range, Applicable, Discovered Equilibrium Price`

### Post #6240: [IPO Refunds and UPI Unblocking: When Your Money Comes Back](https://ipobulletin.com/2026/10/ipo-refunds-and-upi-unblocking-when-your-money-comes-back.html)
- **Published Date**: 2026-10-23T10:42:11
- **URL**: `https://ipobulletin.com/2026/10/ipo-refunds-and-upi-unblocking-when-your-money-comes-back.html`
- **Table 1** (5 rows):
  - **Header**: `Timeline Stage | Regulatory Milestone | Banking & Mandate Action`
  - **Unmatched Entities / Companies**: `Timeline Stage, Regulatory Milestone, Banking, Mandate Action, Issue, Bidding, Basis, Registrar`

### Post #6237: [The T+3 IPO Timeline Day by Day: Close, Allotment, Refund, Listing](https://ipobulletin.com/2026/10/the-t3-ipo-timeline-day-by-day-close-allotment-refund-listing.html)
- **Published Date**: 2026-10-23T09:42:01
- **URL**: `https://ipobulletin.com/2026/10/the-t3-ipo-timeline-day-by-day-close-allotment-refund-listing.html`
- **Table 1** (5 rows):
  - **Header**: `Timeline | Key Milestone | Primary Stakeholder Responsible`
  - **Unmatched Entities / Companies**: `Timeline, Key Milestone, Primary Stakeholder Responsible, Bidding, Stock Exchanges, Sponsor Banks, Finalization, Basis`

### Post #6236: [Pre-IPO Shareholder Lock-in: Why Supply Can Rise Months After Listing](https://ipobulletin.com/2026/10/pre-ipo-shareholder-lock-in-why-supply-can-rise-months-after-listing.html)
- **Published Date**: 2026-10-23T08:41:55
- **URL**: `https://ipobulletin.com/2026/10/pre-ipo-shareholder-lock-in-why-supply-can-rise-months-after-listing.html`
- **Table 1** (6 rows):
  - **Header**: `Timeline Milestone | Event / Expiry | New Shares Unlocked | Cumulative Tradable Free Float | Tradable Share %`
  - **Unmatched Entities / Companies**: `Timeline Milestone, Expiry, New Shares Unlocked, Cumulative Tradable Free Float, Tradable Share, Listing Day, Public Issue Available, Allotment`

### Post #6235: [How to Check IPO Allotment Status on Registrar, NSE and BSE Sites](https://ipobulletin.com/2026/10/how-to-check-ipo-allotment-status-on-registrar-nse-and-bse-sites.html)
- **Published Date**: 2026-10-23T07:41:56
- **URL**: `https://ipobulletin.com/2026/10/how-to-check-ipo-allotment-status-on-registrar-nse-and-bse-sites.html`
- **Table 1** (8 rows):
  - **Header**: `Metric | Illustrative Figures`
  - **Unmatched Entities / Companies**: `Metric, Illustrative Figures, Total Shares Reserved, Retail Category, Minimum Lot Size, Maximum Retail Lots Available, Total Valid Retail Applications Received, Oversubscription Multiple`

### Post #6234: [Market Mechanism: Special Pre-Open Session Explained for IPO Listing Price Discovery](https://ipobulletin.com/2026/10/market-mechanism-special-pre-open-session.html)
- **Published Date**: 2026-10-22T07:32:24
- **URL**: `https://ipobulletin.com/2026/10/market-mechanism-special-pre-open-session.html`
- **Table 1** (4 rows):
  - **Header**: `Phase | Duration | Activity`
  - **Unmatched Entities / Companies**: `Phase, Duration, Activity, Order Entry Session, Only, Order Matching, Price Discovery, Orders`
- **Table 2** (5 rows):
  - **Header**: `Price (₹) | Total Buy Orders (Shares) | Total Sell Orders (Shares) | Matched Quantity (Shares)`
  - **Unmatched Entities / Companies**: `Price, Total Buy Orders, Shares, Total Sell Orders, Matched Quantity`

### Post #6223: [IGI Q2 Results: PAT Jumps 43% to ₹185 Cr, Revenue Up 31%](https://ipobulletin.com/2026/10/igi-q2-results-pat-jumps.html)
- **Published Date**: 2026-10-21T19:28:58
- **URL**: `https://ipobulletin.com/2026/10/igi-q2-results-pat-jumps.html`
- **Table 1** (2 rows):
  - **Header**: `Event / triggers Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, Q2 FY27 Results Announcement, October`
- **Table 2** (5 rows):
  - **Header**: `Parameter | Verified Detail`
  - **Unmatched Entities / Companies**: `Parameter, Verified Detail, Consolidated PAT, Q2 FY27, Crore, PAT Growth, Operational Revenue Growth, Primary Business Segment`

### Post #6217: [Why Aye Finance Q2 Profit Soared 148%: ₹7,597 Cr AUM Growth Explained](https://ipobulletin.com/2026/10/aye-finance-q2-profit-soared.html)
- **Published Date**: 2026-10-21T18:28:32
- **URL**: `https://ipobulletin.com/2026/10/aye-finance-q2-profit-soared.html`
- **Table 1** (3 rows):
  - **Header**: `Event / triggers Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, Q2 FY27 Results Announcement, October, Q2 FY27 Reporting Period, September`
- **Table 2** (8 rows):
  - **Header**: `Financial Metric | Value (Q2 FY27) | Value (Q2 FY26)`
  - **Unmatched Entities / Companies**: `Financial Metric, Value, Q2 FY27, Q2 FY26, Net Profit, Crore, Total Income, Interest Income`

### Post #6210: [EAAA India Alternatives IPO: Price Band ₹1,585–₹1,665, Dates, GMP](https://ipobulletin.com/2026/10/eaaa-india-alternatives-ipo-price.html)
- **Published Date**: 2026-10-21T17:28:22
- **URL**: `https://ipobulletin.com/2026/10/eaaa-india-alternatives-ipo-price.html`
- **Table 1** (8 rows):
  - **Header**: `Event / triggers Milestone | Exact Calendar Date`
  - **Unmatched Entities / Companies**: `Exact Calendar Date, DRHP Filing, January, SEBI Approval, April, Price Band Announcement, October, IPO Open Date`
- **Table 2** (9 rows):
  - **Header**: `Parameter | Details`
  - **Unmatched Entities / Companies**: `Parameter, Details, Price Band, Total Issue Size, Crore, Face Value, Pending RHP, Listing Exchanges`

---
## Recommendation for Claude & Raj
1. **Timeline/Milestone Generation Guard**: The post-generation pipeline should suppress generic milestone tables unless backed by actual DRHP/SEBI filing schedule events.
2. **Historical Article Depersonalization / Cleanup**: For posts with speculative future dates or old 2024-2025 testing dates, replace with factual RHP schedules or convert into narrative analysis.
