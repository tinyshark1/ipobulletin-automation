UPLOAD STEPS - checked by Antigravity on 30 Oct 2026 (N33: theme 4.1.18 from 4.0.9 design, glossary 1.1.2, accounts 1.0.6, data 1.2.3, hubs 1.3.17, permalinks 2.0.0; ipob-mail 2.0.6 active on live site)
========================================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.6.zip   (reader sign-in modal displays brand lockup: logo icon + "IPO Bulletin" wordmark in light and dark mode)
2. 02_ipob-data-1.2.3.zip       (rejects silent truncation, verifies database option commit, passes stored row counts in response)
3. 03_ipob-glossary-1.1.2.zip   (first-mention auto-linking for acronyms GMP, ASBA, RHP, DRHP; cap 10; skips buttons/headings/links/code/own page; hover/focus/tap preview card; resilient seed dictionary hydration)
4. 01_ipob-hubs-1.3.17.zip      (IPO hub pages, thin-hub rules, noindex handling)
5. 04_ipobulletin-v4.1.18.zip   (WP Admin > Appearance > Themes > Upload Theme > Replace active with uploaded:
                                - 4.0.9 design lineage preserved with modern 4.1.x data backend
                                - Terms used on this page: links real ipob_term pages (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker); hides if none
                                - Documents block: official RHP/DRHP filings merged from hub documents & bridge rows with safe external links (rel noopener)
                                - Subscription box: eliminates bare dash, shows "Bidding data appears after day 1" when pending, shows real bidding when open
                                - Removes stray "SI" chip from above Lot calculator at source
                                - Term pages include "Mentioned in" coverage list
                                - Category and archive cards fix: eliminates nested <a> tags and research-card clipping, guarantees >= 4.5:1 AA contrast)
6. 05_ipob-permalinks-2.0.0.zip (HELD: only upload when explicitly instructed)

NOTE ON MAIL PLUGIN:
- The live site already runs ipob-mail 2.0.6 (from origin/main). 07_ipob-mail-1.9.1.zip has been removed as it was older and must not be uploaded.

POST-UPLOAD VERIFICATION
1. Verify /wp-json/ipob/v1/ipo-data returns full 53+ rows without silent drops.
2. Check single posts (e.g. /johnsoncab-electricals-ipo-issue-size/):
   - "GMP", "lot size", and "ASBA" show subtle dotted underline
   - Hovering or tapping shows instant preview tooltip with definition and link
   - Pressing Esc closes tooltip
3. Check company pages (e.g. /ipo/sfc-environmental-technologies-ipo/):
   - Subscription box shows "Bidding data appears after day 1" (no bare dash)
   - "Terms used on this page" strip renders with clickable chips linking to glossary
   - Documents block renders with official filings and safe download links
   - Above the Lot calculator, zero stray "SI" chip
4. Click "Reader Sign In":
   - Modal header displays both logo icon AND wordmark ("IPO" in white/main + "Bulletin" in teal)
5. Purge LiteSpeed Cache (LiteSpeed Cache > Purge All).
