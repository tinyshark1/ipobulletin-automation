UPLOAD STEPS - checked by Antigravity on 27 Oct 2026 (N31: theme 4.1.17 from 4.0.9 design, hubs 1.3.17, data 1.2.3, accounts 1.0.6, glossary 1.1.1, permalinks 2.0.0; ipob-mail 2.0.6 already active on live site)
========================================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.6.zip   (reader sign-in modal displays brand lockup: logo icon + "IPO Bulletin" wordmark in light and dark mode)
2. 02_ipob-data-1.2.3.zip       (rejects silent truncation, verifies database option commit, passes stored row counts in response)
3. 03_ipob-glossary-1.1.1.zip   (68 terms, tooltips with WCAG AA contrast, JSON-LD schemas)
4. 01_ipob-hubs-1.3.17.zip      (IPO hub pages, thin-hub rules, noindex handling)
5. 04_ipobulletin-v4.1.17.zip   (WP Admin > Appearance > Themes > Upload Theme > Replace active with uploaded:
                                - 4.0.9 design lineage preserved with modern 4.1.x data backend
                                - Core4 company hub redesign with date stepper, key facts grid, JSON-LD FAQ
                                - Strips 49KB stale editor HTML at render time on /upcoming-ipos/
                                - Displays live open issues banner: "N issues open for bidding today (DD Mon YYYY, IST)"
                                - /recently-closed-ipos/ shows feed timestamp in IST and marks stale when > 24h
                                - Category and archive cards fix: eliminates nested <a> tags and research-card clipping, guarantees >= 4.5:1 AA contrast)
6. 05_ipob-permalinks-2.0.0.zip (HELD: only upload when explicitly instructed)

NOTE ON MAIL PLUGIN:
- The live site already runs ipob-mail 2.0.6 (from origin/main). 07_ipob-mail-1.9.1.zip has been removed as it was older and must not be uploaded.

POST-UPLOAD VERIFICATION
1. Verify /wp-json/ipob/v1/ipo-data returns full 53+ rows without silent drops.
2. Check /upcoming-ipos/ in private tab:
   - Header shows live open bidding count and IST date
   - Zero occurrences of legacy KPI grid or stale dates
3. Check /recently-closed-ipos/:
   - Shows "data as of <feed timestamp> IST"
   - Issues closed within 30 days and not listed appear cleanly
4. Check /category/ipo-news-analysis/ and /category/ipo-guides/:
   - Archive cards display readable titles and thumbnails with high contrast
   - No blank cards at 70% desktop zoom or mobile 390px
5. Click "Reader Sign In":
   - Modal header displays both logo icon AND wordmark ("IPO" in white/main + "Bulletin" in teal)
6. Purge LiteSpeed Cache (LiteSpeed Cache > Purge All).
