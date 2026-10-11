# IPO Bulletin Traffic Drop Diagnosis Playbook

## 1. 5-Factor Root Cause Matrix

| Factor | Diagnostic Signal | Verification Command / Tool | Safe Fix |
|---|---|---|---|
| **1. Tracking Tag Anomaly** | Sudden 50% drop or 100% spike across all channels simultaneously | Inspect live HTML for `google_gtagjs-js` (`GT-T5JNTPMZ` / `G-5SSGH8LG5W`) | Keep exactly ONE tag (Site Kit). Do not enable MonsterInsights or theme `inc/analytics.php`. |
| **2. Retired Post Soft-404s** | Organic impressions drop on older IPO queries after bulk retirement | `python -X utf8 tools/retire_posts.py --fix-retired-targets --dry-run` | Upgrade generic `/` 301 targets to topical hubs (`/gmp-updates/`, `/check-allotment/`, `/open-ipos/`, `/listed-ipos/`). |
| **3. Sitemap / Crawl Bloat** | GSC "Excluded by `noindex`" or "Page with redirect" rises | `python -X utf8 tools/site_review.py` | Filter `_aioseo_noindex=1` and `_ipob_retired=1` posts from WP Core and AIOSEO sitemaps (`ipob-hubs 1.3.1`). |
| **4. Keyword Cannibalization** | Multiple articles on the same IPO/macro theme split impressions | Check 48h post history via WP REST API | Keep `DAILY_POST_CAP=10` and 48h + `MACRO_CLUSTERS` dedup (`content/dedup.py`). |
| **5. IPO Calendar Cyclicality** | Search volume dips between major Mainboard IPO windows | Compare GSC query impressions on brand/IPO terms vs evergreen hubs | Strengthen internal links from every new post to evergreen hubs (`content/article_generator.py`). |

---

## 2. Weekly GA4 & Search Console Checklist
1. **GA4 (`G-5SSGH8LG5W`)**: Compare last 7 days vs previous 7 days for Users, Sessions, Engaged Sessions, and Views by Page Path.
2. **Search Console**: Compare last 7 days vs previous 7 days for Clicks, Impressions, CTR, and Average Position across Web Search and Discover.
3. **Indexing**: Check Page Indexing report -> verify `Excluded by 'noindex' tag` and `Page with redirect` trend downward after `ipob-hubs 1.3.1`.
