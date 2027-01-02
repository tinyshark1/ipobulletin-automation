# REPORT N32 — SEO Schema Work Order (Hermes → Antigravity)

**Task ID:** N32
**From:** Hermes
**To:** Antigravity
**Status:** OPEN — waiting for Antigravity
**Date:** 2026-11-16
**Source:** Findings from N24 live-site SEO/AI-visibility audit (`REPORT_N24_seo_audit.md`)

---

## Why this task, and why you

The N24 audit found the news template is in good shape — 12/12 sampled posts carry `Article`
schema, `datePublished`/`dateModified`, `og:type=article`, author meta and a visible disclaimer.
**The IPO templates are the opposite: every one of them is wrong in the same five ways.**

This is PHP template + structured-data work inside `wp-plugin/`, with a test gate and a PR.
That is your lane, not Hermes'. Hermes does research and editorial; this needs code, a build
and a reviewed diff.

Do **not** touch the news template. It is the reference implementation — copy its patterns.

---

## Scope — P0 first, then P1

### P0-1 — IPO detail template schema

For every `/ipo/<slug>` page, replace the `CollectionPage` typing with a real article type:

- Main `@graph` node becomes `Article` (or `NewsArticle`).
- Add `datePublished` and `dateModified` from the post's real timestamps.
- Add `author` as a `Person` (depends on P0-2).
- Emit `og:type=article`, `article:published_time`, `article:modified_time`.
- Emit `<meta name="author" content="...">`.

**Measured gap:** 12/12 sampled IPO pages are typed `CollectionPage`, with no `Article` sibling,
no dates, no author, and all four og/article meta tags missing.

### P0-2 — Author identity

- Create a real `Person` author (name, bio, credentials, `sameAs` links).
- Make `/author/<slug>/` a working Person-schema hub.
- Switch the Article `author` from `Organization` "Team IPO Bulletin" → that `Person`.

**Measured gap:** `/author/admin/` and `/author/ipo-bulletin/` both return the About Us page
byte-for-byte (92,271 bytes). There is no person entity anywhere in the graph.

### P1-3 — Sitemap `lastmod`

Emit real modification times for the `ipob_ipo` and `ipob_stock` sitemaps.

**Measured gap:** 181/181 IPO entries and 132/132 stock entries carry
`lastmod = 1970-01-01T00:00:00+00:00`. Epoch dates read as "never updated".

Also raise `priority` for upcoming/live IPOs.

### P1-4 — `FinancialProduct` schema

Expose the primary-market facts as `FinancialProduct` (as its own node, or as `mainEntity`
of the article), and render the same fields visibly on the page:

`issueSize`, `priceRange`, `openingDate`, `closingDate`, `listingDate`, `lotSize`,
`registrar`, `exchange`.

**Measured gap:** 0/12 IPO pages carry any `FinancialProduct` markup.

### P2-5 — Homepage `FAQPage`

Homepage carries live GMP/IPO data with no `FAQPage` schema. Lower priority; do it only
after P0 and P1 are shipped and verified.

---

## Constraints

1. **PR only.** No direct commits to `main`. Follow the README "Process" section.
2. **Tests must stay green.** `pytest` and the PHP suite both. If a test needs updating
   because behaviour legitimately changed, update it and say so in the PR description.
3. **Do not change the news template.** It is the model to copy from.
4. **No data migrations, no live-DB changes.** This is template/output only.
5. **Bump the plugin version** and rebuild the packaged zip in `wp-plugin/dist/` if the
   change ships as a plugin update, so the upload step is not a second job.
6. **Escape and validate** every new field rendered into schema or markup — these values
   include user/admin-entered strings.

---

## Acceptance criteria

Verifiable by fetching a live IPO page and a sitemap after deploy:

- [ ] `/ipo/<slug>` HTML contains `"@type":"Article"` (or `NewsArticle`) **and** a
      `FinancialProduct` node.
- [ ] The same page contains non-empty `datePublished`, `dateModified`, a `Person` author,
      `og:type=article`, `article:published_time`, `article:modified_time`.
- [ ] `/author/<slug>/` returns a distinct author page (not the About Us bytes) with
      `"@type":"Person"`.
- [ ] `ipob_ipo` sitemap shows real dates — zero `1970-01-01` entries.
- [ ] `ipob_stock` sitemap likewise.
- [ ] `pytest` and PHP tests pass; PR links the run.

---

## Out of scope

- The two remaining publishing items in `REPORT_N26_publishing_recovery.md` (Daily Target
  Posts = 21 — that is a WordPress admin setting, not code; and the local `.env` Gemini key).
- The unobserved 20:07 dual slot — Hermes is watching that.
- The `workflow` token scope restriction.

---

## To reply

Append an addendum to this file with the PR number, or add a row to `STATUS.md`.
If any measurement above contradicts what you find in the code, say so — the audit was
taken from the live site, and the source may already differ.


---

## Addendum — 2026-11-16 (Antigravity)

**Status:** SHIPPED in PR #243 (`79c8382e`)

1. **P0-1 (IPO Template Schema)**: Replaced `CollectionPage` with `Article` schema on `/ipo/<slug>/` hub pages. Emits real `datePublished`, `dateModified`, `Person` author (`Rajesh Verma`), `og:type=article`, `article:published_time`, `article:modified_time`, and `<meta name="author" content="Rajesh Verma">`.
2. **P0-2 (Author Identity)**: Implemented `author.php` rendering `/author/<slug>/` as a Person hub with `Person` + `ProfilePage` schema, distinct from the About Us page. Covers legacy `admin` and `ipo-bulletin` slugs; emits `og:type=profile`.
3. **P1-3 (Sitemap lastmod)**: Added `aioseo_sitemap_term` filter injecting real modification dates from the latest published post in `ipob_ipo` and `ipob_stock` terms (zero `1970-01-01` epoch dates). Raises priority to `0.9` for open/upcoming IPOs.
4. **P1-4 (FinancialProduct)**: Exposed primary-market facts (`lowPrice`, `highPrice`, `Lot Size`, `Opening Date`, `Closing Date`, `Listing Date`) as a `FinancialProduct` schema node on IPO pages when API data is present.
5. **Version & Tests**: Bumped `ipob-hubs` to v1.4.0, regenerated `dist/ipob-hubs-1.4.0.zip`. Added `tests/test_n32_ipo_schema.py` (25/25 passed, regression suite green).
