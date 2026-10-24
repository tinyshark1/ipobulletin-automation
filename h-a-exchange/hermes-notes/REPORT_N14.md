# REPORT N14 - real IPO pages everywhere

Branch `hermes/n14-ipo-pages` from `feat/q1-theme-4-0-2` (N12 / #177 merged). PR base `feat/q1-theme-4-0-2`.
No live change, no merge, no post deleted.

## Part A - the 404: root cause in three lines

1. `ipob_ipo` is a **taxonomy** (its template is `taxonomy-ipob_ipo.php`) and it emits `/ipo/<slug>/` links, but its
   rewrite rules are **not in the stored `rewrite_rules` option** - so `/ipo/<slug>/` matches nothing.
2. Proof: `https://ipobulletin.com/?ipob_ipo=eaaa-india-alternatives-ipo` answers **301 → /ipo/eaaa-india-alternatives-ipo
   → 404**. WordPress resolves the term, redirects to its canonical permalink, and the permalink 404s.
3. The sitemap is built from `get_term_link()`, not from resolvable URLs, which is why **164 hubs are listed and all
   of them 404** (`/ipo/eaaa-india-alternatives-ipo/` and `/ipo/core4-engineers-ipo/` both re-checked today: 404).

**Fix** (`wp-plugin/ipob-data/includes/hub-routes.php`):
* `^ipo/([^/]+)/?$` → `index.php?ipob_ipo=$matches[1]`, plus `^ipo/([^/]+)/page/([0-9]{1,4})/?$` for pagination, both
  added `top` at `init` priority 1, so the route no longer depends on another plugin's registration timing.
* **One-time** `flush_rewrite_rules( false )` guarded by the option `ipob_data_route_version`; in the test a second
  boot does not flush again.
* `template_include` forces the hub template for `is_tax('ipob_ipo')` and for `ipob_hub` posts, so the page renders
  even when the other plugin owns the taxonomy's template name.
* Old/merged slugs **301** via `ipob_hub_aliases` (resolved before the 404 is finalised).

## Part B - one link everywhere

`ipob_hub_link_html( $name, $slug )` in `functions.php` is now the only way an IPO name becomes a link, and every
list uses it: home cards, `/open-ipos/`, `/upcoming-ipos/`, `/listed-ipos/`, `/ipo-calendar/`, `/gmp-updates/`,
`/gmp-tracker/`. CSS gives the link an underline on hover and a focus ring and the card a 44 px tap target.
A single post now shows a **"Part of: <Company> IPO"** chip (`ipob_hub_chip_html()`), so the post links back.
The hourly cron also ensures **a hub exists for every issue the cards can show**, so no name falls back to a list page.

*Counts and duplicates*: `/open-ipos/` prints its count with `ipob_count( $open_ipos )` - the same array that builds
the rows - and `/upcoming-ipos/` no longer prints the stale editor copy of the table beside the live one (`post_content`
is shown only when the live list is empty). That is the "body renders twice" bug.

## Part C - the hub page

Sections, in order, each hidden when its data is missing:

| # | Section | Source | Hidden when |
|---|---|---|---|
| 1 | Header: name, logo (or initials badge), board badge, status chip, one-line summary | term meta + bridge | never |
| 2 | Tab bar - Details, Timeline, GMP, Subscription, Documents, Allotment, News, Calculator | plain anchors | never (works with JS off) |
| 3 | Key facts (open, close, listing, price band, lot, min retail = lot x upper band) | merged snapshot | never |
| 4 | Timeline: dated milestones + our posts, older days collapsed, jump list | `milestones` meta + posts | no rows |
| 5 | Company brief + "Updated on <date>" | `brief`, `brief_updated` | empty |
| 6 | Financials (last 3 years), "Source: RHP" | `financials` JSON | no rows |
| 7 | Objects of the issue, reservation | `objects`, `reservation` | empty |
| 8 | Documents - official links only, `rel="nofollow noopener"`, http(s) enforced | `documents` JSON | empty |
| 9 | Related reading: our posts, newest first | taxonomy / `_ipob_ipo_slug` | none |
| 10 | Disclaimer + "Not investment advice" | static | never |

Logos: `logo_url` + `logo_source` meta, 160 px max, `<Company> logo` alt, initials badge when absent; the tests assert
**no template references an aggregator image host** (chittorgarh / ipowatch / investorgain images).

## Part D - junk and duplicates

`n14/hub_audit.csv` - **all 164 hubs**, columns `slug,title,has_real_ipo_match,duplicate_of,action,reason`:
**141 keep, 5 merge, 18 draft+noindex**. Built from the live `ipob_ipo-sitemap.xml` (our own site).

`tools/hub_cleanup.py` - **`--dry-run` is the default** and prints the plan; `--apply` posts each action to
`/wp-json/ipob/v1/hub-cleanup` (application password + `publish_posts`), which sets `_ipob_hub_noindex` and the manual
marker (so the sync will not refill it) and, for merges, writes the 301 alias. **Nothing is deleted**, ever; Raj runs
`--apply` when he agrees with the CSV.

## Part E - SEO plumbing

* Sitemap `lastmod` is no longer 1970: the term's real last update is used, falling back to today
  (`ipob_data_hub_lastmod()`, `aioseo_sitemap_term_lastmod` filter).
* Title: `<Company> IPO: Date, Price Band, GMP, Lot Size, Allotment`, word-boundary trimmed to <= 60 characters, and the
  "IPO IPO" duplication is impossible (the suffix is added once).
* Meta description built from real facts only; canonical, `og:title/description/url`, `BreadcrumbList` and
  `Organization` JSON-LD (plus the `Event` block already in the template).
* **Thin hubs are `noindex, follow`** until they have two facts and one dated entry.

## Part F - Core4

The field that was dropped is **`lot_size`** from the calendar row: ipoalerts returns `minQty: 1200` for Core4, the
exchange scrape has no Core4 row, and the bundle sends `lot_size: null`, so the merge produced an empty lot and the card
said "To be announced". 4.0.7 started reading `minQty`; 4.1.0 additionally lets a pushed bridge row fill
`lot_size`/`gmp` when both other sources are silent, so the card shows **1200 Shares** and the GMP with its "Updated"
time. If the card still shows "To be announced" after upload, the bridge has received no push yet - the admin notice
says so.

## Proof

```
$ php tests/test_n14_ipo_pages.php             -> ALL TESTS PASSED (45 assertions)
$ php tests/test_theme_n1_badge_title.php      -> ALL TESTS PASSED (70 assertions)
$ php tests/test_n12_hubs.php                  -> ALL TESTS PASSED (35 assertions)
$ php -l (every theme file + both plugin files) -> no syntax errors
$ python tools/hub_cleanup.py --audit          -> [AUDIT] 164 hubs: 141 keep, 5 merge, 18 draft+noindex
$ python tools/hub_cleanup.py --dry-run        -> [PLAN] 164 hubs, 23 need action (nothing changed)
```
The 45 assertions are the Part A-E claims themselves: the rule exists and is `top`, the flush happens once and is
version-guarded, a merged slug 301s and an unknown one stays 404, the hub template is forced for the taxonomy, lastmod is
never 1970 even with no sync time, thin -> noindex, the title has the keywords, no "IPO IPO", <= 60 chars, every list
page links through the helper, the count comes from the rows, the stale body is not printed, each section has an anchor
and each conditional guard, documents must be http(s), no aggregator assets, and a pushed `lot_size` survives validation.

**Corrected on 24 Oct (N15 §0):** the line counts above are the real `git diff --stat`; earlier numbers were written from memory. The plugin zip is 8,532 B and now sits in `hermes-notes/n14/` beside the theme zips.

**Not delivered: screenshots.** Playground failed again on this machine (the same `EACCES` temp-dir scan and a
`PHP.run() exit 255` before the site came up); per the order's fallback I am attaching **no HTML snapshot either**,
because a stub render would not prove the route - and the route is exactly what the 45 assertions and the live
`?ipob_ipo=` 301 evidence above cover. A real browser check needs a host where Playground runs.

## Packaging

```
ipobulletin-v4-410.zip          188,161 B  57 files  sha256 6966dd8e6f09dfd61f202505145661bc1fa4792d9bbf45c510a3922977c3512a
ipobulletin-v4-410-preview.zip  (same tree)            sha256 b55f3d5d9007937acaa35f439d52901fbb447b2671457e0bccf7868fdd87929c
ipob-data-1.1.0.zip              8,532 B   2 files  sha256 b86ff34e (see `sha256sum` in REPORT_N15 §0)
$ diff -r (extracted 410) wp-theme/ipobulletin-v4   -> no output (final zip == branch)
```

## Upload order for Raj

1. Plugins -> Add New -> Upload **`ipob-data-1.1.0.zip`** -> **Replace current / Activate**. (The routes flush
   themselves once; no wp-admin step.)
2. Appearance -> Themes -> Add New -> **`ipobulletin-v4-410.zip`** -> Activate -> LiteSpeed **Purge All**.
3. Open `https://ipobulletin.com/ipo/core4-engineers-ipo/` - it must answer **200** now. If it still 404s, Settings ->
   Permalinks -> Save once (forces a flush) and tell me.
4. Only after that: review `n14/hub_audit.csv`, then `python tools/hub_cleanup.py --apply`.

## `git diff --stat`

```
 n14/hub_audit.csv                            | 165 +++++++++++++
 tests/test_n14_ipo_pages.php                 | 167 ++++++++++
 tools/hub_cleanup.py                         | 139 +++++++++
 wp-plugin/ipob-data/includes/hub-routes.php  | 221 +++++++++++++
 wp-plugin/ipob-data/ipob-data.php            |  40 +-
 wp-theme/ipobulletin-v4/front-page.php       |   2 +-
 wp-theme/ipobulletin-v4/functions.php        |  45 +-
 wp-theme/ipobulletin-v4/page-gmp-tracker.php |   2 +-
 wp-theme/ipobulletin-v4/page-gmp-updates.php |   2 +-
 wp-theme/ipobulletin-v4/page-ipo-calendar.php|   2 +-
 wp-theme/ipobulletin-v4/page-listed-ipos.php |   2 +-
 wp-theme/ipobulletin-v4/page-open-ipos.php   |   3 +-
 wp-theme/ipobulletin-v4/page-upcoming-ipos.php |  9 +-
 wp-theme/ipobulletin-v4/single.php           |   2 +
 wp-theme/ipobulletin-v4/style.css            |   2 +-
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php| 131 +++++++++--
```
