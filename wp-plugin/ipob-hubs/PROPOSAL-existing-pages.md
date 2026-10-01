# Proposal (not applied): existing IPO pages as filtered views of the hubs

Keep every URL below exactly as it is (they have backlinks and rankings). Only the page body changes:
each becomes a pre-filtered list of IPO hubs instead of a hand-maintained or separately generated table.

| Existing URL | Becomes | Filter | Notes |
|---|---|---|---|
| `/upcoming-ipos/` | list of IPO hubs | `status ∈ {drhp, approved, upcoming}`, sorted by open date ascending | keep current intro paragraph; each row links to its hub |
| `/open-ipos/` | list of IPO hubs | `status = open` (or today between open and close date) | add the day-wise subscription total from the hub data when present |
| `/listed-ipos/` | list of IPO hubs | `status = listed`, newest listing first | row links to the IPO hub **and** the stock hub |
| `/listing-performance/` | table of listed IPO hubs | `status = listed` with issue + listing price from the API | change vs issue price; rows without both prices are left out, never estimated |

## How
1. Add a shortcode to ipob-hubs, e.g. `[ipob_hub_list status="open" board="" year="" sort="open_date" columns="dates,board,subscription"]`,
   reusing `ipob_hubs_archive_items()` and the hub data blocks (same "Data as of · Source" rule, same no-placeholder rule).
2. Replace each page's body with its shortcode (same page IDs, same slugs, same titles). The GMP / Subscription
   tracker pages (1694 / 1695) stay on their current generator until the API endpoints for GMP and subscription are
   confirmed; then they can switch to the same shortcode with `columns="gmp"` / `columns="subscription"`.
3. Canonicals stay self-referencing (these are curated views, not duplicates of `/ipo/?status=…`); add
   `noindex` to the `/ipo/?status=…` query-string variants instead, so only one URL ranks for each view.
4. Internal links: each hub's breadcrumb gains the matching view ("Home › Upcoming IPOs › X IPO") once the
   pages are switched.

## Why not now
The status meta is only reliable once the pipeline and the approved backfill have tagged posts and the API dates
feed the hubs. Switching the pages before that would show fewer IPOs than today.
