---
name: ipo-fact-checker
description: Verifies IPO and market articles against the official NSE/BSE listed-company register, exchange calendar, and research dossier; blocks ungrounded dates, already-listed IPO claims, and future-dated assertions; executes the safe draft + 301 retirement workflow.
---

# IPO Fact-Checker (`ipo-fact-checker`)

Use this skill before publishing or when auditing live/draft posts on **IPO Bulletin (`ipobulletin.com`)** to ensure zero factual hallucinations, zero "upcoming IPO" articles for already-listed companies, and 100% grounded dates and figures.

## Companion Files
- [`fact_check_checklist.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/ipo-fact-checker/fact_check_checklist.md) — Per-post fact-check scorecard and audit report template.

---

## 1. Four-Gate Fact-Checking Protocol

### Gate 1: NSE / BSE Listed-Company Register Check
- **Source of Truth**: `research/listed_register.py` (`data/listed_companies.json`, refreshed daily from official NSE `EQUITY_L.csv`, `SME_EQUITY_L.csv`, and BSE scrip master).
- **Rules (`quality/publish_rules.py::check_not_already_listed`)**:
  1. **Already-Listed Guard**: If `research.listed_register.lookup(company)` matches an NSE or BSE listed company and the listing date is more than 7 days before the article's publish date, the article **MUST NOT** frame the company as an upcoming IPO, DRHP filing, open issue, subscription update, allotment check, or grey market premium (GMP) story.
  2. **7-Day Listing-Day Window**: Listing-day / debut performance stories (`lists at`, `debuts at`, `listing gain/discount`) are permitted **only within 7 calendar days** after the official listing date (`0 <= (publish_date - listing_date).days <= 7`).
  3. **Unknown Listing Date at Publish Time**: When `unknown_date_blocks=True` (all new pipeline runs), a listed company whose exact listing date is missing in the register is blocked from any IPO or listing-day story.
  4. **Follow-On / Subsidiary Exception**: Allowed only when the headline or body explicitly states `FPO`, `QIP`, `rights issue`, `OFS`, or names an unlisted subsidiary (`subsidiary IPO`, `unit IPO`).

### Gate 2: Calendar Date Grounding
- **Source of Truth**: `content/date_grounding.py` and `quality/publish_rules.py::check_dates_grounded`.
- **Rules**:
  1. Every explicit calendar date (`14 October`, `Oct 14–16`, `2026-10-14`) in an IPO, allotment, GMP, or listing article must appear in either the verified research dossier (`ground_truth_snippets` / `verified_claims`) or the official NSE/BSE/SEBI exchange calendar (`data/exchange_links.json`).
  2. **No Future-Dated Certainty**: Never state a future listing price, future subscription multiple, or unannounced allotment date as fact.
  3. **Evergreen Guides**: Articles in `IPO Guides` (`IPO Bulletin Research Bureau`) must contain no issue-specific calendar dates (only today's `"As of <date>"` reference is permitted).

### Gate 3: Numerical & Primary-Source Dossier Verification
- **Source of Truth**: `quality/prepublish_gate.py` and `content/exchange_links.py`.
- **Rules**:
  1. Every financial figure — price band (`₹X–₹Y`), issue size (`₹X crore`), fresh issue vs OFS split, lot size, subscription multiples (`QIB`, `NII`, `Retail`, `Total`), GMP (`₹X`), revenue, PAT, and margins — must match the verified dossier.
  2. **No Invented / N/A Placeholders**: Never invent missing figures and never render `N/A`, `TBD`, or `to be announced` table rows (`content/empty_rows.py` strips empty rows automatically).
  3. **Primary Sources**: Attach verified NSE, BSE, or SEBI links via `content/exchange_links.py` when matched.

### Gate 4: Safe Retirement Workflow (Draft + 301 Redirect)
- **Strict DO-NOT-TOUCH Rule**: **Never delete** any post, media item, or page.
- **Step 1 — Dry Run First**:
  ```bash
  python -X utf8 tools/audit_listed_posts.py --dry-run --skip-refresh
  python -X utf8 tools/retire_posts.py --ids <id1>,<id2>
  ```
- **Step 2 — Execute Retirement (Moves to `draft` + records 301 redirect in `ipob-hubs`)**:
  ```bash
  python -X utf8 tools/retire_posts.py --ids <id1>,<id2> --symbol <NSE_SYMBOL> --execute
  ```
- **Step 3 — Upgrade Generic `/ipo/` Redirect Targets to Specific Hubs**:
  ```bash
  python -X utf8 tools/retire_posts.py --fix-retired-targets
  python -X utf8 tools/retire_posts.py --fix-retired-targets --execute
  ```
- **Step 4 — Live HTTP Verification**:
  Verify that requesting the retired URL as an anonymous visitor returns `HTTP 301` pointing to `/stock/<slug>/`, `/ipo/<slug>/`, or `/listed-ipos/`.
