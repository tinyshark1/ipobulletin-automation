# IPO Bulletin Hubs (`ipob-hubs`) — v1.0.0

Entity hub pages for IPOs (Phase 1), with the stock and index taxonomies ready for Phase 2.

## Install (after the PR is merged)
1. Take `wp-plugin/dist/ipob-hubs-1.0.0.zip` from the repo (or the `ipob-hubs-plugin` artifact of the
   "WP plugin (ipob-hubs)" workflow).
2. wp-admin → Plugins → Add New → Upload Plugin → choose the zip → **Activate**.
   Activation registers the taxonomies and flushes permalinks (no manual "Save permalinks" needed).
3. Optional, in `wp-config.php`:
   ```php
   define( 'IPOB_API_URL', 'https://api.ipobulletin.com' ); // default
   define( 'IPOB_API_KEY', '…' );                          // sent as X-API-Key, never printed
   define( 'IPOB_HUBS_CACHE_TTL', 900 );                   // API cache in seconds (default 15 min)
   ```
4. Purge LiteSpeed cache once after activation.

Nothing is created on activation: hubs appear when the publishing pipeline (or the approved backfill)
assigns terms to posts.

## URLs
| URL | What |
|---|---|
| `/ipo/<company>-ipo/` | IPO hub (taxonomy `ipob_ipo`) |
| `/stock/<nse-symbol>/` | stock hub (taxonomy `ipob_stock`) |
| `/index/<slug>/` | index hub (taxonomy `ipob_index`), e.g. `/index/nifty-50/` |
| `/ipo/` | all IPO hubs, filters `?status=&board=&year=` |
| `/ipo/2026/`, `/ipo/sme/`, `/ipo/mainboard/` | preset views of `/ipo/` |
| `/wp-json/ipob/v1/lookup?taxonomy=…&isin=…\|symbol=…\|slug=…` | find a term (ISIN first; follows old slugs) |
| `/wp-json/wp/v2/ipos`, `/stocks`, `/indices` | core REST for terms incl. meta (create needs `manage_categories`) |

## Term meta
`isin`, `nse_symbol`, `bse_code`, `board` (mainboard|sme), `status`
(drhp|approved|upcoming|open|closed|allotted|listed|withdrawn), `open_date`, `close_date`, `allotment_date`,
`refund_date`, `listing_date` (YYYY-MM-DD), `linked_stock_term` (stock term slug). Values are validated on save.
When a term's slug changes (e.g. NSE symbol renamed), the old slug is stored (`old_slug`) and its URL 301s to the new one.

## IPO hub page
* Header: name, board badge, status (term meta, else derived from confirmed dates), key-dates timeline,
  and a 1–2 sentence factual intro built only from API fields (no AI text).
* Data blocks, each only when complete, each with "Data as of <IST> · Source":
  issue details (price band + lot size), grey market premium trend (always labelled **unofficial**),
  day-wise subscription (QIB / NII / Retail / Total; incomplete days dropped), allotment and listing figures.
  Missing data means the block is not shown — never "N/A" or a placeholder.
* "The story so far": every tagged post, oldest first, with a "Newest first" toggle.
* After listing (status `listed` + `linked_stock_term`): prominent link to `/stock/<symbol>/`; the stock hub
  links back to the IPO hub.
* No buy/apply/avoid wording, no ratings.
* Schema: `CollectionPage` + `ItemList` of posts + `BreadcrumbList`, publisher Organization "Team IPO Bulletin".
* Thin-page guard: `noindex,follow` until the hub has ≥2 posts or confirmed dates from the API
  (stock / index hubs: until ≥2 posts).

## API endpoints used
Only `/api/v1/ipos/upcoming` is known for certain. The plugin also tries `/api/v1/ipos/listed`,
`/api/v1/ipos/recent`, `/api/v1/ipos`, GMP at `/api/v1/ipos/{slug}/gmp` etc. and subscription at
`/api/v1/ipos/subscription?ipo_name={name}` etc. (the live API answers 422 there, i.e. it needs a parameter).
Wrong guesses cost one cached request and simply hide the block. Set the real paths with the filters
`ipob_hubs_ipo_list_endpoints`, `ipob_hubs_gmp_endpoints`, `ipob_hubs_subscription_endpoints`
(placeholders `{name}`, `{slug}`, `{isin}`, `{symbol}`).

## Theme compatibility
Works with classic themes (`get_header()` / `get_footer()`) and block themes (header/footer template parts).
Styling uses translucent tints and `currentColor`, so it follows light and dark themes.

## Tests
`tests/wp/run_local.sh` builds a throwaway WordPress (WP-CLI, MariaDB, PHP built-in server) with a mock API and
runs 37 end-to-end checks (`tests/wp/check_hubs.py`). CI: `.github/workflows/wp-plugin.yml`.
