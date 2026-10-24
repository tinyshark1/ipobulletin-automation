# REPORT N12 - IPO hubs: the data bridge, live cards, and one living page per IPO

Branch `hermes/n12-ipo-hubs` from `hermes/n10-theme-407`. PR base `feat/q1-theme-4-0-2`.
Nothing here touches the live site: Raj uploads the plugin zip and then the theme zip.

**One item is not finished and is called out in §7: the WordPress Playground render failed twice on this
machine, so there is no screenshot of 4.0.9 in this report. Code, tests and packaging are complete.**

## 1. The data bridge (plugin `ipob-data` 1.0.0)

`wp-plugin/ipob-data/ipob-data.php` (one file, no build step):

* `POST /wp-json/ipob/v1/ipo-data` - **application password only** (`rest_get_authenticated_app_password()`
  plus the `publish_posts` capability, filterable), so a logged-in browser session cannot write it.
* Validation: must be an object; `gmp`/`ipos` must be arrays; **512 KB cap**; **both buckets empty is refused**
  ("refusing to replace good data"), so a failed upstream call cannot wipe the site.
* Storage: one option `ipob_ipo_data`, **`autoload = false`**, plus `updated_at`. Every string goes through
  `sanitize_text_field`, every number is cast, every slug through `sanitize_title`: **no HTML is ever stored**,
  so nothing can be injected into a page through the feed.
* `GET /wp-json/ipob/v1/ipo-data` - public, read-only, public fields only (no keys, no internal ids), with the
  payload's `updated_at` and a `stale` flag (older than 6 h).
* An admin notice warns when no data has arrived or the payload is stale - a silent failure is visible.

## 2. `tools/push_ipo_data.py`

Reads `data/ipoguru_cache.json`, normalises it into the public schema (scalars only, `MAX_ROWS = 400`), and
POSTs it with the credentials the mailer already uses (`WORDPRESS_URL` / `WORDPRESS_USERNAME` /
`WORDPRESS_APP_PASSWORD`). `--dry-run` prints counts and sends nothing. Missing credentials exit 2 and print the
**names** of the variables, never a value; the HTTP error path prints status and body only - the request (which
carries the Basic auth header) is never echoed.

`h-a-exchange/hermes-notes/n12/ipoguru-sync-step.patch` adds the push to the existing workflow, right after
`python tools/sync_ipoguru.py`, with `if: always()`.

## 3. Hub pages - auto-created, idempotent, never steal a human edit

`ipob_data_sync_hubs()` runs on every successful POST and hourly via `ipob_data_sync_hubs`.

* Matches by normalised name (`Limited/Ltd/IPO/Private/SME` and punctuation removed) and a stable slug
  `<company>-ipo`; a `-ipo` suffix is never doubled.
* Uses the site's **existing `ipob_ipo` taxonomy** when it is registered (the live site's IPO Publisher
  provides it), else a post of the plugin's own `ipob_hub` type. The templates read both through
  `ipob_data_hub_meta()`.
* **Idempotent**: the tests prove a second sync creates no duplicate, and a GMP-only push does not erase the
  dates it does not carry.
* **A hub carrying `_ipob_hub_manual` is never written to** - if Raj edits a hub by hand, the sync leaves it.

## 4. The cards (home + `/open-ipos/`)

Every card now carries `hub_url` and `status_label` from the data layer and shows **status pill, price band,
lot size, opens, closes, issue size, listing date, subscription and Unofficial GMP with its "Updated …"
time**, and the name plus a "Dates, allotment and every update →" link both go to the hub - so each card is a
link in, and the hub is the destination.

Wording rules kept: never `n/a` (the fallback is "To be announced"), GMP always "Unofficial GMP", the CSS pill
is green for open, blue for upcoming, grey for closed/listed.

Merge priority, which §5 of the N10 work established and this keeps: **dates, price band and lot size from the
official/exchange feeds; GMP and subscription from IPO Guru; the bridge only fills a slot that is empty.**

## 5. The hub page (`taxonomy-ipob_ipo.php`, also used for `ipob_hub` posts)

Server-rendered, no JS needed:

* **H1**: "<Company> IPO: Dates, Price Band, GMP, Subscription and Listing"; board + status pill + window above it.
* **Key facts**: board, price band, lot size, issue size, opens, closes, listing, subscription, unofficial GMP
  with its timestamp (plus issue/listing price once listed). **No `—` placeholders** - the test asserts the
  template contains none.
* **Latest update** card, then the **dated timeline**: grouped by day, newest day open, **older days collapsed
  into `<details>`** (never dropped), a **jump-to-date list**, and **pagination past 30 updates**.
* **FAQ** (window, lot size, "is GMP official", how the page stays current), a disclaimer with links to
  allotment / GMP / listed-IPOs, and `schema.org` `Event` JSON-LD with start/end dates.
* Empty state is a sentence, not a blank grid.

## 6. Tests

```
$ php tests/test_n12_hubs.php                     -> ALL TESTS PASSED (35 assertions)
$ php tests/test_theme_n1_badge_title.php         -> ALL TESTS PASSED (70 assertions)
$ php -l (every theme file + the plugin)          -> no syntax errors
```
The 35 cover: payload validation (non-object, empty payload refused, HTML stripped, no key field in the public
row), slug stability, name matching, first sync creates one hub / second creates none, GMP and dates land on the
same hub, lot stored as a number, GMP-only push keeps dates, **manual hub never overwritten**, all five status
labels including "Listing soon", date formatting, no `n/a`, cards use the hub URL, timeline/collapsed/pagination/
JSON-LD present, no `—` in the hub template, and the push script's credential rules.

## 7. WordPress Playground: FAILED, twice - no screenshot

Attempt 1 (`9410`): blueprint aborted at step 4 (`PHP.run() failed with exit code 255`) because that step called
`$wp_rewrite->flush_rules()`, which is null that early. Attempt 2 (`9411`): fixed to `flush_rewrite_rules()` and
`features.networking` removed, but the server answered `502 WordPress is not ready yet` for 4½ minutes while the
install steps looped, then was killed. The machine also logs
`EACCES: permission denied, lstat ...Temp\temp-socket-...`, the same Playground temp-dir problem seen during N9.

So **the 4.0.9 render is unproven on this machine**. The N10 screenshots prove the 4.0.7 card mechanics it
builds on, but not these hub pages. Next step for whoever has a Linux/Mac or Docker host:

```
npx @wp-playground/cli server --port=9411 --blueprint=h-a-exchange/hermes-notes/n12/bp3.json
```
with `python -m http.server 8104` serving `hermes-notes/n12/` (both zips + `ipob-data-1.0.0.zip` are there).

## 8. Packaging

```
ipobulletin-v4-409-preview.zip   186,657 B  57 files  sha256 02406d6597ca65552ff03f339299864a5b30c33ac08d1975c2cea0c70d456013
ipobulletin-v4-409.zip           185,282 B  57 files  sha256 a73be284748d558cdbda17bd095fac1625b4690f8ad6eec2543e00eb99bd41d7
ipob-data-1.0.0.zip                4,874 B   1 file   sha256 669a658614f5f2344df3110fdd1fec5d58317a760127e45b4445fc591289bbd0
$ diff -r (extracted 409) wp-theme/ipobulletin-v4   -> no output (final zip == branch, style.css included)
$ diff preview vs branch with line 2 masked           -> no output; line 2 = "Theme Name: IPO Bulletin v4 PREVIEW 4.0.9"
```

## 9. What Raj uploads, and in what order

1. **Plugins -> Add New -> Upload** `ipob-data-1.0.0.zip` -> **Activate**. (No settings to fill.)
2. Appearance -> Themes -> Add New -> **`ipobulletin-v4-409.zip`** -> Activate. The folder is still
   `ipobulletin-v4`, so the 4.0.7 ticker guard still applies; purge LiteSpeed after upload.
3. GitHub -> Actions -> *IPO Guru sync* -> Run workflow once (it now ends with the push step). Until that runs,
   the bridge has no data and the cards simply show what the other feeds know.
4. Nothing is created or edited on the live site by uploading: hubs appear only after the first push.

## 10. `git diff --stat`

```
 tests/test_n12_hubs.php                        | 214 ++++++++++++++
 tools/push_ipo_data.py                         | 139 ++++++++++
 wp-plugin/ipob-data/ipob-data.php              | 402 ++++++++++++++++++++++
 wp-theme/ipobulletin-v4/front-page.php         |  33 +-
 wp-theme/ipobulletin-v4/functions.php          | 108 +-
 wp-theme/ipobulletin-v4/inc/class-ipo-data.php |  46 +-
 wp-theme/ipobulletin-v4/style.css              |  15 +
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php  | 310 ++++++++++--------
 8 files changed, ... (plus zips, patch, report under hermes-notes/n12/)
```
