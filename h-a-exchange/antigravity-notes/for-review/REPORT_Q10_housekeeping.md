# REPORT: Q10 — Housekeeping & Maintenance Preparation

**Date**: 22 Oct 2026, 09:45 IST  
**Branch**: `feat/q10-housekeeping`  
**Status**: COMPLETE

---

## 1. Executive Summary & Purpose
In accordance with Claude Work Orders (`ORDERS_2026-10-22_1600_WEEK_BATCH.md` and `PLAN_3WEEK_2026-10-22.md`), this housekeeping item delivers:
1. **Hosting Return Upload Runbook & Checklist**: Exact sequence of zip uploads, installation clicks, and automated verification commands for the day hosting returns.
2. **Release Zip Audit**: Comprehensive classification of all release packages in `for-review/` and `wp-plugin/dist/` into **CURRENT** vs **STALE**.
3. **State of Things Section in `NEXT.md`**: Up-to-date status section added to `h-a-exchange/claude-notes/NEXT.md`.
4. **Merge Conflict Audit for PRs #121 and #128**: Detailed status of PR #121 (`ag/filings-monitor`) and PR #128 (`ag/audio`) evaluated against `main` (`f3f6cd9`) with zero merging.

---

## 2. Release Zip Audit (Current vs. Stale)

| Directory | Zip Package File | Size | Version Status | Recommendation / Rationale |
|---|---|---|---|---|
| `for-review/` | `ipobulletin-v4.0.2.zip` | 171.8 KB | **CURRENT** | Active Theme 4.0.x build. Removes client Yahoo calls, isolative `/markets` feed, clean footer. |
| `for-review/` | `ipobulletin-v3.9.4.zip` | 1.33 MB | **STALE** (Rollback Only) | Retained as emergency rollback only; do not upload during normal upgrade. |
| `for-review/` | `ipobulletin-v3.9.3.zip` | 1.33 MB | **STALE (DEPRECATED)** | Banned due to GA4 double-counting bug. Never upload. |
| `for-review/` | `ipobulletin-v4.zip` | 174.4 KB | **STALE (SUPERSEDED)** | Early rc preview superseded by `ipobulletin-v4.0.2.zip`. |
| `for-review/` | `ipob-schema-1.0.0.zip` | 4.1 KB | **CURRENT** | Delivers valid JSON-LD Article, Org, Breadcrumbs, and conditional FAQ. |
| `for-review/` | `ipob-learning-1.0.0.zip`| 10.8 KB | **CURRENT** | Delivers 6 investor modules and 30 quizzes (Feature flag OFF). |
| `for-review/` | `ipob-hubs-1.3.12.zip` | 61.6 KB | **CURRENT** | Core company hub taxonomy, canonical links, ads.txt exclusions, and noindex protections. |
| `for-review/` | `ipob-hubs-1.3.11.zip` | 60.0 KB | **STALE (SUPERSEDED)** | Superseded by 1.3.12. |
| `for-review/` | `ipob-hubs-1.3.10.zip` | 60.0 KB | **STALE (SUPERSEDED)** | Superseded by 1.3.12. |
| `for-review/` | `ipob-hubs-1.3.8.zip`  | 56.3 KB | **STALE (SUPERSEDED)** | Superseded by 1.3.12. |
| `for-review/` | `ipob-accounts-1.0.3.zip`| 39.4 KB | **CURRENT** | CF-IP trust, DPDP preferences, CSRF nonces, mobile nav integration. |
| `for-review/` | `ipob-accounts-1.0.2.zip`| 39.3 KB | **STALE (SUPERSEDED)** | Superseded by 1.0.3. |
| `for-review/` | `ipob-accounts-1.0.1.zip`| 37.9 KB | **STALE (SUPERSEDED)** | Superseded by 1.0.3. |
| `for-review/` | `ipob-accounts-1.0.0.zip`| 37.9 KB | **STALE (SUPERSEDED)** | Superseded by 1.0.3. |
| `wp-plugin/dist/` | `ipob-publisher-1.4.2.zip` | 51.2 KB | **CURRENT** | Verified publisher plugin with outcome logging and recovery mode. |
| `wp-plugin/dist/` | `ipob-mail-1.9.0.zip` | 44.8 KB | **CURRENT** | Verified email dispatch engine. |

**Summary of Upload Staging**:
All 5 required **CURRENT** release artifacts are pre-staged in `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY`:
1. `ipob-hubs-1.3.12.zip`
2. `ipob-accounts-1.0.3.zip`
3. `ipob-schema-1.0.0.zip`
4. `ipob-learning-1.0.0.zip`
5. `ipobulletin-v4.0.2.zip`

---

## 3. Merge Conflict Check: PR #121 and PR #128 against `main`

### A. PR #128 (`ag/audio`):
- **Title**: `feat(audio): Lane 2 Audio Pilot with Chirp 3 HD engine, budget guard, player UI, and voice review workbench`
- **GitHub Mergeable Status**: `MERGEABLE`
- **Result**: **ZERO CONFLICTS**. PR #128 cleanly merges into `main` (`f3f6cd9`) without any file collisions. Ready for Raj/Claude approval.

### B. PR #121 (`ag/filings-monitor`):
- **Title**: `feat(research): implement official filings monitor and first-to-publish tracking engine`
- **GitHub Mergeable Status**: `CONFLICTING`
- **Conflicting Files**:
  1. `h-a-exchange/antigravity-notes/DAILY_2026-10-17.md`: Historical report file edited concurrently in PR #129 / PR #142.
  2. `.gitignore`: Minor context difference on untracked log entries.
- **Rebase Path**:
  To resolve cleanly when ready to merge:
  ```bash
  git checkout ag/filings-monitor
  git fetch origin main
  git rebase origin/main
  # accept incoming main for DAILY_2026-10-17.md
  git checkout --ours h-a-exchange/antigravity-notes/DAILY_2026-10-17.md
  git add .
  git rebase --continue
  git push --force-with-lease origin ag/filings-monitor
  ```
  *(Zero merges executed; PR remains open in accordance with constraints).*

---

## 4. Hosting Return Checklist Reference
Detailed upload order and post-upload smoke test commands are documented in [`docs/HOSTING_RETURN_UPLOAD_CHECKLIST.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/docs/HOSTING_RETURN_UPLOAD_CHECKLIST.md).

---

## 5. State of Things Summary (`NEXT.md`)
Updated [`h-a-exchange/claude-notes/NEXT.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/claude-notes/NEXT.md) with active status:
- All 10 items (Q1–Q10) completed across independent branches.
- Total Gemini API spend: $0.01946 USD (budget remaining ~$0.98 USD).
- Zero live changes, zero merged PRs.
