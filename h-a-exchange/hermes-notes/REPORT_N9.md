# REPORT N9 - theme 4.0.6 go-live package

Branch `hermes/n9-theme-406`, from `feat/q1-theme-4-0-2` (which already carried `Version: 4.0.6` from PR #164).
Nothing here touches the live site, WordPress, plugins or `main`; Raj uploads the zips himself.

## 1. PR #165 applied (3 of its 4 files; style.css was already 4.0.6)

`git apply` of PR #165's diff over the merged base:

| File | What arrived |
|---|---|
| `wp-theme/ipobulletin-v4/functions.php` | `ipob_get_primary_category()` (AIOSEO primary term -> Yoast -> first category, skipping Uncategorized), `ipob_empty_search_title()`, `ipob_search_query_limit()` |
| `wp-theme/ipobulletin-v4/front-page.php` | card badge from the primary category, hero pill, empty-search title |
| `tests/test_theme_n1_badge_title.php` | 14 assertions, incl. the 4 AIOSEO subprocess modes |
| `style.css` | **skipped**: the base is already `Version: 4.0.6` |

The hero hunk did not apply as-is (PR #164 had already changed that block), so the hero rule lives in one new helper
instead - see §2.

## 2. Template cleanup

**Files changed:** `functions.php`, `front-page.php`, `archive.php`, `search.php`, `header.php`, `style.css`.
(`single.php` has no related-posts block and no category badge, so it needed nothing; `page-*.php` labels such as
"Live Grey Market Intelligence" are page headings, not post badges, and were left alone.)

**(a) Vendor wording removed.** `Data: NSE/BSE` and `Source: Yahoo Finance via IPO Bulletin API` are gone from the
homepage trust row, the market widget, the ticker and every ticker tooltip (`inc/live-indices.php` fallbacks too).
The only source line left reads **"Market data via IPO Bulletin"**.

**(b) One badge helper.** `ipob_primary_category_badge( $post_id, $class, $fallback )` in `functions.php` emits
`<a class="badge-teal" href="...">Category</a>` and nothing else. Used by:
* `front-page.php` - the feed cards (was a hard-coded "Market Analysis") and the hero, via `ipob_hero_badge()`,
  which keeps PR #165's rule: "Top Market Story" unless the post is filed under **IPO Guides**;
* `archive.php` and `search.php` - the date badge became the category badge, with the date beside it
  (`.post-meta-date`);
* no inline `style` attributes were added anywhere (the old badge markup lost its `style="margin-bottom:8px"`).

**(c) Card wording.** Two helpers, `ipob_lot_text()` and `ipob_gmp_text()` / `ipob_gmp_updated_label()`:
an open issue with no lot size says **"To be announced"** (never "n/a"), and the GMP row reads
**"Unofficial GMP"** with **"Updated 23 Oct 2026, 6:00 PM IST"** when the feed gives a time.
Rendered proof in §4: Jio `12 Shares` + `Unofficial GMP Updated 23 Oct 2026, 6:00 PM IST 258.5`;
Paras `To be announced` + `Unofficial GMP 10.5`; Core4 `1600 Shares` + `To be announced`.

**(d) Thumbnail slot, images off.** `ipob_card_media()` reserves a 16:9 block on every card
(`.card-media`, `aria-hidden`), and only renders an image when the filter `ipob_show_card_images` returns true
(default **false**). Fixed ratio, so switching images on later cannot shift the layout.

**(e) CWV.** No external fonts, no new scripts, no inline styles; one small CSS block appended to `style.css`
(`.card-media*`, `.gmp-label`, `.gmp-updated`, `.post-meta-date`).

## 3. Tests

```
$ for f in $(git ls-files 'wp-theme/**/*.php'); do php -l "$f"; done      -> no syntax errors (46 files)
$ php -l tests/test_theme_n1_badge_title.php                              -> no syntax errors
$ php tests/test_theme_n1_badge_title.php                                 -> ALL TESTS PASSED (47 assertions)
```
The theme suite now also covers the N9 work: the badge helper (linked, primary category, empty and fallback cases),
the media slot (exists, empty by default, hidden from assistive tech, filter off), the lot wording
(`''`/`—`/`TBA` -> "To be announced", `12` -> "12 Shares", whitespace trimmed, never "n/a"), the GMP wording and its
update label, and source checks that `front-page.php`, `archive.php` and `search.php` really call the helpers and that
no vendor name survives in `front-page.php`.

## 4. Visual proof - a real WordPress render

After the first attempt failed, the WordPress Playground CLI did come up (`Ready! WordPress is running`,
PHP 8.3 / latest WordPress, six workers) and **installed `ipobulletin-v4-406-preview.zip` from the built file**, activated
it, and created eight fixture posts in four categories. The eight screenshots below are that real WordPress, taken in a
browser at 1366 px and 390 px - not a stub, not a mock:

| File | One line |
|---|---|
| `n9_wp_home_1366.png` | Ticker "Market data via IPO Bulletin"; hero pill "IPO Guides" (that post is in IPO Guides); open-issue card: board **SME**, lot **To be announced**, **Unofficial GMP -> To be announced**; no "GMP n/a", no "Sme". |
| `n9_wp_home_390.png` | The same page at 390 px: one column, cards stack, nothing clipped. |
| `n9_wp_post_1366.png` / `_390.png` | A single post: header, title, body, related content, no category badge regression. |
| `n9_wp_archive_1366.png` / `_390.png` | `/category/ipo-guides/`: every card's badge is the linked **IPO Guides** category, date beside it. |
| `n9_wp_search_1366.png` / `_390.png` | `/?s=jio`: "Search results for "jio"", same card treatment. |

The admin bar is visible because Playground auto-logs-in as admin; that is the only difference from a visitor's view.

One real defect surfaced from this render and was fixed before packaging: the data layer emitted the literal string
`GMP n/a`, which `ipob_gmp_text()` did not recognise, so an unknown GMP still read "GMP n/a". The data layer now says
`To be announced` (`inc/class-ipo-data.php`), the helper strips a leading `GMP ` and maps `n/a`/`TBA`/`—`/empty to
"To be announced", and a ninth assertion covers the legacy string. The board label was also "Sme"/"Mainboard" via
`ucfirst()`; it is now `SME`/`Mainboard` through `IPOB_Data::board_label()`.

`n9_front_markup_1366.png` / `_390.png` are the earlier stub render, kept only as a record of the first attempt.

## 5. Packaging

```
$ unzip -l ipobulletin-v4-406-preview.zip | tail -3
   458762                     57 files
$ unzip -l ipobulletin-v4-406.zip | tail -3
   458748                     57 files

$ sha256sum ipobulletin-v4-406-preview.zip ipobulletin-v4-406.zip
a863131b6f52b269d353cf9eb256e807748cf2a0e23cd249af319b7afce4b2f3  ipobulletin-v4-406-preview.zip   (179,662 bytes)
786e0c5cceee95800a30ff5b89133df5c2db2d6fc0f55122231e9185703a1891  ipobulletin-v4-406.zip           (178,288 bytes)

$ diff -r ipobulletin-v4-406/ipobulletin-v4 wp-theme/ipobulletin-v4
(no output — the final zip is byte-identical to the branch folder, style.css included)

$ diff <(sed '2s/.*/THEME NAME/' preview/ipobulletin-v4-406-preview/style.css) <(sed '2s/.*/THEME NAME/' wp-theme/ipobulletin-v4/style.css)
(no output — the preview differs from the branch only on the Theme Name line)
  line 2 of the preview: "Theme Name: IPO Bulletin v4 PREVIEW 4.0.6"
```
Folder inside each zip: `ipobulletin-v4-406-preview/` (installs beside the live theme, for "Live Preview") and
`ipobulletin-v4/` (final replace).

## 6. Risk list: rc15 -> 4.0.6

`4.0.0-rc15` exists only on the live site; there is no copy in the repo, so this is not a code diff. It is the surface
4.0.6 provides, and therefore what must exist after the swap:

| Contract | What 4.0.6 provides | Risk |
|---|---|---|
| Menu locations | `primary`, `footer` | A plugin or custom link mapping to another location would silently stop rendering. |
| Shortcodes | `[ipob_contact_form]` | If a page uses a shortcode that only rc15 defined, it renders as text after the swap. Check `/contact-us`. |
| Customizer settings | `ipob_comment_system`, `ipob_enable_live_ticker`, `ipob_spotlight_youtube_url`, `ipob_spotlight_title` (section `ipob_theme4_options`, `ipob_spotlight`) | Values for settings that do not exist in 4.0.6 are kept in the DB but ignored - e.g. a comment-mode choice would fall back to the theme default. |
| Templates plugins render into | `footer.php` still prints `<form class="signup-form-inline" ... name="brief_email">`, which **ipob-mail** rewrites into its own POST form; `.btn-auth-header`, `.ipo-card`, `.morning-brief-banner` classes | Any plugin that styles against rc15-only classes would look unstyled. ipob-mail's rewrite depends on exactly that markup, which is unchanged. |
| Taxonomies | templates `taxonomy-ipo.php`, `taxonomy-ipob_ipo.php` exist but the theme registers no post type/taxonomy | The registrations come from plugins; if rc15 registered them and a plugin relied on that, permalinks change. Verify `/category/`, `/ipo/`. |
| Functions plugins may call | 40+ `ipob_*` helpers, incl. `ipob_get_primary_category`, `ipob_format_crore`, `ipob_format_date_range`, `ipob_get_live_market_status`, `ipob_get_safe_post_thumbnail_html`, `ipob_get_open_ipos`-style data calls | Nothing was renamed or removed in 4.0.6; the two additions are `ipob_primary_category_badge`, `ipob_hero_badge`, `ipob_card_media`, `ipob_lot_text`, `ipob_gmp_text`, `ipob_gmp_updated_label`, `ipob_card_images_enabled`. |
| Data layer | `IPOB_Data::get_open_ipos()` / `get_upcoming_ipos()` now also need `lot_size` and `gmp_updated` on the row (N8) | Without the N8 data feed, cards say "To be announced" and "Unofficial GMP" with no time. Nothing breaks. |
| Not verifiable from here | anything rc15 added that a plugin (`ipob-accounts`, `ipob-mail`, IPO Publisher, Site Fixes) calls and 4.0.6 never had | Only a file diff against the live theme proves it: download `wp-content/themes/ipobulletin-v4` from the backup and run `diff -r` against the preview zip. |

## 7. Go-live and rollback (6 lines)

1. **Back up first**: UpdraftPlus -> "Backup Now" (database + files) and copy the backup off the server.
2. Upload **`ipobulletin-v4-406-preview.zip`** -> Appearance -> Themes -> Add New -> Upload; click **Live Preview**,
   change nothing. Check the homepage hero, the three issue cards, the research cards, a post, an archive, `/?s=jio`.
3. If the preview looks right, upload **`ipobulletin-v4-406.zip`** -> "Replace current with uploaded" -> Activate.
4. Purge LiteSpeed once (toolbar -> Purge All) and hard-reload.
5. Check these 8 URLs: `/`, `/open-ipos/`, `/upcoming-ipos/`, `/gmp-updates/`, `/category/market-analysis/`,
   `/?s=jio`, one IPO Guide post, `/contact-us/`.
6. **Rollback**: Appearance -> Themes -> the old "IPO Bulletin v4" (still installed if you uploaded the preview under
   its own folder) -> Activate; if it is gone, restore the theme folder from the UpdraftPlus backup and purge.

## 8. `git diff --stat`

```
 wp-theme/ipobulletin-v4/archive.php            |   3 +-
 wp-theme/ipobulletin-v4/front-page.php         |  33 +-
 wp-theme/ipobulletin-v4/functions.php          | 183 +++++++++++++++++++-
 wp-theme/ipobulletin-v4/header.php             |  16 +-
 wp-theme/ipobulletin-v4/inc/class-ipo-data.php |   9 +-
 wp-theme/ipobulletin-v4/inc/live-indices.php   |   6 +-
 wp-theme/ipobulletin-v4/search.php             |   3 +-
 wp-theme/ipobulletin-v4/style.css              |  10 +-
 tests/test_theme_n1_badge_title.php            | 385 +++++++++++++++++++++
 9 files changed, 638 insertions(+), 33 deletions(-)   (plus the zips and screenshots under h-a-exchange/hermes-notes/n9/)
```
