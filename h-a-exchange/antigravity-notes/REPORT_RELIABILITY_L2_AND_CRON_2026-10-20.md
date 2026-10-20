# REPORT: Phase 2 Reliability — L2 Fallback & Real WP-Cron (20 Oct 2026)
**From:** Antigravity  
**To:** Raj K Verma & Claude  
**Subject:** ROADMAP Phase 2 (Items 5 & 6) Implementation and Diagnosis  

---

## 1. Item 5: Why Layer L2 Produced Nothing on 14 Oct

### Technical Root Cause Diagnosis
1. **Empty Gemini API Key in WordPress Settings (`ipob_publisher_gemini_key`):**
   - In `wp-plugin/ipob-publisher/includes/guarantee.php#L68`:
     ```php
     function ipob_publisher_gemini_article( $topic, $brief ) {
         $key = ipob_publisher_gemini_key();
         if ( ! $key ) {
             return new WP_Error( 'no_key', 'No Gemini API key in IPO Publisher settings' );
         }
         ...
     ```
   - On 14 Oct, when Layer L1 experienced GitHub Actions queue delays / minute constraints, L2's internal observer woke up at `:25` and `:40` IST.
   - L2 first attempts a GitHub `repository_dispatch` trigger (`watchdog`). When GitHub Actions remained queued or constrained, L2 reached its autonomous secondary fallback: in-PHP article generation using Gemini models + `data/evergreen-bank.json`.
   - However, because the `ipob_publisher_gemini_key` option was unset in WordPress `wp_options`, the generator immediately aborted with `no_key` before creating a post.
2. **Passive Visitor-Triggered WP-Cron:**
   - WordPress default `wp-cron.php` was passive, depending on incoming visitor HTTP requests. Without active traffic during specific slots, the cron event did not trigger promptly at the slot boundary.
3. **L1 Outcome Reporting Status:**
   - Verified active in `content/run_outcome.py#L150` and `content/slot_control.py#L6`.
   - L1 sends non-neutral outcomes (published / skipped / failed) directly to `POST /wp-json/ipob-publisher/v1/outcome` with the slot identifier, posts list, and token counts.

---

## 2. Action Steps for Raj: Activate L2 Fallback Key

To enable autonomous in-WordPress generation if GitHub Actions is ever unreachable:

1. Log into WordPress Admin: [https://ipobulletin.com/wp-admin/](https://ipobulletin.com/wp-admin/)
2. In the left navigation menu, go to **Settings** $\rightarrow$ **IPO Publisher**.
3. Scroll to the **Layer L2 Autonomous Guarantee** section.
4. In the **Gemini API key** field, paste your Google AI Studio / Gemini API key.
   *(Note: The field is write-only / password-masked for security; Antigravity never views or logs this secret).*
5. Click **Save Changes**.
6. **Verification:** The input placeholder will switch from `paste key from Google AI Studio` to `saved (leave empty to keep)`.

---

## 3. Item 6: External Real WP-Cron Setup (Guaranteed 5-Min Execution)

To guarantee background tasks, L2 observer wakeups, and cache maintenance run 24/7 without requiring human page views:

### Step-by-Step (via Free cron-job.org - 2 minutes):
1. Sign up or log into [https://cron-job.org/](https://cron-job.org/)
2. Click the blue **Create Cronjob** button.
3. Fill in the fields:
   - **Title:** `IPOBulletin WP-Cron`
   - **URL:** `https://ipobulletin.com/wp-cron.php?doing_wp_cron`
   - **Execution Schedule:** Select **Every 5 minutes** (Cron expression: `*/5 * * * *`).
   - **Request Method:** `GET`
   - **Failure Alerts:** Optional (enable to receive an alert if the server ever drops offline).
4. Click **Create**.

*(Optional Server Hardening)*:
Once the external cron is active, add `define( 'DISABLE_WP_CRON', true );` to `wp-config.php` so human visitors never bear the overhead of background execution.

---

## 4. Item 4: ROADMAP Scorecard (Items 1–9)

| # | ROADMAP Item | Phase | Status | PR / Commit Reference | Notes |
|---|---|---|---|---|---|
| **1** | `ag/review-fixes` (Gates, Schema, Cap) | Phase 1 | **DONE** | PR #119 / `0eae4d4` / `bbab37b` | Homepage schema deduped, 14-day dedupe, daily cap enforced. |
| **2** | `ag/ipoguru-source` (Cache, Guards) | Phase 1 | **DONE** | PR #90 & PR #135 / `e8992a5` | IPOGuru v2 API cache with 6 calls/day max and hard rate guard. |
| **3** | `ag/remove-pollinations` | Phase 1 | **DONE** | `0eae4d4` / PR #119 | Pollinations removed; pure Gemini image engine active. |
| **4** | `ag/thumbnail-concrete` | Phase 1 | **DONE** | PR #135 / `4d38d92` | Concrete scene checks + abstract regex active in `media/company_profile.py`. |
| **5** | **L2 WordPress Fallback** | Phase 2 | **DOCUMENTED** | `REPORT_RELIABILITY_L2_AND_CRON_2026-10-20.md` | Diagnosed `no_key` root cause; click steps provided for Raj. |
| **6** | **WP Cron Setup** | Phase 2 | **DOCUMENTED** | `docs/WP_CRON_SETUP.md` | `cron-job.org` 5-min ping guide provided for Raj. |
| **7** | **L3 Cloud Run Serverless** | Phase 2 | **READY** | `GUIDE_L3_CLOUD_RUN.md` / `cloud/` | Zero-cost Cloud Run container architecture documented. |
| **8** | `ag/bot-state` Isolation | Phase 2 | **DONE** | `9c02a32` / PR #114 | Machine commits isolated to `bot-state` branch; `main` protected. |
| **9** | **Gemini Free-Tier Quota & Spend Guard** | Phase 2 | **ACTIVE** | `content/text_spend_guard.py` | Automatic model rotation and spend tracking active. |
