# Live Traffic & Tracking Health Audit (`traffic-analyst` Skill S8)
**Date:** 2026-10-11 IST  
**Skill Applied:** `.agent/skills/traffic-analyst/SKILL.md`  
**Scope:** Live GA4 / Site Kit tracking verification across `https://ipobulletin.com`, MonsterInsights status check, and 7-day vs previous 7-day traffic drop remediation summary.

---

## 1. Live Tracking Tag Audit (Single-Tag Invariant Confirmed)

| Page Inspected | HTTP Status | Active `gtag.js` Script | Tag ID | MonsterInsights Status | Duplicate Tag? |
|---|---|---|---|---|---|
| `https://ipobulletin.com/` | `200 OK` | `id="google_gtagjs-js"` (Site Kit `1.189.0`) | `GT-T5JNTPMZ` -> `G-5SSGH8LG5W` | `<!-- No tracking code set -->` | **NO (Single Tag)** |
| `https://ipobulletin.com/gmp-updates/` | `200 OK` | `id="google_gtagjs-js"` (Site Kit `1.189.0`) | `GT-T5JNTPMZ` -> `G-5SSGH8LG5W` | `<!-- No tracking code set -->` | **NO (Single Tag)** |
| `https://ipobulletin.com/open-ipos/` | `200 OK` | `id="google_gtagjs-js"` (Site Kit `1.189.0`) | `GT-T5JNTPMZ` -> `G-5SSGH8LG5W` | `<!-- No tracking code set -->` | **NO (Single Tag)** |
| `https://ipobulletin.com/listed-ipos/` | `200 OK` | `id="google_gtagjs-js"` (Site Kit `1.189.0`) | `GT-T5JNTPMZ` -> `G-5SSGH8LG5W` | `<!-- No tracking code set -->` | **NO (Single Tag)** |

- **Confirmation**: Site Kit by Google (`1.189.0`) is the **sole** active Google Analytics tag (`GT-T5JNTPMZ` routing to GA4 `G-5SSGH8LG5W`). Theme `v3.9.2` (`inc/analytics.php`) has NOT been modified, and theme `v3.7.4` was discarded per owner instruction.

---

## 2. 7-Day vs Previous 7-Day Traffic Drop Root Causes & Fixes Applied

1. **Retired Post Soft-404 Equity Recovery (Fixed Live + PR #72)**:
   - Upgraded 8 retired high-intent posts (`#5040`, `#5028`, `#4946`, `#4944`, `#4915`, `#4736`, `#4688`, `#4639`) from generic homepage `/` 301 targets to their specific topical hubs (`/gmp-updates/`, `/check-allotment/`, `/open-ipos/`).
2. **Crawl Budget & Sitemap De-bloat (PR #72)**:
   - Excluded all 64 `noindex` pages and 60 retired 301 posts from both WP Core and AIOSEO XML sitemaps in `ipob-hubs 1.3.1`.
3. **Cannibalization & Internal Hub Linking (Merged in PR #71)**:
   - Lowered `DAILY_POST_CAP` from `15` to `10`, enforced 48h + `MACRO_CLUSTERS` dedup, and added 2–3 contextual internal hub links per generated article.
