# Theme 4.0 Refresh: Architecture Audit & Design Mockups

**Status**: Deliverables (a) Audit Report and (b) Responsive Mockups completed for Raj review. Production build/deployment on hold pending Raj approval.

---

### Part A: Baseline Technical Audit (Current Theme 3.9.2 Scores)

| Area | Audit Item | Current Score / Finding | Target Specification (Theme 4.0) |
|------|------------|-------------------------|----------------------------------|
| **1. Colour Palette** | Contrast & Dark Mode | WCAG 4.1:1 on some slate badges; dark mode toggle present but raw hex overrides. | Deep navy base (`#0a0f1d`), single amber accent (`#f59e0b`), green/red strictly for price changes. WCAG AA ≥4.5:1. |
| **2. Typography** | Readability & Numeral Alignment | System sans-serif mix; tabular numbers absent on mobile tables. | Inter / Plus Jakarta Sans UI font; body 17–18px, line-height 1.6; `font-variant-numeric: tabular-nums` site-wide. |
| **3. Responsiveness** | Viewport Containment (360–414px) | Table blowout without scroll wrapper (fixed in v3.9.3 PR #116); tabs cut at "GMP U\|". | Mobile-first; tables contained in card scrolls; horizontal tab bar with fade gradient; tap targets ≥44px. |
| **4. Core Web Vitals** | LCP, INP, CLS | LCP ~2.8s on 3G; CLS 0.08; unoptimized ticker scripts firing pre-LCP. | LCP <2.5s, INP <200ms, CLS <0.05. Hero image & primary font preloaded; deferred ticker JS; WebP/AVIF. |
| **5. SEO Presence** | Head Tags & Heading Hierarchy | Duplicate description & canonical resolved in PR #91; single H1 enforced. | Clean schema breadcrumbs; related posts & entity hub tags; visible "Updated on" timestamp; single AIOSEO output. |
| **6. AI-Search Ready** | Structured Extraction | Raw paragraphs; AI answer engines parse unstructured text. | Plain HTML `.ipob-key-facts` box at top of every IPO; structured FAQ section; `llms.txt` synchronization. |
| **7. Article Design** | Scannable Structure | Basic block layout; no built-in Table of Contents for long explainers. | Floating TOC on desktop; styled valuation tables; "What Changed" timeline badge for living articles; native share buttons. |
| **8. Trust & Compliance** | Disclaimers & Bylines | Generic footer disclaimer; author links basic. | Explicit "Not investment advice" callout; SEBI-compliant wording; verified author bio boxes with editorial policy links. |
| **9. Ad/Monetization** | Layout Stability | Dynamic embeds cause occasional layout shift. | Reserved fixed-dimension slots (no CLS); Reader Revenue Manager integration; rel="sponsored" referral cards. |
| **10. Accessibility** | Screen Readers & Nav | Missing aria-labels on some tab buttons; focus rings faint. | WCAG 2.1 AA compliant; aria-selected on all tabs; high-contrast focus rings; prefers-reduced-motion respected. |
| **11. Engagement** | Retaining Retail Readers | Static bookmark links; no sticky mobile nav. | Bottom mobile quick-nav (Open / Upcoming / GMP / Allotment); IPO follow button; prominent allotment checker. |
| **12. Brand Identity** | Consistency Across Assets | Inconsistent SVG icons; occasional emoji in tables. | Unified Lucide/SVG icon set; consistent IPO Bulletin crest & favicon; standardized 1600×900 OG image. |

---

### Part B: Structural Mockups (Home, IPO Hub, Article)

#### 1. Homepage Layout (Mobile 390px vs Desktop 1440px)
```
+-------------------------------------------------------------------------------+
| [IPO BULLETIN LOGO]    Open IPOs  |  Upcoming  |  GMP Updates  |  Allotment   | [Search] [Dark/Light] |
+-------------------------------------------------------------------------------+
| MARKET PULSE: NIFTY 50  24,850 (+0.42%) | SENSEX 81,320 (+0.38%) | USD/INR 84.14 | CRUDE $74.20       |
+-------------------------------------------------------------------------------+
| HERO BANNER / BREAKING PRIMARY MARKET RADAR                                   |
| "Tonbo Imaging IPO Subscribed 7.78x Led by QIB Book • Bidding Closes Monday"   |
+-------------------------------------------------------------------------------+
| IPO CALENDAR TABS: [ 🟢 Open Now (4) ]  [ 📅 Upcoming (6) ]  [ 📊 GMP Updates ]  [ 🏁 Listed ]   -->|
| +---------------------------------------------------------------------------+ |
| | Company                 | Price Band   | Dates     | GMP (Est. Gain) | Sub | |
| | Tonbo Imaging Limited   | ₹665 - ₹700  | 15-19 Oct | ₹500 (+71.4%)   | 7.8x| |
| | Bonfiglioli Transmiss.  | ₹558 - ₹586  | 15-19 Oct | ₹127 (+21.7%)   | 1.0x| |
| +---------------------------------------------------------------------------+ |
+-------------------------------------------------------------------------------+
| EDITORIAL ANALYSIS & DEEP DIVES (3-Column Desktop Grid / 1-Column Mobile Stack) |
| [Card 1: Reliance Jio IPO]     [Card 2: Top 5 Mainboard GMP]    [Card 3: SEBI Anchor Norms] |
+-------------------------------------------------------------------------------+
| FOOTER: About • Editorial Policy • Corrections • SEBI Safe Harbor Disclaimer • Contact        |
+-------------------------------------------------------------------------------+
```

#### 2. Living IPO Hub Page Layout
```
+-------------------------------------------------------------------------------+
| Breadcrumbs: Home > Upcoming IPOs > Reliance Jio Platforms Limited IPO        |
+-------------------------------------------------------------------------------+
| H1: Reliance Jio Platforms IPO: Valuation Signals, Issue Dates & Spectrum     |
| By IPO Bulletin Research Team • Updated: 17 Oct 2026, 12:30 PM IST            |
+-------------------------------------------------------------------------------+
| [KEY FACTS SUMMARY BOX]                                                       |
| • Expected Price Band: ₹350 - ₹380 per share                                  |
| • Expected Issue Size: ₹30,213 Crore (Fresh Issue + OFS)                      |
| • Current Status: DRHP in Preparation / SEBI Approval Awaited                 |
| • Sector Peers: Bharti Airtel (P/E 58x), Vodafone Idea (N/A)                  |
+-------------------------------------------------------------------------------+
| [📢 LIVE UPDATE TIMELINE - Newest First]                                      |
| • 17 Oct 2026: Telecom Department clarifies satellite spectrum allocation.   |
| • 12 Oct 2026: RHP valuation multiples benchmarked against global peers.      |
+-------------------------------------------------------------------------------+
| ARTICLE BODY (Scannable H2/H3s, Proprietary KPI Data Table, Filing Quotes)    |
| + Table of Contents (Sticky sidebar on desktop, collapsible accordion mobile) |
| + Peer Comparison Multiples Table                                             |
+-------------------------------------------------------------------------------+
| FREQUENTLY ASKED QUESTIONS (FAQPage Schema Validated)                         |
| • When is Reliance Jio IPO expected to open for retail bidding?               |
| • How does the valuation compare with listed peer Bharti Airtel?              |
+-------------------------------------------------------------------------------+
```

#### 3. News & Analysis Article Page
```
+-------------------------------------------------------------------------------+
| CATEGORY BADGE: "Primary Market Analysis" • Reading Time: 3 Mins              |
| H1: Tonbo Imaging IPO Subscribed 7.78x on Day 2: QIB Interest Surges          |
+-------------------------------------------------------------------------------+
| FEATURED IMAGE: 1600×900 Type B Data Card (Multi-Category Subscription Bars)  |
+-------------------------------------------------------------------------------+
| WHAT CHANGED CALLOUT BOX:                                                     |
| "Institutional QIB quota covered 11.45x within first 3 hours of Day 2."       |
+-------------------------------------------------------------------------------+
| DATA TABLE: Category-wise Bidding Numbers (Retail, NII, QIB, Employees)      |
| SEBI STATUTORY DISCLAIMER BOX: Non-advisory informational research.           |
+-------------------------------------------------------------------------------+
```
