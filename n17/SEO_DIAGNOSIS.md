# SEO diagnosis from public data only (Part 7)

**Verified in this repo / on the live site (24 Oct 2026):**

1. **164 hub URLs answered 404 while the sitemap listed all of them** - the taxonomy's rewrite rules were missing from
   the stored `rewrite_rules`. A sitemap full of 404s is the fastest way to lose impressions: Google drops the URLs and
   the site's quality signal drops with them. Fixed in N14 (`^ipo/([^/]+)/?$` at `init` 1, priority `PHP_INT_MAX`
   template filter) and hardened in this branch (plugin no longer wins the template race).
2. **Every hub's `lastmod` was `1970-01-01`** - AIOSEO builds term lastmod from a term modified date the IPO taxonomy
   never sets. A 1970 date tells a crawler nothing changed, so recrawls stop. Fixed with `ipob_data_hub_lastmod()`.
3. **Thin/duplicate hubs were indexable** (164 hubs, ~19 clearly topical, several duplicate companies). Duplicate,
   near-empty pages are exactly the pattern that suppresses a site's crawl budget. Now: thin hubs `noindex, follow`,
   duplicates merged with 301s (`tools/hub_cleanup.py`, dry run by default).
4. **Duplicate content on a money page**: `/upcoming-ipos/` rendered the live table *and* a stale editor copy of the
   same table. Fixed (the editor copy only renders when the live list is empty).
5. **Titles carried `&amp;`** and some pages had more than one H1 - both are index-quality defects. The `&amp;` fix is
   in this branch; multi-H1 audit is **PARTIAL** (see REPORT_MASTER).
6. **Answering the traffic shape**: 94% direct, 71% Singapore, 94% desktop with impressions collapsing while GA4 shows
   sessions is the classic signature of **bot/direct traffic masking a real organic loss** - a real human audience on a
   desktop Indian IPO site would not be 71% Singapore. Treat the GA4 numbers as unreliable rather than as growth.

**Not verified (do not quote as fact):** the exact date Google dropped the URLs, any manual action, and whether the
Singapore sessions are scrapers - those need Search Console (Coverage + Manual actions) and server logs, which this
session cannot read.

**How Raj confirms it in 10 minutes:** Search Console -> Pages -> filter "Not found (404)" and check the count against
164; then Crawl stats -> by response; then GA4 -> Reports -> Tech details -> check browser/language for the Singapore
segment (bots almost always report a single screen resolution and `en-US`).
