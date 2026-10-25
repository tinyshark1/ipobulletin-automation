UPLOAD STEPS - checked by Hermes on 26 Oct 2026 (N29: theme 4.1.16, hubs 1.3.17, data 1.2.3, accounts 1.0.6, glossary 1.1.1, permalinks 2.0.0)
==================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 02_ipob-data-1.2.3.zip       (rejects silent truncation, verifies database option commit, passes stored row counts in response)
2. 06_ipob-accounts-1.0.6.zip   (reader sign-in modal displays brand lockup: logo icon + "IPO Bulletin" wordmark in light and dark mode)
3. 04_ipobulletin-v4.1.16.zip   (WP Admin > Appearance > Themes > Upload Theme > Replace active with uploaded:
                               - Strips 49KB stale editor HTML at render time on /upcoming-ipos/
                               - Displays live open issues banner: "N issues open for bidding today (DD Mon YYYY, IST)"
                               - /recently-closed-ipos/ shows feed timestamp in IST and marks stale when > 24h
                               - Category and archive cards fix: eliminates nested <a> tags and research-card clipping, guarantees >= 4.5:1 AA contrast)

POST-UPLOAD VERIFICATION
1. Verify /wp-json/ipob/v1/ipo-data returns full 54+ rows without silent drops.
2. Check /upcoming-ipos/ in private tab:
   - Header shows live open bidding count and IST date
   - Zero occurrences of "25 Oct 2026" or legacy KPI grid
3. Check /recently-closed-ipos/:
   - Shows "data as of <feed timestamp> IST"
   - Issues closed within 30 days and not listed appear
4. Check /category/ipo-news-analysis/ and /category/ipo-guides/:
   - Archive cards display readable titles and thumbnails with high contrast
   - No blank cards at 70% desktop zoom
5. Click "Reader Sign In":
   - Modal header displays both logo icon AND wordmark ("IPO" in white/main + "Bulletin" in teal)
6. Purge LiteSpeed Cache (LiteSpeed Cache > Purge All).
