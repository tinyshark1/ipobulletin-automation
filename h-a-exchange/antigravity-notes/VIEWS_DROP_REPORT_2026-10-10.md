# P0-B Views Drop & SEO Investigation Report (7 Days vs. Previous 7 Days)

**Date**: 2026-10-10  
**Author**: Antigravity (Builder)  
**Comparison Windows**:
- **Current 7 Days**: 2026-10-03 to 2026-10-09
- **Previous 7 Days**: 2026-09-26 to 2026-10-02

---

## 1. Executive Summary: Why Views Dropped Week-over-Week

Our cross-check of WordPress REST publication history, `data/retire_log.jsonl`, `sitemap.xml` child sitemaps, and live page headers identified **three concrete causes** for the 7-day vs. previous 7-day traffic decline:

| Factor | Previous 7 Days (Sep 26 – Oct 2) | Current 7 Days (Oct 3 – Oct 9) | Impact on Views & Impressions |
| :--- | :--- | :--- | :--- |
| **1. Raw Published Volume (Hourly Governor)** | **254 posts** (including unthrottled bursts of 70 posts on Sep 26 and 89 on Sep 29) | **100 published posts** (+ 3 held as drafts; 10–18/day under 1/hr pace) | **-60.6% raw post volume** reduced immediate Google Discover / Freshness impressions while shifting toward higher quality. |
| **2. Retired High-Traffic Posts Redirected to Generic `/ipo/`** | 81 listed-company IPO posts were live and receiving long-tail search clicks | On Oct 9, **81 posts were retired to `draft`**; **71 of 81 (87.7%)** redirected to generic `/ipo/` instead of specific `/stock/<symbol>/` or `/ipo/<slug>/` hubs | High-search queries (`Swiggy`, `Waaree Energies`, `NTPC Green`, `Afcons`, `Hyundai Motor India`, `HDB Financial`, `Hexaware`, `NSDL`, `Ather Energy`, `Vishal Mega Mart`, `Mobikwik`) lost dedicated landing pages. |
| **3. Sitemap `noindex` Mismatch & 301 URLs in Sitemaps** | Hub pages created across 171 IPO terms and 175 Stock terms | **53 IPO hubs** (`count=1`, no API dates) and **82 Stock hubs** (`count=1`) are marked `noindex, follow` by `ipob-hubs` while still listed in AIOSEO XML sitemaps; 5 page/category sitemap URLs return `301` | Google Search Console flags `Submitted URL marked 'noindex'` and de-prioritizes hub crawl/indexation. |

---

## 2. Daily Publication Comparison (Sep 26 – Oct 9)

### Previous 7-Day Window (Sep 26 – Oct 2): **254 Published Posts**
- `2026-09-26`: **70 published**
- `2026-09-27`: **17 published**
- `2026-09-28`: **13 published**
- `2026-09-29`: **89 published**
- `2026-09-30`: **21 published**
- `2026-10-01`: **19 published**
- `2026-10-02`: **25 published**

### Current 7-Day Window (Oct 3 – Oct 9): **100 Published Posts (+ 3 Drafts)**
- `2026-10-03`: **17 published**
- `2026-10-04`: **11 published**
- `2026-10-05`: **12 published**
- `2026-10-06`: **18 published**
- `2026-10-07`: **15 published**
- `2026-10-08`: **17 published** (+ 1 held as draft)
- `2026-10-09`: **10 published** (+ 2 held as drafts)

---

## 3. Audit of the 81 Retired Posts (`data/retire_log.jsonl`)

On 2026-10-09 (`10:25:38+05:30`), 81 posts were retired via `tools/retire_posts.py --execute`:
- **10 posts** resolved to a specific stock hub (`/stock/bajajhfl/`, `/stock/premierene/`, `/stock/wcil/`, `/stock/krn/`, `/stock/ceigall/`, `/stock/firstcry/`, `/stock/uniecom/`, `/stock/galaprec/`).
- **71 posts** fell back to generic `to: "/ipo/"` because `ipob_hubs_retire_target($symbol, $to)` only checks `get_term_by('slug', $slug, 'ipob_stock')` and does not check:
  1. `ipob_stock` terms whose `nse_symbol` term meta matches `$symbol` (when the term slug differs from the ticker), or
  2. Matching `ipob_ipo` hubs (`/ipo/<company>-ipo/`) or kept canonical articles on the same company when no stock hub exists yet.

### High-Traffic Retired Posts Currently Redirecting to Generic `/ipo/`
- **HDB Financial Services** (`#892`, `#3084`, `#3193`, `#4872`) -> should 301 to `/ipo/hdb-financial-services-ipo/` or `/stock/hdbfs/`
- **Hexaware Technologies** (`#896`, `#3087`, `#3314`, `#4878`) -> should 301 to `/ipo/hexaware-technologies-ipo/` or `/stock/hext/`
- **NSDL (National Securities Depository)** (`#1011`, `#3109`, `#3200`, `#4882`) -> should 301 to `/ipo/nsdl-ipo/` or `/stock/nsdl/`
- **Swiggy** (`#741`, `#3092`, `#3188`, `#4736`, `#4845`) -> should 301 to `/stock/swiggy/` or `/ipo/swiggy-ipo/`
- **Waaree Energies** (`#744`, `#3182`, `#4839`) -> should 301 to `/stock/waareeener/` or `/ipo/waaree-energies-ipo/`
- **NTPC Green Energy** (`#748`, `#3096`, `#3185`, `#4750`, `#4851`) -> should 301 to `/stock/ntpcgreen/` or `/ipo/ntpc-green-energy-ipo/`
- **Hyundai Motor India** (`#760`, `#3100`, `#4756`, `#4848`) -> should 301 to `/stock/hyundai/` or `/ipo/hyundai-motor-india-ipo/`
- **Afcons Infrastructure** (`#764`, `#3196`, `#4842`) -> should 301 to `/stock/afcons/` or `/ipo/afcons-infrastructure-ipo/`
- **Ather Energy** (`#4727`, `#4875`, `#5064`) -> should 301 to `/stock/atherenerg/` or `/ipo/ather-energy-ipo/`
- **Vishal Mega Mart** (`#785`, `#4857`), **Mobikwik** (`#792`, `#4860`), **ACME Solar** (`#774`, `#4854`), **Enviro Infra** (`#795`), **Zinka Logistics / BlackBuck** (`#788`), **Niva Bupa** (`#781`), **Sagility India** (`#778`) -> should 301 to their specific `/stock/<symbol>/` or `/ipo/<slug>/` hub.

---

## 4. Sitemap & `noindex` Audit Findings

1. **`ipob_ipo-sitemap.xml` (140 URLs)** and **`ipob_stock-sitemap.xml` (132 URLs)**:
   - `ipob-hubs` (`includes/seo.php` lines 32–40) outputs `<meta name="robots" content="noindex, follow" />` whenever a hub has `< 2` posts (and for IPOs, no confirmed API dates).
   - However, AIOSEO includes every non-empty term (`count >= 1`) in `ipob_ipo-sitemap.xml` and `ipob_stock-sitemap.xml`.
   - Currently **53 `ipob_ipo` terms** and **82 `ipob_stock` terms** have `count == 1`, causing Google Search Console to flag `noindex` URLs submitted in sitemaps.
2. **301 Redirects Inside Sitemaps**:
   - `page-sitemap.xml` contains 4 pages that return HTTP `301`:
     - `/financial-results/` -> `/category/financial-results/`
     - `/global-indices/` -> `/indian-indices/`
     - `/cryptocurrencies/` -> `/`
     - `/listing-performance/` -> `/listed-ipos/`
   - `category-sitemap.xml` contains `/category/gmp-update/` -> `301` to `/category/gmp-updates/`.
3. **Homepage H1 & Duplicate JSON-LD Schema**:
   - Homepage `<h1>` is currently `Every IPO move, tracked the moment it happens.` (missing primary SEO keywords).
   - Homepage `<head>` outputs two separate `WebSite` + `Organization` JSON-LD `@graph` blocks (one from the theme and one from AIOSEO, which also outputs a spurious `Home -> Market Analysis` `BreadcrumbList` on the front page).

---

## 5. Analytics & Email Pipeline Health Verification

1. **GA4 / Site Kit Tracking**:
   - Inspected live HTML on `https://ipobulletin.com/`: `google_gtagjs-js` loads `https://www.googletagmanager.com/gtag/js?id=GT-T5JNTPMZ` (Site Kit) **exactly once**.
   - Confirmed **zero** duplicate `gtag` snippets exist on the live site, and `inc/analytics.php` / theme `v3.7.4` were not shipped.
2. **Email Pipeline (`ipob-mail 1.9.0`)**:
   - `/wp-json/ipob/v1/mail-*` routes are live and healthy.
   - `EMAIL_MODE` in `.github/workflows/publish.yml` is set to `digest` (Morning Brief only, no per-post email spam).
