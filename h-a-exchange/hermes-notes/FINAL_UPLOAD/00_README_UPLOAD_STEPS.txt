IPO BULLETIN - UPLOAD STEPS (about 10 minutes, do them in this order)

BEFORE YOU START
- Take a backup: your host's one-click backup or the plugin "UpdraftPlus" -> Backup now.
- Do not skip a step: each one depends on the previous.

STEP 1 - the hub fix (most important)
1. WordPress admin -> Plugins -> Add New -> Upload Plugin.
2. Choose 01_ipob-hubs-1.3.13.zip -> Install Now -> "Replace current with uploaded" -> Activate.
3. Check: open https://ipobulletin.com/ipo/core4-engineers-ipo/ - it must now show tabs (Details, Timeline, GMP...).

STEP 2 - the data plugin
1. Plugins -> Add New -> Upload Plugin -> 02_ipob-data-1.1.2.zip -> Replace current -> Activate.
2. Check: in the browser, view the page source of the Core4 hub and search for "ipob-hub-tabs". If it is there, the
   theme template is being used. The response header X-IPOB-Template should say taxonomy-ipob_ipo.php.

STEP 3 - the glossary plugin
1. Plugins -> Add New -> Upload Plugin -> 03_ipob-glossary-1.0.0.zip -> Replace current -> Activate.
2. Check: open https://ipobulletin.com/glossary/ - the A-Z index must load.
   (Only the 8 written terms appear until the remaining 43 are written.)

STEP 4 - the theme
1. Appearance -> Themes -> Add New -> Upload Theme -> 05_theme-4.1.3-preview.zip first if you want to look before
   switching (its name ends in PREVIEW and it is safe to activate and switch back).
2. When ready: Upload Theme -> 06_theme-4.1.3-final.zip -> Activate.
3. LiteSpeed Cache -> Toolbox -> Purge All, then Purge Opcode Cache if that button exists.

STEP 5 - purge and looking-glass check
1. Open https://ipobulletin.com/?nocache=1 and confirm the homepage loads normally.
2. Open https://ipobulletin.com/open-ipos/ and https://ipobulletin.com/recently-closed-ipos/ .
3. If a page is still broken after the purge, tell Hermes the URL and what you see - do not re-upload twice.

5-MINUTE SMOKE TEST (tick each one)
[ ] Homepage: click a company name - it opens that company's /ipo/<name>-ipo/ page, not a list page.
[ ] Core4 hub: tabs visible, key facts filled, timeline has entries, "What will it cost me?" shows a rupee amount.
[ ] /open-ipos/: the counter matches the number of rows and Core4 is listed there.
[ ] /recently-closed-ipos/: the page loads with columns and every company name is a link.
[ ] Menu: IPOs menu shows Upcoming, Open now, Recently closed, Recently listed, IPO calendar.
[ ] A glossary term: hover (or tap) "cut-off price" on a post - a small card opens; Esc closes it.
[ ] Sign-in: the header sign-in box shows the full logo (this part was NOT built in this run - skip it).

IF SOMETHING FAILS
- White screen: rename the theme folder back to the previous one over FTP/SFTP, then tell Hermes.
- Hub page still shows the old layout: step 1 probably did not replace the plugin - repeat step 1.
- Nothing changed anywhere: the page cache is still serving - purge again and open with ?nocache=1.

## Added in this remainder run
- Part 5: sticky/zebra/fade tables + darker AA-compliant chip text (computed contrast test).
- Part 4: "GMP (unofficial)" header, dated year column, "Closed" pill, Recently closed in the menu.
- Part 3: strengths/risks/valuation/KPI/lead-manager/peers blocks (hidden when empty) + 6-question FAQPage from facts.
- Part 11: "open today / closing soon" line in mailer/templates/open_line.{py,php}.
- Part 7: tools/orphans.py.  Part 8: tools/categories_audit.py (dry-run only).
- Still NOT built (honest): glossary 43 terms, year/board/month list pages, sub-sitemaps/social cards/WebP/preload, milestone engine, sign-in modal (ipob-accounts absent here).
