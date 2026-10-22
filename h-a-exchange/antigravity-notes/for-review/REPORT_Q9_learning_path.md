# REPORT: Q9 — Learning Path (Plugin on Branch, Offline)

**Date**: 22 Oct 2026, 09:39 IST  
**Branch**: `feat/q9-learning-path`  
**Status**: COMPLETE (Offline Plugin Built & Tested)

---

## 1. Executive Summary & Status
In accordance with Claude Work Orders (`ORDERS_2026-10-22_1600_WEEK_BATCH.md` and `PLAN_3WEEK_2026-10-22.md`), the **IPO Bulletin Investor Learning Path** plugin has been developed and packaged on branch `feat/q9-learning-path`.

> **CONSTRAINTS COMPLIANCE**:
> - **Feature flag defaults to OFF**: `IPOB_LEARNING_ENABLED = false`. Public shortcode renders an offline preview notice unless activated or in test mode.
> - **Zero live modifications**: Developed entirely offline and verified with local unit tests.
> - **DPDP Act 2023 Compliance**: Consent unticked by default; complete self-service data export and permanent data erasure (Right to Erasure) implemented and tested.
> - **Statutory Pedagogy**: Exactly 6 structured beginner modules, each grounded with direct links to official authorities (SEBI, NSE, BSE), followed by a 5-question interactive evaluation quiz (30 total questions).

---

## 2. Deliverables & File References
1. **WordPress Plugin Source**:
   - [`wp-plugin/ipob-learning/ipob-learning.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/ipob-learning/ipob-learning.php):
     - Lines 18-20: `IPOB_LEARNING_ENABLED` feature flag defaulting to `false`.
     - Lines 40-340: `get_lessons_data()` defining the 6 statutory modules, source authorities, and 30 quiz questions.
     - Lines 342-385: REST API route registration (`/lessons`, `/lesson/{id}`, `/quiz/submit`, `/progress`, `/data/export`, `/data/delete`).
     - Lines 425-475: `rest_submit_quiz()` evaluating answers, computing percentage, passing threshold (60%), and recording user progress in user meta.
     - Lines 515-540: `rest_export_data()` generating DPDP Act 2023 portable JSON export.
     - Lines 542-560: `rest_delete_data()` permanently erasing all quiz scores, progress history, and consent records.
     - Lines 565-600: `[ipob_learning_path]` accessible frontend shortcode with accordion cards and DPDP privacy disclosures.
2. **Release Package**:
   - `wp-plugin/dist/ipob-learning-1.0.0.zip` (10.8 KB, SHA-256 verified)
   - Staged to Desktop upload staging: `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipob-learning-1.0.0.zip`
3. **Automated Test Suite**:
   - [`tests/test_q9_learning_path.py`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/tests/test_q9_learning_path.py): 7 unit tests (100% PASS).

---

## 3. Syllabus Overview & Regulatory Grounding

| Lesson ID | Title | Read Time | Official Authority | Statutory Link | Quiz Questions |
|---|---|---|---|---|---|
| **1** | What is an Initial Public Offering (IPO)? | 5 min | **SEBI** (Investor Portal) | `https://investor.sebi.gov.in/` | 5 questions |
| **2** | Price Band and Lot Size Mechanics | 6 min | **NSE India** (IPO Handbook) | `https://www.nseindia.com/products-services/equity-ipo` | 5 questions |
| **3** | Investor Categories & Reservation Quotas | 6 min | **SEBI** (ICDR Regulations) | `https://www.sebi.gov.in/legal/regulations/sep-2018/...` | 5 questions |
| **4** | The Allotment Process & Probability | 7 min | **BSE India** (Public Issues Guide) | `https://www.bseindia.com/publicissue.html` | 5 questions |
| **5** | Listing Day Mechanics & T+3 Timetable | 6 min | **SEBI** (T+3 Mandate Circular) | `https://www.sebi.gov.in/legal/circulars/aug-2023/...` | 5 questions |
| **6** | Primary Market Risks & Red Flags | 7 min | **SEBI** (Risk Disclosures) | `https://investor.sebi.gov.in/investor-education.html` | 5 questions |

**Total**: 6 comprehensive lessons, 37 minutes reading curriculum, 30 interactive questions with immediate answer feedback and pedagogical explanations.

---

## 4. Test Verification
Test Command: `pytest tests/test_q9_learning_path.py -v`
```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation
collected 7 items

tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_dpdp_export_and_deletion PASSED [ 14%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_each_lesson_has_five_quiz_questions PASSED [ 28%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_feature_flag_default_false PASSED [ 42%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_official_source_links_present PASSED [ 57%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_plugin_file_exists_and_lints PASSED [ 71%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_quiz_evaluation_and_scoring PASSED [ 85%]
tests/test_q9_learning_path.py::TestIPOBuffLearningPath::test_six_lessons_defined PASSED [100%]

============================== 7 passed in 0.43s ==============================
```

---

## 5. Assumptions & Known Gaps
- **Assumptions**: Members are identified by their standard WordPress `user_id` when submitting quizzes or requesting data export/deletion.
- **Known Gaps**: Feature flag remains `false` until Raj decides to deploy the learning path and link it in the main navigation.
