# Guide: WordPress Real Cron Setup (Eliminating Stalled Schedules)

**Target Audience**: Raj K Verma (Owner)  
**Objective**: Replace WordPress passive visitor-triggered pseudo-cron with a reliable, guaranteed external cron execution every 5 minutes.

---

## 1. Why is this necessary?

By default, WordPress's internal scheduler (`wp-cron.php`) is **passive**:
- It only triggers when a human visitor opens an HTTP page on `ipobulletin.com`.
- During off-peak hours (e.g. 02:00–07:00 IST), visitors are scarce. Consequently, scheduled background jobs (such as Layer L2 fallback watchdog, morning cache warmers, and subscriber lifecycle queues) stall.
- Furthermore, when a human visitor does arrive, WordPress forces their browser request to execute the delayed queue, creating noticeable 2–4 second page load delays.

**The Fix**:
1. Ping `https://ipobulletin.com/wp-cron.php?doing_wp_cron` every 5 minutes from a dedicated external service.
2. Disable internal visitor execution by setting `define('DISABLE_WP_CRON', true);` in `wp-config.php`.

---

## 2. Option A: Free Setup via cron-job.org (Recommended - 2 Minutes)

`cron-job.org` is a reliable, free external cron service that monitors and triggers webhooks on an exact clock.

### Step-by-Step Instructions:
1. Go to [https://cron-job.org/](https://cron-job.org/) and Sign Up (or Log In).
2. Click **Create Cronjob** (blue button in dashboard).
3. Fill in the following fields:
   - **Title**: `IPOBulletin WP-Cron`
   - **URL**: `https://ipobulletin.com/wp-cron.php?doing_wp_cron`
   - **Execution Schedule**: Select **Every 5 minutes** (or Cron Expression: `*/5 * * * *`).
   - **Request Method**: `GET`
   - **Notifications**: Check "Notify on failure" so you receive an email if the web server ever goes down.
4. Click **Create**.
5. Done! The service will now ping `wp-cron.php` precisely every 5 minutes, 24 hours a day, 365 days a year.

---

## 3. Option B: IONOS Web Hosting Scheduled Task (Alternative)

If you prefer hosting-level execution inside your IONOS Web Hosting control panel:

1. Log into your [IONOS Control Panel](https://my.ionos.co.uk/ or https://my.ionos.com/).
2. Navigate to **Hosting** $\rightarrow$ **Manage**.
3. Under **Advanced Settings**, click **Cron Jobs** (or Scheduled Tasks).
4. Click **Add Cron Job**:
   - **Name**: `IPOBulletin WP Cron`
   - **Command / URL**:
     ```bash
     curl -s -L https://ipobulletin.com/wp-cron.php?doing_wp_cron > /dev/null 2>&1
     ```
   - **Frequency**: Every 5 minutes (`*/5 * * * *`).
5. Click **Save**.

---

## 4. Final Step: Disable Passive Visitor Execution in WordPress

Once Option A or Option B is active:
1. Open your `wp-config.php` file on the server (via SFTP or IONOS File Manager).
2. Right before the line `/* That's all, stop editing! Happy publishing. */`, add:
   ```php
   define( 'DISABLE_WP_CRON', true );
   ```
3. Save the file.

### Verification:
Visit `https://ipobulletin.com/wp-json/ipob-publisher/v1/observer` while logged in as administrator. You will see:
`{"slot":"2026-10-XXTXX","action":"none","detail":"slot has post #XXXX"}`
indicating that the observer is waking up on a predictable 5-minute schedule.
