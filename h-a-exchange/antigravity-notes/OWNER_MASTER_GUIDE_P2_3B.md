# Owner Click-by-Click Master Guide: P2 & Section 3b Operations (`owner-guide-writer` Skill S10)
**Date:** 2026-10-11 IST  
**Skill Applied:** `.agent/skills/owner-guide-writer/SKILL.md`  
**Audience:** RB (Site Owner — Plain-English Click-by-Click Steps)

---

## Part 1: Priority 1 & P0-A — Upload `ipob-hubs-1.3.1.zip` (3 Minutes)
- **Where You Will Work**: WordPress Admin (`https://ipobulletin.com/wp-admin/`)
- **Why We Are Doing This**: Activates the homepage H1 tag, removes duplicate schema, cleans all `noindex` and retired 301 pages out of your XML sitemaps, and adds image dimensions for faster page speed.

### Step-by-Step Instructions
1. Locate the file `wp-plugin/dist/ipob-hubs-1.3.1.zip` in your repository folder (`C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-plugin\dist\ipob-hubs-1.3.1.zip`).
2. Open `https://ipobulletin.com/wp-admin/` and click **Plugins -> Add New Plugin** in the left menu.
3. Click **Upload Plugin** at the top of the screen.
4. Click **Choose File**, select `ipob-hubs-1.3.1.zip`, and click **Install Now**.
5. On the next screen (*"This plugin is already installed"*), click the blue **Replace current with uploaded** button.

### How to Check It Worked
- Open `https://ipobulletin.com/` and view page source (`Ctrl+U`): you will see `<h1 class="screen-reader-text ipob-home-h1">IPO Bulletin — Indian Mainboard & SME IPO News, GMP, Subscription & Listing Tracker</h1>`.
- **How to Undo (30-Second Rollback)**: Upload `wp-plugin/dist/ipob-hubs-1.3.0.zip` the exact same way.

---

## Part 2: Priority 2 (P2) — GMP Tab Data, `IPOB_API_KEY`, 1D vs Previous Close & 3 Unverified Posts

### 2A. Live Audit of GMP Tab Data & `1D vs Previous Close`
- **Live Verification Executed**:
  - `GET https://api.ipobulletin.com/api/v1/gmp` returns `HTTP 200 OK` with **45 live IPO GMP records** (e.g., *Vans Electroengineerings*, *Robokidz Eduventures*) and `https://ipobulletin.com/gmp-updates/` renders **84 table rows** (`HTTP 200 OK`).
  - On `/listed-ipos/` and `/listing-performance/`, the **Listing Day Gain %** is computed as `(listing_price - issue_price) / issue_price * 100` (`wp-plugin/ipob-hubs/includes/hub-data.php` line 134), whereas **1D Change %** in the live market ticker compares current LTP against `prev_close` (previous trading session close).

### 2B. Click-by-Click Guide: Setting `IPOB_API_KEY` in WordPress (If Needed for Authenticated Hub Endpoints)
- **Estimated Time**: 3 minutes
- **Where You Will Work**: IONOS File Manager (or SFTP) -> `wp-config.php`
- **Why We Are Doing This**: `ipob-hubs` (`includes/api.php` line 32) automatically sends your `X-API-Key` header to `https://api.ipobulletin.com` whenever `IPOB_API_KEY` is defined in `wp-config.php`.

1. Log in to **IONOS Hosting** (`https://my.ionos.com/`) -> **Websites & Stores** -> click **Manage Webspace (File Manager)**.
2. In the root folder of `ipobulletin.com`, right-click `wp-config.php` and click **Edit**.
3. Scroll to the line that says `/* That's all, stop editing! Happy publishing. */` and paste this single line right **above** it (replacing `YOUR_KEY_HERE` with your API key):
   ```php
   define( 'IPOB_API_KEY', 'YOUR_KEY_HERE' );
   ```
4. Click **Save**.

### 2C. Re-Check of the 3 Unverified Posts (`#447`, `#754`, `#2471`)
- **Completed in `FACT_CHECK_AUDIT_2026-10-11.md` (PR #75, Merged)**:
  - `#447`, `#754`, and `#2471` are already `status=draft` with `_ipob_retired=1` and HTTP `301` redirects to topical hubs (`https://ipobulletin.com/gmp-updates/` and `https://ipobulletin.com/listed-ipos/`). No public visitors or crawlers can reach unverified text on those URLs.

---

## Part 3: Section 3b — Backups, Bing, Google News, Social Profiles, Subscriber Growth & Email Check

### 3b.1 Weekly IONOS & WordPress Backup Check (2 Minutes)
1. Open **IONOS Dashboard** (`https://my.ionos.com/`) -> **Webhosting** -> **Backup & Restore**.
2. Verify that the latest daily automated backup of **Webspace + MySQL Database** shows today's date (`Green / Completed`).
3. Once a week (every Sunday evening), click **Download Backup Archive** inside WordPress (**UpdraftPlus / Tools -> Export**) and save a copy to your local drive.

### 3b.2 Bing Webmaster Tools Setup & Sitemap Submission (3 Minutes)
1. Go to `https://www.bing.com/webmasters` and sign in with the **same Google account** you use for Google Search Console.
2. Click **Import from Google Search Console** -> click **Continue** -> select `https://ipobulletin.com/` -> click **Import**. (Bing verifies ownership automatically in 10 seconds without touching DNS.)
3. In the left menu of Bing Webmaster Tools, click **Sitemaps** -> click **Submit Sitemap** -> paste:
   ```text
   https://ipobulletin.com/sitemap_index.xml
   ```
   and click **Submit**.

### 3b.3 Google News Publisher Center Check (3 Minutes)
1. Open `https://publishercenter.google.com/`.
2. Select **IPO Bulletin** -> click **Google News -> Edit**.
3. Under **Content Settings -> Feeds**, verify these category feeds are active and fetching `HTTP 200`:
   - Main Feed: `https://ipobulletin.com/feed/`
   - IPO News: `https://ipobulletin.com/category/ipo-news/feed/`
   - Market Analysis: `https://ipobulletin.com/category/market-analysis/feed/`
4. Click **Save and Review** -> verify status says **Live** (or click **Publish** if in draft).

### 3b.4 Social Profiles & Daily Posting Routine (3 Minutes/Day)
- Open `h-a-exchange/antigravity-notes/MORNING_BRIEF_AND_SOCIAL_2026-10-11.md` (generated by Skill S9).
- Copy-paste the ready-to-post **X (Twitter)**, **LinkedIn**, and **Telegram** blocks for today's top stories (`#5203`, `#5201`, `#5185`).
- Ensure each profile bio links to `https://ipobulletin.com/gmp-updates/`.

### 3b.5 Subscriber Growth & Newsletter (`ipob-mail`) Health Check (2 Minutes)
1. In WordPress Admin (`https://ipobulletin.com/wp-admin/`), click **IPO Bulletin Mail** (or **Subscribers**) in the left sidebar.
2. Check **Last Digest Sent** and confirm `news@ipobulletin.com` shows `0` SMTP errors.
3. To test email delivery without emailing subscribers, click **Send Test Email to Admin**, enter your personal email address, and verify the Morning Brief arrives in your Inbox (not Spam).
