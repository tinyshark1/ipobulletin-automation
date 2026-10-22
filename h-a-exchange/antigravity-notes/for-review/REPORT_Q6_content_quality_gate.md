# REPORT — Q6: Content Quality & SEBI Regulatory Gate

**Date:** 22 October 2026  
**Branch:** `feat/q6-content-quality-gate`  
**Commit:** Pending  
**Review Status:** Completed, Ready for Review  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR opened only.
- Zero API keys used or printed. Gemini test spend: $0.00.
- No articles published. Strict gating logic enforced before publish.

---

## 1. Summary of Deliverables
1. **SEBI Rules Table (`data/rules_sebi.json`):**
   - Comprehensive statutory reference table encoding official SEBI ICDR regulations and circulars:
     - **Anchor Lock-in (Reg 253(1)):** 50% locked for 30 days; 50% locked for 90 days. Blocks 15/45/180/365-day claims or claims that 100% is locked for 30 days.
     - **T+3 Listing Timeline (SEBI Aug 2023 Circular & Reg 32(1)):** Listing within 3 working days. Blocks legacy T+6, T+5, or 7-day claims.
     - **Retail Application Ceiling (Reg 2(1)(x)):** Maximum application amount ₹2,00,000 (₹2 lakh). Blocks ₹1L, ₹3L, ₹5L, or ₹10L retail claims.
     - **Employee Reservation (Reg 33 & 129):** Maximum 5% of post-issue capital, max ₹5,00,000 per employee, max 10% discount. Blocks >5% claims.
     - **Allocation Quotas (Reg 6(1) vs Reg 6(2)):** Profitability route (min 35% Retail, max 50% QIB, min 15% NII); QIB route (max 10% Retail, min 75% QIB). Blocks invalid combinations.
     - **Price Band Spread (Reg 127):** Cap price $\le 1.20 \times$ Floor price (max 20% spread). Blocks spreads exceeding 20%.
     - **Trading Days & Weekend Prohibition:** Regular trading Monday–Friday only. Blocks "trading on Sunday", "market open on Sunday", and Saturday trading (without Muhurat exception).
     - **Taxonomy Protection:** Educational guides under `/ipo-guides/` strictly prohibited from creating or linking to company `ipob_ipo` hub terms.
     - **Bidding Window (Reg 128):** Minimum 3 working days, maximum 10 working days.
2. **Quality Gate Engine (`quality/sebi_quality_gate.py`):**
   - Singleton validator `SEBIQualityGate` performing regex pattern matching and numeric formula calculations.
   - Integrated into `quality/prepublish_gate.py:607-613` (instantly appends rejection block to `res.blocks`).
   - Integrated into `quality/publish_rules.py:582-588` as `check_sebi_rules()`.
3. **Unit Test Suite (`tests/test_q6_sebi_quality_gate.py`):**
   - 24/24 unit tests passing in 0.93s, covering every single regulatory rule and edge case.

---

## 2. File & Line References
- `data/rules_sebi.json:1-175`: Full statutory rules definition with citations, section numbers, allowed values, and prohibited regex patterns.
- `quality/sebi_quality_gate.py:1-125`: Regulatory validation engine.
  - Line 50: Pattern check against statutory rules table.
  - Line 67: Numeric price band spread calculation `(Cap - Floor) / Floor <= 20%`.
  - Line 95: Guide post taxonomy protection.
  - Line 106: Anchor tranche ratio verification.
- `quality/prepublish_gate.py:607-613`: Pre-publish integration point.
- `quality/publish_rules.py:582-588`: `check_sebi_rules()` helper entrypoint.
- `tests/test_q6_sebi_quality_gate.py:1-205`: 24 comprehensive unit tests.

---

## 3. Proof of Execution

### Unit Test Execution (`pytest tests/test_q6_sebi_quality_gate.py`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
plugins: anyio-4.15.1
collected 24 items

tests\test_q6_sebi_quality_gate.py ........................              [100%]

============================= 24 passed in 0.93s ==============================
```

---

## 4. Known Gaps & Assumptions
1. **Special Session Muhurat Exception:** Saturday/Sunday trading is prohibited by default, with an explicit exception regex pattern permitting notified Diwali Muhurat trading sessions.
2. **Upcoming SEBI Amendments:** SEBI periodically issues consultation papers (e.g. regarding SME minimum lot sizes). As new circulars are notified, they can be added directly to `data/rules_sebi.json` without modifying code.
