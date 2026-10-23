# REPORT N8 - homepage IPO cards show GMP "n/a" and lot size "n/a"

Branch `hermes/n8-ipo-data` (from `origin/main`). Nothing here touches the live site, WordPress, the theme branch,
workflows or the API repo.

## 1. The chain, in plain English (with file:line)

```
NSE/BSE scrape (raw GitHub ipos.json)  ─┐
IPOFetch GMP feed (raw GitHub)         ─┤
api.ipoalerts.in /ipos?status=open     ─┼─► THEME IPOB_Data::get_merged_snapshot()  ─► get_open_ipos() ─► front-page.php card
api.ipobulletin.com /site-bundle       ─┤      (wp-theme/ipobulletin-v4/inc/class-ipo-data.php:328)
api.ipoguru.in /v1/ipos (Bearer key)   ─┘
IPO Guru v2 cache (data/ipoguru_cache.json, this repo)  ──► NOT READ BY THE SITE AT ALL
```

* Price band and subscription: from the **calendar** rows (`get_calendar_data()`, class-ipo-data.php:267) which are
  filled by `api.ipoalerts.in/ipos?status=open` (line 272, `priceRange`, `symbol`), and for subscription also from the
  exchange feed (`get_exchange_scrape_feed()`, line 145) whose rows carry `subscription.timesSubscribed`.
* GMP: only from `get_gmp_data()` (line 91, IPO Guru **api.ipoguru.in** with a Bearer key held in a theme option) and
  `get_gmp_data_secondary()` (line 233, ipoalerts with `includeGmp`), both matched **by symbol only**
  (`$gmp_by_symbol`, lines 355-360).
* Lot size: `get_open_ipos()` reads `$o['lot_size'] ?? '—'` (line 548), but **no branch of `get_merged_snapshot()`
  ever writes a `lot_size` key** (rows at lines 367, 401, 446). The exchange feed already maps `lotSize`
  (line 177) and IPOFetch too (line 218) - those values are simply dropped when the row is rebuilt.
* The repo cache (`data/ipoguru_cache.json`) is read only by Python (`research/live_tracker_data.py`), which feeds the
  mailer and the article pipeline. The WordPress side never sees it.

## 2. Why the two cards show n/a (evidence, not guesses)

| Check | Result |
|---|---|
| `origin/bot-state:data/ipoguru_cache.json` (23 Oct 18:34 IST) | `gmp` has Jio 250 (22.34%, est. 1369) and Paras 15 (2.16%, est. 708); `"ipos": []`; `calls_today: 2` |
| `https://api.ipoguru.in/v1/ipos?status=open,upcoming` (the theme's endpoint) | **does not resolve** (curl exit 000, no connection). The theme's GMP source is dead, and `get_gmp_data()` returns `array()` |
| `https://api.ipobulletin.com/api/v1/site-bundle` | 200, 34 KB, **has GMP** for both (Jio 258.5 / 23.1%, Paras 10.5 / 1.52%), but `"lot_size": null` on every row |
| `https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json` | 200, 1.6 MB, **has both**: Jio `lotSize 12`, band 1065-1119, sub 3.13x; Paras `lotSize 21`, band 660-693, sub 0.23x |
| `https://raw.githubusercontent.com/awesome-et/IPOFetch/main/data/ipos.json` | 200, only 4 issues (neither of ours), so its GMP cannot cover them |
| `https://api.ipoalerts.in/ipos?status=open` | 200, 1 row (Core4), carries `minQty` and **no GMP** |

So the answer to task 2 is **(a) + (b) + (e)**:
* (a) the site never reads the IPO Guru cache - it calls a dead host instead;
* (b) GMP is matched by symbol only, while the source that does carry GMP (site-bundle) keys on `ipo_name`, and the
  one name/slug difference ("Jio Platforms Limited" vs "Jio Platforms") is enough to lose it;
* (e) the merge never carries `lot_size` at all, and the calendar source to which it is now reduced has no such field
  (it has `minQty`), so "Lot size n/a" is structural - it would be n/a for every issue, always.
* (c) and (d) are also true but secondary: the calendar call never succeeded (`"ipos": []`, `calls_today: 2` with GMP
  only), so the /ipos parse was never exercised; nothing proves a parse bug because nothing was ever parsed.

## 3. What I changed (inside the fence)

**`research/ipoguru_client.py`**
* The day's **first** sync now calls `/ipos?status=open` **before** `/gmp?status=open`, once per IST day
  (`_meta.calendar_date_ist`, `_meta.calendar_updated_at`).
* `_keep_rows()`: an **empty answer never replaces good rows**; it keeps them and stamps `_meta.ipos_stale_since` /
  `_meta.gmp_stale_since`, plus `_meta.last_good_counts`.
* `wait_between_calls` (CLI default on, `--no-wait` to disable) sleeps out the 60 s guard so one scheduled run can do
  calendar + GMP; the 8/day ceiling and the gap are otherwise untouched.

**`research/live_tracker_data.py`**
* Matching on the **normalised name or the slug** (`norm_name`, `slug_key`, `keys_for`), so "Jio Platforms Limited",
  "Jio Platforms" and `jio-platforms-ipo` are one issue; `merge()` de-duplicates on those keys.
* `lot_size_of()` reads any of `lot_size`, `lotSize`, `lot`, `minQty`, `min_qty`, `minimum_lot`, `min_lot`,
  `board_lot`; `collect()` builds a lot index from the calendar rows, the IPO Guru cache and IPOFetch, attaches
  `lot_size` / `lot_label` / `lot_source` to every GMP, active and closed row, and falls back to **"To be announced"**
  (never "n/a").
* GMP rows from the cache now carry `slug`, `price_band`, `gmp_percent`, `gmp_label` ("Updated 23 Oct 2026, 6:00 PM IST",
  taken from the quote's own `updated_at`) and `unofficial: true`.

**`tools/sync_ipoguru.py`**: prints the calendar date, the stale markers and the calendar rows that carry no lot size,
and gains `--no-wait`.

**`docs/IPOGURU_INTEGRATION.md`**: new section 5 documenting the call order, the "never overwrite good rows" rule and the
lot-size fallback chain.

## 4. The real site fix (outside the fence) - two files in `h-a-exchange/hermes-notes/n8/`

* `theme-ipo-card-data.patch` - applies to `wp-theme/ipobulletin-v4/` on branch `feat/q1-theme-4-0-2`
  (checked with `git apply --check` on a clean copy of those two files, and `php -l` on both):
  * `inc/class-ipo-data.php`: new `match_key()`, `get_bundle_index()` (GMP **and** lot size from the site bundle, by
    normalised name), `pick_lot()`, `lot_text()`; every merged branch now carries `lot_size`
    (`minQty` from ipoalerts, `lotSize` from the exchange/IPOFetch feeds, else the bundle); GMP falls back to the
    bundle value when the symbol maps miss, with its source and timestamp; the two card builders emit the lot text.
  * `front-page.php`: prints "Lot size: to be announced" instead of "Lot size n/a" when the number is genuinely unknown.
* `API-site-bundle-lot-size.md` - the exact change for `ipo-bulletin-gcp` so the bundle stops shipping
  `"lot_size": null` (written as an instruction, because I have no branch in that repo).

## 5. Tests

```
$ python -m pytest tests/test_n8_ipo_data.py -q
14 passed
$ python -m pytest tests/test_ipoguru_source.py -q
11 passed
$ python -m pytest tests/test_live_trackers.py tests/test_upcoming_ipos_page.py tests/test_nse_upcoming.py tests/test_email_safety.py -q
28 passed
```
`tests/test_n8_ipo_data.py` (new, fixture = the real 23 Oct cache in `tests/fixtures/`): name/slug matching;
lot size parsed from five different feed field names; the honest placeholder; the real cache gives Jio 250 / Paras 15
with the 6:00 PM IST label; the calendar is called **before** the GMP and only once per day; an empty answer keeps
the old rows and stamps both stale markers; the 8-call ceiling still blocks; and a full `collect()` puts GMP 250 **and**
lot 12 on the same Jio row.

## 6. What Raj must do, in order

1. **Merge this PR**, then run the sync once by hand (`Actions -> IPO Guru sync -> Run workflow`) or wait for
   06:45 IST. The cache will then hold real `/ipos` rows with `lot_size` for the open issues - check the job log for
   `Calendar fetched:` and for any `[WARN] ... carry no lot size`.
2. **Apply `h-a-exchange/hermes-notes/n8/theme-ipo-card-data.patch`** on the theme branch (it is a patch, not a
   theme release) and deploy theme 4.0.6 when the N9 package goes out. That is what makes the homepage card read the
   GMP and lot size that already exist in the data.
3. Optionally send `h-a-exchange/hermes-notes/n8/API-site-bundle-lot-size.md` to whoever owns `ipo-bulletin-gcp`, so
   the bundle itself carries `lot_size` and the theme no longer depends on the GitHub feed for it.

Nothing here changes the live site by itself: the PR only fixes the pipeline, and the patch is applied by hand.
