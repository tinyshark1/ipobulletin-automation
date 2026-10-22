# Design Specification: Weekly Member IPO Brief

## 1. Executive Summary & Purpose
The **Weekly Member IPO Brief** is a Sunday evening digest for verified IPO Bulletin members. Its goal is to provide a clean, institutional-grade overview of the upcoming week's primary market activities (issues opening, closing, allotting, and listing), subscription dynamics, and educational insights.

> **CRITICAL PERKS HOLD NOTICE**: In accordance with Claude work orders, member perks remain **on hold** pending formal stakeholder approval. This design and its implementation are fully offline prototypes guarded by a feature flag defaulting to OFF (`WEEKLY_BRIEF_ENABLED=0`).

---

## 2. Dispatch Schedule & Mechanics
- **Primary Send Time**: **Sunday at 18:00 IST**
  - *Rationale*: Sunday evening gives retail and HNI investors dedicated preparation time before Monday market open (09:15 IST) without inbox clutter.
- **Secondary / Catch-up Window**: Monday at 07:00 IST (only if Sunday run was postponed or market schedule changed due to bank holidays).
- **Frequency**: Strictly once per calendar week.
- **Rate Limiting**:
  - Maximum 50 recipients per second during SMTP batching.
  - Automatic exponential backoff on SES / SendGrid soft bounces.

---

## 3. Editorial Structure & Contents
The brief is organized into 5 core modules:

1. **Executive Timetable (The Week Ahead)**:
   - Calendar table mapping Monday through Friday:
     - **Opening**: Issues opening for initial subscription.
     - **Closing**: Issues ending their bidding windows.
     - **Allotment**: Registrar basis of allotment finalization.
     - **Listing**: Debut day on NSE/BSE (under SEBI T+3 timeline).
2. **Active & Upcoming Issues Matrix**:
   - Issue Name & Segment (`Mainboard` vs `SME`).
   - Price Band & Lot Size.
   - Total Issue Size (₹ Cr).
   - Official Red Herring Prospectus (RHP) link / Exchange URL.
3. **Subscription Status & Allotment Probability**:
   - For issues currently open: QIB, NII, Retail subscription multiples.
   - **MANDATORY STATUTORY LABEL**: All allotment probability ratios must be explicitly labelled **"ESTIMATE"** (e.g., *"Estimated Retail Allotment Chance: 1 in 5 (approx 20%) — Statistical Estimate Only"*).
4. **Grey Market Context (GMP Snapshot)**:
   - Price band vs unofficial premium.
   - **MANDATORY STATUTORY LABEL**: Every GMP mention must be tagged **"UNOFFICIAL"**.
   - Prominent disclaimer: *"GMP is an unofficial, unregulated indication reported in private grey markets. Not published or endorsed by SEBI, NSE, or BSE. GMP does not guarantee or predict listing day returns."*
5. **Investor Education / Cornerstone Guide Feature**:
   - A single deep-dive pedagogical explainer (e.g., How Allotment Works, Reading a DRHP, SME vs Mainboard liquidity risks).
   - Links to official resources (SEBI SCORES, NSE Investor Protection Fund, BSE SENSEX).

---

## 4. Primary Data Sources
All factual metrics must originate from verified primary sources:
1. **SEBI (Securities and Exchange Board of India)**: Draft Red Herring Prospectus (DRHP), Red Herring Prospectus (RHP), Observation Letters.
2. **Exchanges (NSE & BSE)**: Official IPO bidding updates, cumulative demand schedule, listing notices.
3. **Designated Registrars**: Link Intime, KFintech, Bigshare Services, Skyline (for allotment status confirmation).
4. **IPO Bulletin Site-Bundle API**: `https://api.ipobulletin.com/api/v1/site-bundle` (or local offline cache `data/sample_site_bundle.json`).

---

## 5. DPDP Compliance & Privacy Architecture
Under the **Digital Personal Data Protection (DPDP) Act, 2023**:
- **Explicit Consent**:
  - Signup checkboxes for newsletter subscriptions must be **unticked by default**.
  - Consent timestamp, IP hash, and policy version recorded in `subscribers.json` / user meta.
- **1-Click Unsubscribe**:
  - Email header compliance: RFC 8058 (`List-Unsubscribe: <https://ipobulletin.com/mailer/unsub?token=...>`, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`).
  - Clear, high-contrast unsubscribe link in both HTML and Plain Text footers.
- **Data Export & Deletion Rights**:
  - Members have an immediate self-service option to download all stored preferences or delete their account permanently.
- **Grievance Officer Contact**:
  - Displayed in email footer: `grievance@ipobulletin.com`.

---

## 6. Non-Advisory Compliance Guardrails
- **No Buy/Sell Recommendations**: Strict prohibition on terms such as "Strong Buy", "Multi-bagger", "Subscribe for listing gain", or price targets.
- **Statutory Non-Advisory Notice**:
  > *"IPO Bulletin is a financial information platform. IPO Bulletin is NOT registered with SEBI as an Investment Adviser (IA) or Research Analyst (RA). Content provided in this brief is solely for educational and informational purposes and must not be construed as investment advice or financial planning. Consult an AMFI/SEBI registered professional before making investment decisions."*

---

## 7. Feature Flag Configuration
- Configuration key: `WEEKLY_BRIEF_ENABLED`
- Default value: `0` (OFF)
- When OFF: Generator runs in offline preview mode only; automated delivery systems refuse dispatch and log `[WEEKLY_BRIEF_DISABLED]`.
