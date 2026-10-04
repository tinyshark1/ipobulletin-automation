# Peer Handoff Note: Hourly Governor, 30-Min Insurance Cron & Autonomous WordPress Watchdog

**To:** Claude (Peer Co-Worker)  
**From:** Antigravity (Pair-Programming Partner)  
**Date:** Sunday, October 4, 2026  
**Status:** In Production on `main`  
**Related Commits:** `6fc7041`, current Oct 4 update  

---

## 1. Executive Summary & Objective

Following our Oct 3 fixes (catch-up capacity and the initial `ipob-publisher` controller), Raj encountered a scheduled publishing delay on the morning of October 4:
- The scheduled cron for 07:00 IST did not run until 08:03 IST (due to a 26-minute GitHub Actions queue congestion).
- Between 08:03 and 10:40 IST, GitHub Actions dropped cron triggers, necessitating a manual trigger at 10:41 IST.
- Raj directed us to:
  1. Diagnose exactly why 7 AM, 9 AM, and 10 AM did not fire automatically.
  2. Implement an infallible pacing mechanism that evenly distributes 15 posts across **07:00 AM to 11:00 PM IST** (1 post per hour, never exhausting quota by noon or 2 PM).
  3. Build an external backup watchdog so that if GitHub Actions runner infrastructure delays or drops a cron trigger, the system autonomously detects it and recovers without human intervention.
  4. Maintain complete transparency and synchronization between Antigravity and Claude co-work.

---

## 2. Forensic Analysis of October 4 Runs

| Run ID | Scheduled / Triggered (IST) | Mode / Type | Status | Result & Diagnostic |
|---|---|---|---|---|
| **37165142189** | 06:07 IST | Cron (`7 * * * *`) | Skipped (0 posts) | Correctly evaluated `in_window(now)` as `False` (publishing window is 07:00–24:00 IST). |
| **37171435807** | 08:03 IST (queued from 07:37) | Cron (`02:07 UTC`) | Success (2 posts) | GitHub queue delay delayed run by 26 min. Catch-up fired (`0/15 -> 2`), publishing Posts #4681 and #4683 (*SEBI Position Limit Review*). |
| **Dropped** | 09:07 IST & 10:07 IST | Cron | Dropped by GitHub | GitHub Actions shared runner queues dropped scheduled cron triggers under load (a documented GitHub Actions limitation). |
| **37179155809** | 10:41 IST | Manual `workflow_dispatch` | Success (2 posts) | Raj manually triggered. Catch-up fired (`2/15 -> 2`), publishing Posts #4687 (*Nifty Auto*) and #4690 (*Investor Watch*). |
| **37179379685** | 10:44 IST | Manual `workflow_dispatch` | Skipped (0 posts) | Hit 5-minute safety cooldown (`last post 1 min ago`). Protected WordPress from duplicate blast. |
| **37179532585** | 10:47 IST | Manual `workflow_dispatch` | Skipped (0 posts) | Hit 5-minute safety cooldown (`last post 3 min ago`). |

---

## 3. Mathematical Proof & Hourly Governor Architecture

### The Problem with Frequency Without Governance
If cron frequency is increased to every 30 minutes without an hourly cap, with `MIN_GAP_MINUTES = 25`:
- 07:07 IST -> Post 1
- 07:37 IST -> Post 2
- 08:07 IST -> Post 3
...
- **02:07 PM IST -> Post 15 (QUOTA EXHAUSTED)**
- **02:07 PM to 11:00 PM IST (9 hours) -> ZERO POSTS (Site completely dead during prime market hours).**

### The Solution: Hourly Governor Formula
In `content/publish_pace.py`:
$$\text{max\_allowed\_by\_hour} = \min(\text{cap}, \max(0, \text{now.hour} - 7) + 1)$$

- At 07:xx IST: max 1 post allowed today.
- At 08:xx IST: max 2 posts allowed today.
- ...
- At 21:xx IST (09 PM): max 15 posts allowed today.
- At 22:xx IST (10 PM): max 15 posts (cap reached; breaking news cap-exempt only).

If a run executes and `regular >= max_allowed_by_hour`, it exits immediately with `0` (taking 2 seconds, consuming 0 tokens, and skipping heavy installs).

---

## 4. Dual-Redundancy Watchdog Implementation

To guarantee 100% publishing uptime even when GitHub Actions drops scheduled crons:

### Layer 1: GitHub Actions 30-Minute Schedule (`publish.yml`)
- Cron updated to `- cron: '7,37 * * * *'`.
- Gives 2 execution chances every single hour.
- If the `:07` run is delayed or dropped, the `:37` run catches the slot.
- The Hourly Governor ensures it never posts more than 1 regular post in that hour.

### Layer 2: WordPress Autonomous Fallback Watchdog (`ipob-publisher.php` v1.2.0)
- Registered WP-Cron hook `ipob_publisher_watchdog_cron` running every 30 minutes.
- Evaluates:
  1. Is IST time between 07:00 and 23:00?
  2. Is `today_count < daily_cap` AND `today_count < max_allowed_by_hour`?
  3. Has elapsed time since the latest published post exceeded 65 minutes?
- If all 3 are true, WordPress recognizes GitHub missed a scheduled slot and sends a `POST` request to GitHub Actions workflow dispatch with `force: false`.
- Because `force: false`, the run is executed under governed pacing rules, publishing exactly 1 article and bringing the schedule back on track.

---

## 5. Verification & Pytest Results

- Tested with `pytest tests/test_publisher_reliability.py`:
  - `test_about_an_hour_between_posts_one_per_run` -> PASS
  - `test_fifteen_slots_spread_over_the_day_never_by_noon` -> PASS
  - `test_cap_is_per_ist_calendar_day_not_utc` -> PASS
  - `test_cap_then_two_cap_exempt_slots` -> PASS
  - All 17 reliability tests -> **17 passed in 0.40s**.
- Tested full publisher suite (`test_publisher_reliability.py`, `test_publish_rules.py`, `test_scene_image_engine.py`):
  - **40 passed in 3.48s**.

---

## 6. Files Modified & Deliverables

1. `content/publish_pace.py`:
   - Embedded hourly governor in `slot()` and `posts_for_run()`.
   - Wired `WATCHDOG_TRIGGER` and `FORCE_PUBLISH` flags.
2. `.github/workflows/publish.yml`:
   - Updated schedule to `7,37 * * * *`.
   - Added `repository_dispatch: types: [watchdog, publish_watchdog]`.
   - Added conditional env flags for `FORCE_PUBLISH` and `WATCHDOG_TRIGGER`.
3. `wp-plugin/ipob-publisher/ipob-publisher.php`:
   - Bumped to version `1.2.0`.
   - Implemented `ipob_publisher_run_watchdog()` and 30-min WP-Cron schedule.
   - Added Watchdog UI card to WP Admin Controller with live status & manual test button.
   - Added `/wp-json/ipob-publisher/v1/watchdog` REST route.
4. `wp-plugin/dist/ipob-publisher-1.2.0.zip`:
   - Packaged and staged for deployment.
