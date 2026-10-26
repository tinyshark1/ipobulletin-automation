# ORDERS FOR ANTIGRAVITY — N31: put all our fixes into the 4.0.9 look. Claude, 27 Oct 2026

Branch: theme/v409-fixes (already pushed; head has the 4.0.9 source in wp-theme/ipobulletin-v4-409/).
Start from that branch. Do NOT touch wp-theme/ipobulletin-v4/ (that is the 4.1.x line, keep it as reference).
NO-DECISION RULE: ask nothing, finish everything, report once. Never merge. Never touch the live site, WordPress admin, secrets or workflows.

## Goal
Raj likes the 4.0.9 look ("the post and all the boxes the way I wanted it is"). Result: wp-theme/ipobulletin-v4-409 keeps the 4.0.9 layout, CSS and boxes, and carries every data, bug and page fix made since 4.0.9 (N23 to N30 work, theme 4.1.x line). Version becomes 4.1.17-409 style.css header "Version: 4.1.17" with a note "Based on 4.0.9 design".

## What to port (from wp-theme/ipobulletin-v4, the 4.1.x line, to the 409 folder)
1. New pages that 4.0.9 lacks: page-about.php, page-contact.php, page-disclaimer.php, page-news.php, page-privacy.php, page-recently-closed-ipos.php, page-terms.php, glossary-index.php, single-ipob_term.php, taxonomy-ipob_stock.php. Copy them, then restyle only their wrapper to the 4.0.9 CSS classes.
2. Data and logic files that differ (Older/changed): inc/class-ipo-data.php, functions.php, front-page.php, index.php, page-ipo-calendar.php, page-open-ipos.php, page-upcoming-ipos.php, page-listed-ipos.php, page-gmp-tracker.php, page-gmp-updates.php, page-check-allotment.php, archive.php, single.php, taxonomy-ipob_ipo.php, taxonomy-ipo.php, header.php, footer.php, sidebar.php, search.php, 404.php, page-reader-profile.php. Take the 4.1.x logic; keep 4.0.9 markup and classes where the design differs.
3. Bug fixes already decided (must be present and tested): Core4 timeline order (open <= close < allotment <= refund <= credit <= listing, else hide the row); /recently-closed-ipos/ and /listed-ipos/ show a table or one clear sentence; /open-ipos/ and /ipo-calendar/ counts come from one list at render time; "No quote yet" instead of a zero GMP; pipeline rows only in the collapsed "Pipeline (dates not announced)" block, never counted in tiles; stale-text removal on the open page; home 8-card grid and archive 12-card 4x3 with pagination; sign-in logo shows the IPO BULLETIN wordmark.
4. The bridge: the theme reads /wp-json/ipob/v1/ipo-data as it does in 4.1.x. Do not change the bridge contract.
5. Keep assets/ from 409. Add any new image only if it is already in the 4.1.x assets folder.

## Tests and checks (all must pass before you report)
- php -l on every file in wp-theme/ipobulletin-v4-409 (the build workflow runs this too).
- Existing PHP tests and the lint gate, pointed at the 409 folder, plus new tests for items 3 above (fixed clock, Core4 fixture, empty-list messages, tile equals table rows).
- Full pytest (no PYTHONUTF8). Report the numbers.

## Report (once)
Head commit, test totals, a list of pages ported, and anything from 4.1.x you could NOT port to 4.0.9 with the reason. Do not make the build zip yourself; Raj runs the build-theme-zip workflow on the branch and downloads the artifact from GitHub.
