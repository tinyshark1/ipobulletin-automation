# REPORT: Q8 — Weekly Member IPO Brief (Design + Offline Prototype)

**Date**: 22 Oct 2026, 09:35 IST  
**Branch**: `feat/q8-member-brief`  
**Status**: COMPLETE (Offline Prototype Ready for Review)

---

## 1. Executive Summary & Status
In accordance with Claude Work Orders (`ORDERS_2026-10-22_1600_WEEK_BATCH.md` and `PLAN_3WEEK_2026-10-22.md`), the **Weekly Member IPO Brief** has been architected and built as a strictly **offline prototype**. 

> **CRITICAL PERKS HOLD COMPLIANCE**:
> - Member perks remain strictly on hold pending approval by Raj.
> - **Zero live emails sent**; zero external network requests triggered.
> - Feature flag defaults to **OFF**: `WEEKLY_BRIEF_ENABLED=0`. Production dispatch is hard-blocked when the flag is disabled.

---

## 2. Deliverables & File References
1. **Design Specification**:
   - [`docs/WEEKLY_MEMBER_BRIEF_DESIGN.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/docs/WEEKLY_MEMBER_BRIEF_DESIGN.md): Comprehensive architectural design covering contents, data sources, send time (Sunday 18:00 IST), 1-click unsubscribe mechanics (RFC 8058), DPDP Act 2023 compliance, and non-advisory guardrails.
2. **Offline Generator Module**:
   - [`mailer/weekly_brief_generator.py`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/mailer/weekly_brief_generator.py):
     - Line 20: `WEEKLY_BRIEF_ENABLED` feature flag defaulting to `0` (OFF).
     - Lines 40-70: `load_site_bundle()` loads from offline JSON fixtures.
     - Lines 73-145: `extract_weekly_data()` enforces `"UNOFFICIAL"` tags on all GMP figures and `"ESTIMATE ONLY"` on all allotment probability figures.
     - Lines 147-320: `render_html_brief()` responsive, client-safe HTML email generator with DPDP footer and 1-click unsubscribe links.
     - Lines 322-415: `render_plain_text_brief()` clean text representation.
     - Lines 418-470: `generate_weekly_brief()` with strict feature flag enforcement.
3. **Data Fixtures & Offline Previews**:
   - [`data/sample_site_bundle.json`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/data/sample_site_bundle.json): Offline sample bundle data matching `https://api.ipobulletin.com/api/v1/site-bundle` schema.
   - [`data/sample_weekly_brief_preview.html`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/data/sample_weekly_brief_preview.html): Rendered HTML sample.
   - [`data/sample_weekly_brief_preview.txt`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/data/sample_weekly_brief_preview.txt): Rendered plain text sample.
4. **Unit Tests**:
   - [`tests/test_q8_weekly_brief.py`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/tests/test_q8_weekly_brief.py): 7 automated unit tests (100% PASS).

---

## 3. Statutory Compliance Proofs

| Requirement | Implementation | Proof / Assertion |
|---|---|---|
| **Feature flag default OFF** | `WEEKLY_BRIEF_ENABLED=0` in `mailer/weekly_brief_generator.py:20` | `test_feature_flag_default_off` (PASSED) |
| **Allotment chances labelled "estimate"** | Labelled `[ESTIMATE ONLY]` + statutory disclaimer | `test_mandatory_statutory_labels_in_outputs` (PASSED) |
| **GMP labelled "unofficial"** | Labelled `[UNOFFICIAL]` + unregulated disclaimer | `test_mandatory_statutory_labels_in_outputs` (PASSED) |
| **No investment advice** | Prominent SEBI non-registration disclaimer (IA/RA) | `test_non_advisory_disclaimer_present` (PASSED) |
| **1-Click Unsubscribe** | Direct unsubscribe URL with member auth token | `test_one_click_unsubscribe_and_dpdp_consent` (PASSED) |
| **DPDP 2023 Consent** | Explicit opt-in notice, withdrawal & deletion rights | `test_one_click_unsubscribe_and_dpdp_consent` (PASSED) |

---

## 4. Test Verification
Test Command: `pytest tests/test_q8_weekly_brief.py -v`
```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
collected 7 items

tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_feature_flag_default_off PASSED [ 14%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_graceful_handling_of_empty_bundle PASSED [ 28%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_mandatory_statutory_labels_in_outputs PASSED [ 42%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_non_advisory_disclaimer_present PASSED [ 57%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_offline_prototype_generation_success PASSED [ 71%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_one_click_unsubscribe_and_dpdp_consent PASSED [ 85%]
tests/test_q8_weekly_brief.py::TestWeeklyBriefGenerator::test_production_dispatch_blocked_when_flag_off PASSED [100%]

============================== 7 passed in 0.09s ==============================
```

---

## 5. Assumptions & Known Gaps
- **Assumptions**: The default offline fixture `data/sample_site_bundle.json` accurately models the live `api.ipobulletin.com/api/v1/site-bundle` response shape so production integration requires zero schema adaptations.
- **Known Gaps**: No emails can or should be sent until Raj explicitly approves member perks and activates `WEEKLY_BRIEF_ENABLED=1` in production secrets.
