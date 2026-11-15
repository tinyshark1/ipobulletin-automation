# REPORT — N24: ipobulletin.com SEO + AI-Visibility Audit

**Task:** N24 (thorough audit of ipobulletin.com)
**Date:** 15 Nov 2026, 14:22–14:55 IST
**Auditor:** Hermes
**Method:** Live-HTTP crawl of the production domain (not localhost, not staging).
1,942 unique URLs extracted from `sitemap.xml`; 12 IPO-detail pages + 12 news posts
sampled for schema/meta; 30 most-recent posts checked for disclaimer coverage;
sitemap index + robots.txt + llms.txt parsed directly. All counts below were produced
by counting commands against the fetched artifacts, not estimated.

---

## 1. WHAT'S ALREADY GOOD (do not lose these)

- **llms.txt and llms-full.txt are LIVE and correct.** `llms.txt` returns 5,062 bytes and
  `llms-full.txt` 8,626 bytes, both `Content-Type: text/markdown; charset=utf-8`, both
  starting with real markdown (`# IPO Bulletin …`). The previously-reported
  HTML/404 problem is fixed in production. Verified 2026-11-15.
- **Sitemap index is valid.** `sitemap.xml` → 10 child sitemaps, **1,942 unique URLs**:
  1,512 posts, 181 IPO-detail pages, 132 stock pages, 28 pages, 68 IPO terms,
  10 categories, 9 index pages. Dynamically generated (AIOSEO v5.0.4), fresh timestamp.
- **robots.txt clean** — allows crawling, disallows only `/wp-admin/`, points to
  `sitemap.xml` and `sitemap.rss`.
- **Homepage metadata is strong** — unique title (“IPO GMP Today, Upcoming IPOs &
  Allotment | IPO Bulletin”), specific meta description, full OG block
  (locale, site_name, type, title, description, url, image), schema =
  `WebSite` + `Organization` + `CollectionPage`.
- **Trust infrastructure is genuinely strong** — about-us, editorial-policy,
  corrections-policy, disclaimer, risk-disclosure, privacy-policy,
  terms-and-conditions, content-license, comment-policy, refund-and-cancellation-policy.
- **Utility/product surface is strong** — ipo-calendar, gmp-tracker, subscription-tracker,
  listed-ipos, upcoming-ipos, open-ipos, recently-closed-ipos, check-allotment,
  financial-results, market-pulse, listing-performance, indian-indices, global-indices,
  cryptocurrencies.
- **Heading hygiene is clean** — exactly **1 H1** on every page tested (homepage,
  gmp-tracker, ipo-calendar, article). No duplicate-H1 problem.
- **Canonicals correct** on every page tested.
- **News template is the good model** — 12/12 sampled posts carry `Article` schema,
  `datePublished` + `dateModified`, `og:type=article`, author meta, and a visible
  byline row.
- **Disclaimer coverage high** — 28/30 most-recent posts and 12/12 IPO pages show the
  visible disclaimer (“Informational content only, not investment advice…”).

---

## 2. WHERE WE'RE LAGGING

1. **IPO detail pages are schema-typed as `CollectionPage`** (12/12 sampled). The main
   `@graph` node for `/ipo/<slug>` is `CollectionPage` with no `Article`/`NewsArticle`
   sibling, **no `datePublished`/`dateModified`**, no author. They also lack
   `og:type`, `article:*_time`, and `<meta name="author">` (12/12 missing all four).
   → Google and AI engines read our highest-value page as an *archive*, not an article.

2. **No `FinancialProduct` schema anywhere** (0/12 IPO pages). Missing
   `issueSize`, `priceRange`/`offerPrice`, `openingDate`, `closingDate`, `listingDate`,
   lot size, registrar, exchange. IPO facts are prose-only — nothing structured to cite.

3. **Author is `Organization` "Team IPO Bulletin"**, not a `Person` (news schema), and
   absent entirely on IPO pages. This is the #1 YMYL E-E-A-T failure for financial content.

4. **Author pages don't exist.** `/author/admin/` and `/author/ipo-bulletin/` both render
   the About Us page (identical 92,271-byte response). There is no Person-schema trust
   hub and no bio/credentials page.

5. **IPO + Stock sitemap `lastmod` = `1970-01-01T00:00:00+00:00`** — 181/181 IPO entries
   and 132/132 stock entries. Epoch dates tell crawlers “never updated”; priority is
   hardcoded 0.3 (lowest).

6. **Homepage has no `FAQPage` schema** (0 hits). A homepage carrying live GMP/IPO data is
   a prime FAQ rich-result target.

7. **No `Person` schema anywhere** on homepage or about-us (0 hits). The team appears only
   as labels (“Research Desk”, “Team IPO Bulletin”), no named/credentialed analyst.

8. **`/editorial-policy` meta description is auto-generated** from the first paragraph
   (“Last updated: 18 October 2026 IPO Bulletin editorial team What We Do…”) and its title
   is a bare “Editorial Policy - IPO Bulletin”. Same pattern likely on other policy pages.

9. **2/30 most-recent posts lack the visible disclaimer** (stock-analysis news pages).

10. **robots.txt has no explicit AI-crawler section** (GPTBot, ClaudeBot, PerplexityBot,
    Google-Extended). Not blocked — but no allow/pointer lines either. Cheap win.

---

## 3. FIX LIST (priority order)

- **P0 — IPO template schema.** Type `/ipo/<slug>` as `Article` + `FinancialProduct`
  (or `NewsArticle` with `mainEntity` = `FinancialProduct`); add `datePublished` /
  `dateModified`, `author` (Person), `og:type=article`, `article:*_time`, meta author.
  Single highest-impact change on the site.
- **P0 — Author identity.** Create a real `Person` author (bio + credentials), make
  `/author/<slug>/` a Person-schema hub, switch Article `author` from Organization →
  Person, add `reviewedBy` where a real review happens.
- **P1 — Sitemap lastmod.** Emit real `lastmod` for `ipob_ipo` and `ipob_stock`
  (content modify time, not epoch); raise priority for live/upcoming IPOs.
- **P1 — FinancialProduct data.** Expose issueSize, priceRange, openingDate, closingDate,
  listingDate, lotSize, registrar, exchange in schema **and** visibly on the page.
- **P2 — Homepage `FAQPage` schema.**
- **P2 — Per-page meta descriptions** for policy pages (editorial-policy, disclaimer, …).
- **P2 — Sweep remaining posts** for the visible disclaimer (currently ~7% missing).
- **P3 — robots.txt AI-crawler allow section.**

---

## 4. WHAT NOT TO CHANGE

- llms.txt / llms-full.txt routing and content-type (working).
- Sitemap index structure, robots.txt sitemap pointers.
- The trust-page and utility-page set.
- Homepage meta/OG block.
- 1-H1 discipline and canonical tags.
- News post metadata — it is the model the IPO template should copy.

---

## 5. WHAT I NEED FROM THE TEAM (Antigravity)

1. Which template renders `/ipo/<slug>` (e.g. `single-ipob_ipo.php`) and whether a
   `FinancialProduct` block already exists in the theme but isn't being output.
2. Are author IDs real WP users or a placeholder ("Team IPO Bulletin")? If placeholder,
   who is the named author/credential to publish under?
3. Why does the `ipob_ipo` CPT lack `post_modified` (hence epoch lastmod in the sitemap)?

---

## 6. ARTIFACTS

Raw fetched files, extraction lists and count commands were run under
`$TMPDIR/ipoaudit/` (working scratch). URL inventory: `all_urls.txt` (1,942 lines).
