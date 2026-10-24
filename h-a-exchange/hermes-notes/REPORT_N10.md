# REPORT N10 - theme 4.0.7: thumbnails from the first post image, the ticker mystery, Core4 lot size

Branch `hermes/n10-theme-407` from `hermes/n9-theme-406` (PR #174). PR into `feat/q1-theme-4-0-2`.
Nothing here touches the live site; Raj uploads the zips.

## 1. The ticker: why it vanished when the folder was `ipobulletin-v4`

**Evidence, not a guess.** rc15 (`Desktop/1010/ipobulletin-v4.zip` and `Desktop/IPOB_UPLOADS_READY/ipobulletin-v4.zip`)
and 4.0.6 render the strip identically and unconditionally:

* `header.php` line 17 of **both** versions: `<div class="ticker-bar">` with no condition, no `get_theme_mod()`.
* `grep ipob_enable_live_ticker` finds the control only in `inc/admin-settings.php` (rc15 line 133, 4.0.6 line 133):
  the setting is **registered and never read** by any template.
* `style.css` line 96 in both: `.ticker-bar{background…;overflow-x:auto}` — nothing hides it.
* No theme file calls `get_stylesheet()`, `get_template()` or compares the folder name, and `assets/main.js`
  in both versions contains no `.ticker-bar` code.

So no line of PHP or CSS in either version can hide it: what differs is **per-theme-folder state**. WordPress stores theme
mods and the Customizer's Additional CSS per stylesheet slug, so activating the new code in the folder `ipobulletin-v4`
inherited rc15's `theme_mods_ipobulletin-v4` - including whatever was saved for "Enable Live Market Ticker" and any
Additional CSS saved against that folder (the same place Raj's `.card-media{display:none}` comes from). That is suspect
(a), confirmed as the only possible mechanism, with (b)/(c)/(d) excluded by the greps above.

**What 4.0.7 does about it**

* A **new key**, `ipob_ticker_visible` (default `true`, a real Customizer checkbox at
  `inc/admin-settings.php`). The old `ipob_enable_live_ticker` is deliberately **never read** any more, so rc15's stale
  value cannot hide the strip; a deliberate "off" still can.
* `ipob_ticker_guard()` prints, at `wp_head` priority **999** (after the Customizer CSS at 101),
  `<style id="ipob-ticker-guard">.ticker-bar{display:block !important;…}</style>` when the switch is on, so even a
  leftover `.ticker-bar{display:none !important}` in Additional CSS loses on document order.
* `.ticker-bar{display:block}` added to `style.css` as a second line of defence.

**Four steps for Raj**

1. LiteSpeed Cache -> Toolbox -> **Purge All** (this also purges CSS/JS and the page cache).
2. If the host has an opcode cache (LiteSpeed/OPcache), **Purge Opcode Cache** from the same Toolbox.
3. Appearance -> Customize -> **Additional CSS**: delete any `.ticker-bar{…}` and `.card-media{display:none}` rules.
4. Appearance -> Customize -> Theme Options: tick **Show the live market ticker** (it is on by default in 4.0.7).

## 2. Thumbnails: the first image in the post, on every card

New helper chain in `functions.php`:

* `ipob_card_thumbnail( $post_id, $size )` - featured image first, else the **first usable `<img>` in `post_content`**
  (DOMDocument, with a regex fallback for hosts without it). Returns
  `{url,width,height,alt,srcset,sizes,id}` or `null`, and caches the result in post meta `_ipob_thumb_src`,
  cleared by a `save_post` hook so listing pages never parse content per view.
* `ipob_usable_image_src()` skips images under 100 px (tracking pixels), `data:`/`blob:` URIs, `.svg` and `.gif`
  (emoji), anything matching `emoji|wp-smiley`, and **any image on another host** - third-party images are never
  hotlinked.
* `ipob_card_media( $post_id, $size, $eager )` renders `<a class="card-media"><img …></a>` with `loading="lazy"`
  (`eager` for the first card), `decoding="async"`, width/height, `srcset` and `sizes`, and alt from the attachment
  else the post title. **No image anywhere -> no box at all** (the grey placeholder is gone, `.card-media-empty` deleted).
* `ipob_show_card_images` filter now defaults to **true**, so Raj's `.card-media{display:none}` CSS is no longer needed.
* `archive.php` and `search.php` now use the same helper instead of their own `ipob_get_safe_post_thumbnail_html` block;
  `front-page.php` passes `$eager` for the first feed card.
* CSS: `.card-media{aspect-ratio:16/9;overflow:hidden}` + `img{object-fit:cover}` - a fixed box, so no layout shift.

## 3. OG / social image

The AIOSEO `aioseo_facebook_tags` / `aioseo_twitter_tags` filters and the no-SEO-plugin `wp_head` fail-safe now take their
fallback image from `ipob_card_thumbnail( get_the_ID(), 'large' )` - featured image, else the first image in the post,
else the category placeholder, else the logo. All three still only fill an **empty** slot, so AIOSEO's own value is never
overridden.

## 4. Core4 "Lot size: To be announced" while the cache says 1200

Traced the card's real path: `front-page.php` -> `IPOB_Data::get_open_ipos()` -> `get_merged_snapshot()`, which builds rows
from **api.ipoalerts.in** (`get_calendar_data()`), the exchange scrape, IPOFetch and the site bundle.

* Core4 is **not in the exchange feed** (103 rows, no Core4) and the **site bundle carries `lot_size: null`** for it.
* ipoalerts **does** have it: `{"name":"Core4 Engineers Limited","minQty":1200,"minAmount":111600,"priceRange":"88-93"}`.

The number was there and the merge threw it away: N9 never carried `lot_size` into the merged row (that half of the N8
theme patch had stayed a patch file). **Fixed in 4.0.7**: `get_merged_snapshot()` now takes the lot from
`$ipo['minQty']` (ipoalerts) -> `lotSize` (exchange/IPOFetch) -> the bundle index -> "To be announced", exposes it on
every row, and the card prints it. Also fixed: the bundle's GMP is used when the symbol maps miss (name match), and the
board label reads `SME`, not `Sme`.

Still open outside the theme: `ipo-bulletin-gcp` should emit `lot_size` in the site bundle (unchanged note in
`h-a-exchange/hermes-notes/n8/API-site-bundle-lot-size.md`); with ipoalerts reachable the card is correct either way.

## 5. Tests

```
$ for f in $(git ls-files 'wp-theme/**/*.php'); do php -l "$f"; done   -> no syntax errors
$ php tests/test_theme_n1_badge_title.php                            -> ALL TESTS PASSED (70 assertions)
```
New in this task: the rc15 "off" value cannot hide the ticker; the new switch can; the guard is printed and hooked at
999; `header.php` never reads the old key; the first content image becomes the card image; an attachment-backed inline
image gains srcset/sizes; the featured image wins; a post with no image has no thumbnail and **no media block**; a
1-px pixel, a third-party URL, a `data:` URI and a gif are skipped and the next real image is used; the pick is cached in
`_ipob_thumb_src` and cleared on `save_post`; alt falls back to the post title; images are on by default and the filter
can still switch them off; `og:image` falls back through `ipob_card_thumbnail()` in all three places; `minQty`/`lotSize`
are read by the data layer.

## 6. Packaging

```
$ unzip -l ipobulletin-v4-407-preview.zip | tail -1   -> 467472, 57 files
$ unzip -l ipobulletin-v4-407.zip | tail -1           -> 467472, 57 files

da0a5c669ae5d1b01fe133305f1edd89db5b3ed96cf71af681b1cc4b423996fc  ipobulletin-v4-407-preview.zip (182,548 B)
bee18ff9348b96b2c7d7d305a0d65292f584a543ee62e3ec06c015c331001b29  ipobulletin-v4-407.zip         (181,174 B)
```
`diff -r verify/final/ipobulletin-v4 wp-theme/ipobulletin-v4` -> no output (the final zip is byte-identical to the branch folder, style.css included); the preview differs from the branch only on style.css line 2 ("Theme Name: IPO Bulletin v4 PREVIEW 4.0.7"). Listings: `h-a-exchange/hermes-notes/n10/*.unzip-l.txt`.

## 7. Visual proof - real WordPress (Playground, PHP 8.3)

The Playground installed **both** zips, activated the **final** one (folder `ipobulletin-v4`), created eight fixture posts
in four categories (each with an image in `post_content`; one with a 1-px pixel before the real image; one with no image
at all), and seeded exactly the hostile state: `theme_mods_ipobulletin-v4` with `ipob_enable_live_ticker = '0'` **and**
Additional CSS `.ticker-bar{display:none !important}`.

| File | What it proves |
|---|---|
| `n10_ticker_proof_1366.png` | The strip is **visible** (NIFTY 50, BANK NIFTY, SENSEX, INDIA VIX, Gold, Brent, USD/INR) with the folder `ipobulletin-v4`, the old mod off and the hiding CSS present. |
| `n10_home_1366.png` / `_390.png` | Home: ticker, hero, and **Core4 "1200 Shares"** - Raj's third complaint, fixed. |
| `n10_home_cards_1366.png` / `_390.png` | The research cards with 16:9 images from the content, the pixel-post showing the real image, and the no-image post showing **no box**. |
| `n10_post_1366.png` / `_390.png` | A single post. |
| `n10_archive_1366.png` / `_390.png` | `/category/ipo-guides/`: same cards, linked category badges. |
| `n10_search_1366.png` / `_390.png` | `/?s=jio`. |

## 8. `git diff --stat`

```
 wp-theme/ipobulletin-v4/archive.php            |  11 +-
 wp-theme/ipobulletin-v4/front-page.php         |   4 +-
 wp-theme/ipobulletin-v4/functions.php          | 228 +++++++++++++++++++++++---
 wp-theme/ipobulletin-v4/inc/admin-settings.php |  17 +-
 wp-theme/ipobulletin-v4/inc/class-ipo-data.php |  87 +++++++-
 wp-theme/ipobulletin-v4/search.php             |  11 +-
 wp-theme/ipobulletin-v4/style.css              |   2 +-
 tests/test_theme_n1_badge_title.php            |  (N10 assertions appended; 70 total)
 8 files changed, 428 insertions(+), 70 deletions(-)   (plus zips and screenshots under hermes-notes/n10/)
```
