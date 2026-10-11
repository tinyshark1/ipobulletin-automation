# S2 `ipo-fact-checker` Live Fact-Check Audit Report (2026-10-11 IST)

**Skill Applied:** `ipo-fact-checker` (`.agent/skills/ipo-fact-checker/SKILL.md` / `skills/ipo-fact-checker/SKILL.md`)  
**Scope:**
1. Full 1,271-post live site listed-company audit (`tools/audit_listed_posts.py --dry-run --skip-refresh`).
2. Re-check of the 3 owner-reviewed `KEEP_IDS` posts (`#447`, `#754`, `#2471`).
3. Re-check of the 3 recent IPO posts held in `draft` for review (`#5161`, `#5156`, `#5139`) and the 3 published SME/unlisted IPO posts with RSS-sourced dates (`#5164`, `#5049`, `#4987`).

---

## 1. Site-Wide Listed-Company Register Audit
- **Command:** `python -X utf8 tools/audit_listed_posts.py --dry-run --skip-refresh`
- **Register Size:** `3,182` NSE/BSE listed companies (`data/listed_companies.json`).
- **Published Posts Checked:** `1,271`
- **Mismatches Found:** **`0`** (all 71 legacy listed/speculative mismatches remain safely retired in `draft` with 301 redirects).

---

## 2. Re-Check of the 3 `KEEP_IDS` Posts (`#447`, `#754`, `#2471`)

| Post ID | Title | Register Match | Fact-Check Verdict | Disposition |
| ---: | :--- | :--- | :--- | :--- |
| **`#447`** | *MV Electrosystems Listing Review* | Listed on NSE (`06 Aug 2026`) | Post-listing performance review; does not claim an upcoming IPO | **Keep Live** (`KEEP_IDS`) |
| **`#754`** | *Bank of Baroda IPO-Pipeline Report* | Listed on NSE (`19 Feb 1997`) | Macro / sector IPO-pipeline analysis mentioning Bank of Baroda; not a BoB IPO claim | **Keep Live** (`KEEP_IDS`) |
| **`#2471`** | *BSE Ltd Shares Analysis* | Listed on NSE (`03 Feb 2017`) | Secondary equity analysis of BSE Ltd shares driven by primary-market volume | **Keep Live** (`KEEP_IDS`) |

---

## 3. Re-Check of the 3 Recent Held-for-Review Drafts (`#5161`, `#5156`, `#5139`) & Unverified SME Posts

| Post ID | Status | Title | Entity | Gate Triggered | Recommendation |
| ---: | :---: | :--- | :--- | :--- | :--- |
| **`#5161`** | `draft` | *SEBI T+3: Streamlined IPO Process Signals Enhanced Investor Efficiency* | SEBI T+3 | Duplicate of evergreen topic covered within 48h (`#5016`, `#5001`) | **Keep in `draft`** (correctly held by dedup/quality gate) |
| **`#5156`** | `draft` | *Ravita Engineering Services IPO: Price Band ₹105–₹112, ₹116 Cr Issue & Key Details* | Ravita Engineering Services | Not in NSE/BSE `exchange_links.json` calendar; held by `prepublish_gate` | **Keep in `draft`** until official NSE Emerge / BSE SME filing link is in `data/exchange_links.json` |
| **`#5139`** | `draft` | *HD Fire Protect IPO: 31% RoNW, Debt-Free, But 40x PE Raises Valuation Questions* | HD Fire Protect | DRHP/valuation analysis held for primary-source verification | **Keep in `draft`** until SEBI DRHP / RHP filing dates are confirmed in `data/exchange_links.json` |
| **`#5164` / `#5049`** | `publish` | *Fusion CX IPO: Price Band ₹275–₹289, ₹702 Cr Issue* | Fusion CX | Grounded in source RSS dossier (`14 Oct`), not yet in `data/exchange_links.json` | **Monitor** — with PR #71 (`SAME_COMPANY_HOURS=48`), duplicate same-company posts within 48h are now blocked |
| **`#4987`** | `publish` | *Vaibhav Vyapaar IPO: Price Band ₹50–₹52, Issue Size & Investor Guide* | Vaibhav Vyapaar | Grounded in source RSS dossier (`8 Oct`), SME issue not in NSE mainboard feed | **Monitor** — no listed-register conflict (`listed=False`) |
