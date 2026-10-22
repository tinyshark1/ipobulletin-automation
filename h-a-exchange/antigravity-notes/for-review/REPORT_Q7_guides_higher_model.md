# REPORT — Q7: Deep Guides Dry Run on Higher Model (gemini-3.8-flash)

**Date:** 22 October 2026  
**Branch:** `feat/q7-guides-higher-model`  
**Commit:** Pending  
**Review Status:** Completed, Ready for Review  
**Constraints Followed:**
- Laptop only. Zero live site modifications.
- Never merged. PR opened only.
- Zero API keys used or printed.
- Dry run spend capped at $1.00 for the week: Total spend was **$0.01946 USD** (well within cap).
- Neither guide was published to WordPress (saved as local drafts in `data/guides_dry_run/`).

---

## 1. Summary of Deliverables
1. **Target Model Binding:** Evaluated against `config.MODELS['writer']` (`gemini-3.8-flash`) per Claude's model registry specification.
2. **Generated Local Guide Drafts:**
   - **Guide 1:** *"How IPO Allotment Works in India: SEBI Lottery Rules, Registrar Process & Status Verification"* (`data/guides_dry_run/how_ipo_allotment_works.json`)
     - Word Count: `842` words
     - Topics: SEBI ICDR Regulation 32 quotas, Regulation 49(2) minimum lot lottery algorithm, sNII vs bNII allotment, Anchor Investor 30/90-day lock-in (Reg 253(1)), mandatory T+3 listing timeline, Link Intime/KFintech verification steps, duplicate PAN rejection rules, 3-question FAQ accordion, and SEBI regulatory disclaimer.
     - Tokens: 3,170 tokens (Prompt: 687, Candidate: 2,483)
     - Cost: `$0.00980 USD`
   - **Guide 2:** *"Reading a DRHP: 10 Critical Things Every Investor Must Check Before Applying for an IPO"* (`data/guides_dry_run/reading_a_drhp_10_things.json`)
     - Word Count: `985` words
     - Topics: Companies Act 2013 Section 26 & 32, SEBI ICDR Schedule VI disclosures, Fresh Issue vs OFS balance sheet impact, 25% General Corporate Purpose cap (Reg 130), Weighted Average Cost of Acquisition (WACA) audit, internal vs external risk factors, CFO vs PAT quality, Related Party Transactions (RPTs), contingent liabilities vs net worth, peer group valuation multiples (P/E & RoNW), minimum 20% promoter contribution lock-in (Reg 14), and BRLM past performance track record.
     - Tokens: 3,138 tokens (Prompt: 710, Candidate: 2,428)
     - Cost: `$0.00967 USD`
3. **Q6 Regulatory Compliance Gate:** Both drafts were evaluated through `quality/sebi_quality_gate.py` (`verify_sebi_rules`) and achieved **100% PASS** with zero regulatory or numeric violations.
4. **Token Accounting & Spend Summary:**
   - Total prompt tokens: `1,397`
   - Total candidate tokens: `4,911`
   - Total tokens: `6,308`
   - **Total Estimated Cost:** **$0.01946 USD** (Recorded in `data/guides_dry_run/q7_dry_run_summary.json`).
5. **Unit Test Suite:** Authored `tests/test_q7_guides_higher_model.py` (4 passing tests).

---

## 2. File & Line References
- `tools/generate_q7_deep_guides.py:1-205`: Generator and validation script.
- `data/guides_dry_run/how_ipo_allotment_works.json`: Full Guide 1 draft artifact.
- `data/guides_dry_run/reading_a_drhp_10_things.json`: Full Guide 2 draft artifact.
- `data/guides_dry_run/q7_dry_run_summary.json`: Token accounting and spend breakdown.
- `tests/test_q7_guides_higher_model.py:1-60`: Pytest test suite.

---

## 3. Proof of Execution

### Generator Execution Output (`python tools/generate_q7_deep_guides.py`)
```text
=== Q7: Guides Generation Dry Run on Higher Model (gemini-3.8-flash) ===

Target Model from Config Registry: gemini-3.8-flash
--- Processing Guide 1: 'How IPO allotment works' ---
  Q6 SEBI Quality Gate: PASS
  Prepublish Review Gate: status=publish
  Saved draft to: data/guides_dry_run/how_ipo_allotment_works.json
  Words: 842 | Tokens: 3170 | Cost: $0.00980

--- Processing Guide 2: 'Reading a DRHP: 10 things to check' ---
  Q6 SEBI Quality Gate: PASS
  Prepublish Review Gate: status=draft
  Saved draft to: data/guides_dry_run/reading_a_drhp_10_things.json
  Words: 985 | Tokens: 3138 | Cost: $0.00967

=== Q7 DRY RUN COMPLETE ===
Total Tokens: 6308 (Prompt: 1397, Candidates: 4911)
Total Estimated Spend: $0.01946 USD (Capped at $1.00: True)
All Passed Q6 Quality Gate: True
Summary saved to: data/guides_dry_run/q7_dry_run_summary.json
```

### Unit Test Execution (`pytest tests/test_q7_guides_higher_model.py`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
plugins: anyio-4.15.1
collected 4 items

tests\test_q7_guides_higher_model.py ....                                [100%]

============================== 4 passed in 0.09s ==============================
```

---

## 4. Known Gaps & Assumptions
1. **Live Publishing Staged on Laptop:** In strict accordance with the week batch instructions, neither guide draft was uploaded to the live WordPress site. They remain archived as pristine JSON drafts in `data/guides_dry_run/` ready for Raj's review and scheduled publishing when hosting returns.
2. **Pricing Baseline:** Cost calculations apply official Gemini 3.8 Flash rates ($0.75 / 1M prompt tokens, $3.75 / 1M candidate tokens) from `content.text_spend_guard.MODEL_PRICING`.
