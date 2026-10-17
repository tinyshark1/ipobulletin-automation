# Bing Webmaster Tools — 1-Click Setup Guide for Raj

> **Why Bing matters**: Bing powers search results for **Microsoft Bing, Yahoo Search, DuckDuckGo, and Ecosia**. Completing this 5-minute setup opens up indexing to all four engines simultaneously.

---

## Step 1: 1-Click Import from Google Search Console (Fastest & Verified)

1. Open your browser and go to: **[https://www.bing.com/webmasters](https://www.bing.com/webmasters)**
2. Click **Get Started** and sign in using the **same Google account** that owns Google Search Console for `ipobulletin.com`.
3. You will see two options:
   - **Option A (Recommended)**: *"Import your sites from GSC"*
   - Option B: *"Add your site manually"*
4. Click **Import** under Option A.
5. Review the permissions prompt and click **Continue**.
6. Select **`https://ipobulletin.com`** from your verified GSC properties list and click **Import**.
7. Bing will automatically verify domain ownership and import your verified status instantly without editing DNS or uploading files.

---

## Step 2: Confirm XML Sitemap Submission

1. Once imported, click on **Sitemaps** in the left navigation sidebar.
2. Verify if the primary sitemap index is listed:
   - URL: `https://ipobulletin.com/sitemap_index.xml`
3. If not listed, click **Submit Sitemap**, paste:
   ```text
   https://ipobulletin.com/sitemap_index.xml
   ```
   and click **Submit**.
4. Status will change to *Processing* and then *Success*.

---

## Step 3: IndexNow Live Status (Already Active & Verified)

You do **NOT** need to configure IndexNow manually. The engineering desk has verified that:
- **IndexNow Key File**: `https://ipobulletin.com/8b214e03477da894176ae9ff4afc0556.txt` is **HTTP 200 Live**.
- **Automated Pinging**: The publisher engine automatically pings Bing and the IndexNow network (`https://www.bing.com/indexnow` and `https://api.indexnow.org/indexnow`) every time an article is published or an incremental living update is applied.

---

## Step 4: Weekly Bing Tracking

Once imported, we will track and record Bing indexing metrics weekly alongside GSC in `h-a-exchange/antigravity-notes/SCORECARD.md`:
- Total URLs Indexed on Bing
- Organic Impressions & Clicks from Bing/Yahoo
- IndexNow crawl activity
