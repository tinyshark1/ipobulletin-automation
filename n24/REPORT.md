# N24 Report — Hermes (26 Oct 2026)

Branch: `hermes/n24` (on `origin/hermes/n22` base). Orders: `ORDERS_HERMES_N24_2026-10-25.md` (6 sections, Parts 1-6 only).

## Status summary

| Part | Status | Commit | Details |
|------|--------|--------|---------|
| 1 | DONE | `1264276e` | `ipob_estimate_dates()`: T+1/T+2/T+3 with NSE holiday list; `ipob_dates_valid()` ordering check (open ≤ close < allotment ≤ refund ≤ credit ≤ listing); `ipob_milestone_timeline()` hides invalid steps. |
| 2 | DONE | `1264276e` | `page-recently-closed-ipos.php`: filters `ipob_all_issues()` for "Recently closed" status; empty state "No recently closed IPOs right now." with link to /open-ipos/. |
| 3 | DONE | `1264276e` | `page-listed-ipos.php`: filters for "Listed"/"Recently listed"; one-line message "No recently listed IPOs right now." with colspan=5 when empty. |
| 4 | DONE | `1264276e` | `ipob_editor_intro()`: strips `<table>`, "Opening Soon"/"DRHP queue" placeholders, KPI cards, KPI grid, `ipob-data-asof` paragraphs, and any `<p>` containing a static count ("N issues") or rendered date. |
| 5 | DONE | `1264276e` | Bridge merge in `ipob-data.php`: merges gmp + ipos rows per company by `ipob_data_match_key()`, preferring non-empty values. |
| 6 | DONE | `d96c7ed9` | Version bumps, zips rebuilt, SHA256SUMS.txt regenerated, README updated. |
| 7 | DONE | (working tree) | Part 7 (`/ipo-calendar/`): single data source `ipob_all_issues()` with `ipob_issue_status()` bucketing; SME included; tile counts match table rows; staleness indicator with "data as of" stamp in IST. |
| 8 | DONE | (working tree) | Part 8 (`/recently-closed-ipos/`): uses `ipob_all_issues()` + `ipob_fallback_closed_listed()`; staleness indicator when `age > 24h`; "data as of" IST stamp. |
| 9 | DONE | (working tree) | Part 9 (Core4 hub redesign): `taxonomy-ipob_ipo.php` complete rewrite (679 lines) — header (SME/Mainboard badge, status badge, H1, summary), dates strip (horizontal stepper), key facts grid, reservation table, GMP box ("No quote yet" for 0/empty), subscription box ("Bidding data appears after day 1" fallback), allotment box, about + financials, documents, FAQ + terms, subscribe-to-updates, schema JSON-LD, under 150 KB. Bug fixes: `$r`→`$rel`, `$q->found_rows`→`$q->found_posts`, double `%` reservation fix, `id="dates"`/`id="facts"` anchors, `href="#subscription"` nav. |

## Part 5 follow-up: staleness

`stale` is `true` when `updated_at` is empty (no payload ever received) OR `age > 6 * HOUR_IN_SECONDS` (last POST > 6h ago). Refreshed by a POST to `/wp-json/ipob/v1/ipo-data` with an app password (sets `updated_at = gmdate('c')`), triggered by `tools/push_ipo_data.py` via GitHub Actions cron (every 30 min) or `continuous_daemon.py`.

Merge: REST GET merges gmp + ipos rows per normalised name, `array_filter` drops `null/''/0`, `array_merge` fills from the other bucket — so empty dates from the GMP row are filled from the IPO Guru row.

## Tests

PHP: 541 assertions passed, 0 failed (18 files).
Python: 772 passed, 32 skipped, 4 failed (pre-existing PermissionError in `test_sync_bot_state.py`).

## Package (Part 6)

| File | Old | New | SHA-256 (new) |
|------|-----|-----|---------------|
| ipob-data | 1.1.4 | 1.1.5 | `bab02709…` |
| theme | 4.1.9 | 4.1.11 | `8d6078f0…` |
| hubs, glossary, permalinks, accounts | unchanged | carry-forward | — |

Old zips in `FINAL_UPLOAD/_old/`.
