---
name: publishing-ops-monitor
description: Performs daily and real-time operational health checks across Layer L1 (GitHub Actions), Layer L2 (WordPress Observer `ipob-publisher`), and Layer L3 (Google Cloud Run backstop); triages missed hourly slots (`07:00–23:00 IST`) and monitors Gemini text/image spend quotas.
---

# Publishing Ops Monitor (`publishing-ops-monitor`)

Use this skill for daily health checks of the 3-layer publishing guarantee (`L1` / `L2` / `L3`), missed-slot triage, and Gemini quota monitoring on **IPO Bulletin (`ipobulletin.com`)**.

## Companion Files
- [`ops_triage_runbook.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/publishing-ops-monitor/ops_triage_runbook.md) — Hourly slot triage matrix and diagnostic commands.

---

## 1. Three-Layer Publishing Guarantee Architecture (`07:00–23:00 IST`)

| Layer | Runtime | Trigger Minute | Role & Mechanism |
| :---: | :--- | :---: | :--- |
| **L1** | GitHub Actions (`.github/workflows/publish.yml`) | `:07` and `:37` | Primary publisher (`run_pipeline.py`). Acquires slot lock (`POST /wp-json/ipob-publisher/v1/slot-lock`), enforces `DAILY_POST_CAP` (`10`) + `2` cap-exempt breaking slots, and reports outcome (`published`, `no_candidate`, `held`, `api_error`, `cap_reached`, `failed`) to `h-a-exchange/tracker.json` and `/wp-json/ipob-publisher/v1/outcome`. |
| **L2** | WordPress Observer (`wp-plugin/ipob-publisher/includes/guarantee.php`) | Every `5 min` (WP Cron) | At `:25`: if slot is empty and below cap, re-dispatches L1 (`model=backup` if L1 reported `api_error`, else `recovery=true`). At `:40` (or immediately if GitHub dispatch fails): self-publishes an evergreen IPO guide from `data/evergreen-bank.json`. |
| **L3** | Google Cloud Run (`cloud/run_job.py`) | `:50` (Cloud Scheduler) | Independent container backstop (`cloud/Dockerfile`). Runs cheap REST check first (`check()`); if slot is still empty and below daily cap and `L3_DAILY_TOKEN_CAP` (`150,000`), runs `run_pipeline.py` in recovery mode with Vertex AI. |

---

## 2. Daily Health & Quota Check Protocol

### Step 1: Check L1 Run Outcomes (`content/run_outcome.py`)
```bash
python -X utf8 -m content.run_outcome show
```
- Inspect the last 10 outcomes in `h-a-exchange/tracker.json`.
- Check for consecutive `no_candidate`, `held`, `api_error`, or `failed` runs inside `07:00–23:00 IST` (`empty_streak >= 2` triggers `RECOVERY_MODE`).

### Step 2: Check L2 WordPress Slot Ledger (`/wp-json/ipob-publisher/v1/outcome`)
- Query `GET https://ipobulletin.com/wp-json/ipob-publisher/v1/outcome` with WordPress Application Password auth.
- Verify that every active IST hour slot (`YYYY-MM-DDTHH`) has either a published post ID or a clear `cap_reached` / `no_candidate` outcome.

### Step 3: Check L3 Readiness (`cloud/run_job.py`)
```bash
python -X utf8 -m cloud.run_job --check-only
```
- Confirms whether the current IST slot already has a post, whether today's post count is below `DAILY_POST_CAP`, and how many L3 tokens remain out of `150,000`.

### Step 4: Check Gemini Text & Image Quotas
- **Text Spend (`data/text_spend.json`)**: Verify monthly USD spend `< $15.00` (`GEMINI_TEXT_MONTHLY_BUDGET_USD`) and daily call rate well below AI Studio free-tier limits (`250–500 RPD`).
- **Image + Vision Spend (`data/scene_history.json`)**: Verify monthly USD spend `< $20.00` (`SCENE_MONTHLY_BUDGET_USD`) and daily Gemini image calls `< 16` (`SCENE_MAX_PER_DAY`).

---

## 3. Strict Guardrails
- Never weaken or disable `check_not_already_listed`, `check_dates_grounded`, `stale_reason`, `SAME_COMPANY_HOURS=48`, `prepublish_gate`, `audit_listed_posts.py`, `publisher_health.py`, or the L2 observer.
- Never use `force=true` or `FORCE_TOPIC`, and never set `DAILY_POST_CAP > 15`.
