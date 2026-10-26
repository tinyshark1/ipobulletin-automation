# ORDERS FOR ANTIGRAVITY — N31: one complete build = the 4.0.9 look + every fix we have made for ipobulletin.com. Claude, 27 Oct 2026

Repo: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation (real repo path only).
Branch to work on: `theme/v409-fixes` (already pushed). Create `theme/v409-n31` from it. Never merge. Never push to main.
NO-DECISION RULE: ask nothing, finish everything, report once.

YOU MAY CHANGE: wp-theme/ipobulletin-v4-409/*, wp-plugin/ipob-data/*, wp-plugin/ipob-hubs/*, wp-plugin/ipob-glossary/*, wp-plugin/ipob-accounts/*, wp-plugin/ipob-mail/*, tools/*, research/*, tests/*, n31/*, FINAL_UPLOAD/*
YOU MUST NOT TOUCH: .github/* (any workflow), wp-plugin/ipob-permalinks/* (not in this release), wp-theme/ipobulletin-v4/* (4.1.x reference only, read it, do not edit), data/*, secrets, live WordPress, other repos.

## 0. Setup (do this first)
1. `git fetch origin`
2. `git checkout -b theme/v409-n31 origin/theme/v409-fixes`
3. Bring in the 4.1.x line work that lives on hermes/n29 (head 134e1ae8), WITHOUT switching branches:
   `git checkout origin/hermes/n29 -- wp-plugin tools tests research n25 n28 n29 n30 h-a-exchange/claude-notes`
   Then re-check that wp-theme/ipobulletin-v4-409 is still the 4.0.9 source (it must not be overwritten).
4. Read the order files for every past round in h-a-exchange/claude-notes/: ORDERS_HERMES_N24_, N24B, N25, N26, N27, N28, N29, N30 (2026-10-25 to 2026-10-27). They are the full list of what was asked. Everything in them is in scope for this build.

## 1. Goal
Raj chose the 4.0.9 look ("the post and all the boxes the way I wanted it is"). Final result:
- The theme is wp-theme/ipobulletin-v4-409 (style.css Version: 4.1.17, header line "Based on 4.0.9 design"), with 4.0.9 layout, CSS, boxes and colours kept.
- Every data, logic, bug and page fix from N22 to N30 is present in it and tested.
- The plugins ipob-data, ipob-hubs, ipob-glossary, ipob-accounts, ipob-mail carry the N24–N30 changes (versions bumped where changed).
- ipob-permalinks is NOT changed in this build.

## 2. Data pipeline (tools/ + ipob-data bridge) — already built on hermes/n29, keep and verify
- Source priority per field: our API (https://api.ipobulletin.com, /api/v1/site-bundle, /accuracy, /gmp) first, then exchange/NSE data in the repo, then IPOGuru cache data/ipoguru_cache.json. Never overwrite a non-empty value with an empty one. Provenance per row: source "api" | "ipoguru" | "merged", sources_n.
- Cleaning (N25/N26): strip trailing " Closed"/" Open"/" Upcoming" from names and merge into the real row; drop exact duplicates; derive status from dates in IST (upcoming / open / closed / listed), ignore API status field; exclusions from n25/exclusions.json (National Stock Exchange of India, Rays of Belief etc.); name key lowercase without limited/ltd/pvt/private/india and punctuation.
- Junk (N26): drop names that are not company names (fewer than 3 letters, starts with a currency symbol or digit-only, e.g. "₹0", "₹1"). Log each drop with source id in n31/REJECTED_ROWS.md.
- Core4 root cause (N26, must stay fixed): merge only read the API upcoming list, so an open issue with no upcoming entry was dropped. Fix: merge over all API rows; a row with a name and a price band but no dates is KEPT (status unknown/upcoming), never dropped.
- Keep-last-known-good (N26): read the current bridge GET /wp-json/ipob/v1/ipo-data and fill empty fields from it, so a push never erases known dates.
- Pipeline rows (N26): rows with no dates get pipeline: true. They appear only in a collapsed block "Pipeline (dates not announced)", max 15, never counted in tiles.
- Stale closed rows (N26): a closed row with no listing date and close_date older than 10 days is not shown in "Recently closed". List their ids in n31/REPORT.md for Raj to fix at the API.
- Shrink guard (N26): if the cleaned payload has fewer than 50% of the rows of the current bridge payload, do NOT push, print "refusing shrink", exit 0.
- Network errors (N26): a WordPress HTTP error exits non-zero and prints the status code. Never print the app password or API key.
- Payload extras (N25/N26): source_note ("api" or "fallback"), generated_at (from API, ISO), gmp_updated, track_record {within_5_pct, within_10_pct, ipos_measured}. Scalars only, under the 512 KB cap.
- tools/fetch_ipo_documents.py (N27 Part 11): HEAD checks on official sources only, 10 s timeout, 1 s delay, user agent ipobulletin-docs/1. Output links to RHP/DRHP/prospectus where a URL exists.
- Fetch client tools/ipob_api_client.py: stdlib urllib, 20 s timeout, 2 retries, user agent ipobulletin-push/1, optional X-API-Key from env IPOB_API_KEY (never printed). Returns None on failure, never raises.
- Morning Brief (N30): see section 7.
- Live bridge regression (N29 Part 1): the live bridge showed only 2 IPO rows while the dry-run builds 54. Find the cause in the code path (dedupe, status filter, keep-last-known-good, exclusion step) and make the dry-run and the bridge payload identical. Add a test: dry-run row count == payload row count == bridge row count from a fixture. Do NOT edit the workflow; Raj changes its checkout ref.

## 3. Bridge plugin ipob-data (bump to 1.2.2 or higher)
- Accepts and stores the new fields above (scalars only, under 512 KB, non-autoloaded). Rejects non-scalars.
- stale = true when generated_at is older than 6 h. Expose source_note.
- Tests in PHP for accept, reject, and the stale rule.

## 4. The 4.0.9 theme: pages and logic to port from the 4.1.x line
A. New pages 4.0.9 lacks — port them and restyle only the wrapper to 4.0.9 classes: page-about.php, page-contact.php, page-disclaimer.php, page-news.php, page-privacy.php, page-terms.php, page-recently-closed-ipos.php, glossary-index.php, single-ipob_term.php, taxonomy-ipob_stock.php.
B. Logic files (take 4.1.x logic, keep 4.0.9 markup where the design differs): inc/class-ipo-data.php, functions.php, front-page.php, index.php, archive.php, single.php, taxonomy-ipob_ipo.php, taxonomy-ipo.php, header.php, footer.php, sidebar.php, search.php, 404.php, page-ipo-calendar.php, page-open-ipos.php, page-upcoming-ipos.php, page-listed-ipos.php, page-gmp-tracker.php, page-gmp-updates.php, page-check-allotment.php, page-reader-profile.php.

## 5. Page rules (all must be true on the built site, each with a test)
Dates and order
- Core4-type timeline (N24 Part 1): dates computed from close date with working days (skip Sat/Sun and the NSE holiday list if present): allotment T+1, refund and credit T+2, listing T+3 (e.g. close 27 Oct → allotment 28, refund 29, credit 29, listing 30 Oct). Never a credit date after listing. Test for every issue: open <= close < allotment <= refund <= credit <= listing. If a field fails the order, hide that row, never print a wrong date.
- Stale text (N24 Part 4, N29 Part 2): no static counts or dates in stored page content. Open-issues page body, upcoming page text and tile come from live data at render time, or the block is removed. Rendered page must never contain a count that differs from its table rows. Upcoming intro sentence reads correctly (no dangling comma, no list after it).
- "data as of" stamp = real feed timestamp in IST; plain words "stale" if older than 24 h.

Lists and tiles (N24 Part 2/3, N24 Part 7, N29 Part 3)
- Open, Upcoming, Recently closed, Listed, Awaiting listing, all four calendar tiles come from ONE list built at render time. Each tile number equals its table row count. SME issues included.
- "Currently open" = open_date <= today <= close_date (IST).
- /recently-closed-ipos/: table of issues with close date before today and listing date today or later / not yet listed. If none: "No recently closed IPOs right now." Test both cases with a fixed clock.
- /listed-ipos/: rows with listing date in the past; if none, one clear line. Test both cases.
- Excluded names (NSE of India, Rays of Belief etc.) never appear on any list.
- Issues closed more than 10 days ago with no listing date are hidden from "Awaiting listing" and reported.

GMP (N26 Part 5, N24 Part 9)
- A zero from "no quote" never prints. Show "No quote yet". Only a real quote with a timestamp may show a number. Hide the GMP history table when it has no real quote.
- Text: "Unofficial GMP, N sources, updated <IST time>".
- GMP page line: "Our GMP was within 10% of listing price for X of Y IPOs" using track_record; hidden when missing.

Core4 / company hub redesign (N24 Part 9) — taxonomy-ipob_ipo.php, mobile first, light and dark mode, existing theme variables, no new libraries:
1. Header: SME or Mainboard badge, status badge from dates, H1, one-line summary built from data (dates, price band, lot, minimum investment = lot x upper price).
2. Dates strip: Open, Close, Allotment, Refund, Credit, Listing as a stepper (vertical on phone), current step highlighted.
3. Key facts grid (2 columns): exchange board, price band, lot size, minimum investment, issue size, fresh issue vs OFS, face value, registrar, lead manager, market maker. Hide empty rows. Never print 0 or a bare dash. Issue size one source everywhere (e.g. 54.82 Cr, not 55.00).
4. Reservation table (Anchor, QIB, NII, Retail, market maker) with % and shares. Hide if no data.
5. GMP box and subscription box (category times when available, else "Bidding data appears after day 1").
6. Allotment box: date, registrar link by name, how to check.
7. About, objects of issue, financials: only if data exists; else "Offer document summary is being prepared" with RHP/DRHP link when the URL exists.
8. Documents: RHP / DRHP / prospectus links (external deep links allowed).
9. FAQ: 5 questions from the data, visible AND in FAQPage JSON-LD (must be identical). "Terms used on this page" strip linking glossary pages (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker).
10. Subscribe box AFTER the dates strip and key facts. Disclaimer block last.
- Schema (Event / FinancialProduct-style JSON-LD) valid. Page under 150 KB.
- Tests: no "0" placeholders, no empty headings, sections hide when data is empty, stepper order, FAQ JSON-LD equals visible FAQ.

Home, archive, glossary, company, sign-in (N27, N28, N29)
- Home: 8-card grid; Open issues shows at least 4 cards when data exists.
- Archive: 12 cards in a 4x3 grid with pagination; card CSS must not be blank (N29 Part 4: category/archive cards were blank in CSS, fix the rule and add a test that the card has a visible title and background in both modes).
- Glossary: term hover tooltip works (Playwright test as in N27); table contrast meets WCAG AA; article audit as listed in N27.
- Company profile block (N27).
- noindex fix for thin pages (hubs rule, N27).
- Sign-in / reader modal (N28 Part 9 / N29 Part 5): logo area shows the "IPO BULLETIN" wordmark like the header, on sign-in AND sign-up.
- Stale cache (N27 Part 10): counters and calendar cache refresh on the same rule as the data.

Accessibility and speed
- Light and dark mode both pass contrast. Page weight under 150 KB for hub pages.

## 6. Plugins
- ipob-glossary 1.1.1 (or higher): 68-term import and dedupe, DefinedTermSet and FAQPage JSON-LD, hover tooltip.
- ipob-hubs 1.3.17 (or higher): IPO hub pages, noindex and thin-hub rules.
- ipob-accounts 1.0.5 (or higher): reader sign-in modal.
- ipob-data 1.2.2 (or higher): section 3.
- ipob-mail: section 7.
- ipob-permalinks: NOT touched.

## 7. Morning Brief timing (N30) — the email must go at 07:30 IST, every day
Problem seen 27 Oct: the Morning Brief arrived about 13:08 IST, while the site promises 07:30 IST.
- Compute the send time with zoneinfo("Asia/Kolkata"): 07:30 IST = 02:00 UTC cron `0 2 * * *` (morning-brief.yml already has this; do not edit the workflow).
- Send window 07:25 to 08:30 IST. One send per IST date (idempotent: a stored sent-date key).
- Retry: an extra cron run at `45 2 * * *` (02:45 UTC = 08:15 IST) sends only if today's send has not happened.
- The email body says the IST time in words.
- Find any naive datetime.now()/date() in the send path and make it IST-aware.
- Tests with a fixed clock: before 07:25 no send, 07:30 send, after send no repeat, retry sends once only when missing.
- Report: the root cause in one paragraph (WordPress timezone setting, UTC use, or GitHub cron delay). Raj will check WordPress Settings > General > Timezone = Mumbai.

## 8. Tests and gates (all must pass; fix tests, not the standard)
- php -l on every file under wp-theme/ipobulletin-v4-409 and every plugin changed.
- PHP tests and the lint gate pointed at the 409 folder: "ALL LINT GATES PASSED".
- Full pytest: `python -m pytest tests -q --ignore=tests/test_entity_extraction.py --ignore=tests/test_thumbnails_v2.py` (no PYTHONUTF8). Last green on the 4.1.x line: 749 passed. Report the new total.
- New fixtures: Core4 open issue, pipeline rows, junk rows, excluded names, empty and non-empty recently-closed and listed lists, fixed clock IST.
- Playwright check for the glossary tooltip and the archive card visibility (desktop and 390 px phone width), screenshots not required.

## 9. Package and report (once)
- Build: wp-theme/ipobulletin-v4-409 version 4.1.17; plugins with bumped versions; FINAL_UPLOAD/*.zip with SHA256SUMS.txt and 00_README_UPLOAD_STEPS.txt. Upload order stays: accounts, data, glossary, hubs, theme (replace), then permalinks last (not in this build).
- n31/REPORT.md with real numbers: rows from API, cleaned, dropped (with reason), merged, pipeline rows, test totals, zip hashes, the Core4 timeline check, the bridge row-count check.
- Push theme/v409-n31. Do NOT push to main. Do NOT edit workflows; Raj runs the build-theme-zip workflow on the branch and downloads the artifact.
- Reply once: head commit, test totals, zip list, the bridge 2-row root cause, and anything from the 4.1.x line you could not port to 4.0.9 with the reason.
