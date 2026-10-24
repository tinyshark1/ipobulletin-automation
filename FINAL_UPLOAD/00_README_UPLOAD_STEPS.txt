IPO BULLETIN - UPLOAD STEPS (about 10 minutes, do them in this order)
Build: N18 Stage 5 final (0a987c6 + Part 0 version bumps)

BEFORE YOU START
- Take a backup: your host's one-click backup or the plugin "UpdraftPlus" -> Backup now.
- Do not skip a step: each one depends on the previous.

STEP 1 - the hub fix (most important)
1. WordPress admin -> Plugins -> Add New -> Upload Plugin.
2. Choose 01_ipob-hubs-1.3.13.zip -> Install Now -> "Replace current with uploaded" -> Activate.
3. Check: open https://ipobulletin.com/ipo/core4-engineers-ipo/ - it must now show tabs (Details, Timeline, GMP...).

STEP 2 - the data plugin
1. Plugins -> Add New -> Upload Plugin -> 02_ipob-data-1.1.3.zip -> Replace current -> Activate.
2. Check: in the browser, view the page source of the Core4 hub and search for "ipob-hub-tabs". If it is there, the
   theme template is being used. The response header X-IPOB-Template should say taxonomy-ipob_ipo.php.

STEP 3 - the glossary plugin
1. Plugins -> Add New -> Upload Plugin -> 03_ipob-glossary-1.0.1.zip -> Replace current -> Activate.
2. Check: open https://ipobulletin.com/glossary/ - the A-Z index must load.

STEP 4 - the theme
1. Appearance -> Themes -> Add New -> Upload Theme -> 04_ipobulletin-v4.1.5.zip -> Activate.
2. This is the FINAL build (not a preview). LiteSpeed Cache -> Toolbox -> Purge All, then Purge Opcode Cache if that button exists.

STEP 5 - purge and looking-glass check
1. Open https://ipobulletin.com/?nocache=1 and confirm the homepage loads normally.
2. Open https://ipobulletin.com/open-ipos/ and https://ipobulletin.com/recently-closed-ipos/ .
3. If a page is still broken after the purge, tell Hermes the URL and what you see - do not re-upload twice.

5-MINUTE SMOKE TEST (tick each one)
[ ] Homepage: click a company name - it opens that company's /ipo/<name>-ipo/ page, not a list page.
[ ] Core4 hub: tabs visible, key facts filled, timeline has entries, "What will it cost me?" shows a rupee amount.
[ ] /open-ipos/: the counter matches the number of rows and Core4 is listed there.
[ ] /recently-closed-ipos/: the page loads with columns and every company name is a link.
[ ] /ipo/core4-engineers-ipo/ returns 200 and /ipo/core4-engineers-sme-ipo/ redirects to it.
[ ] Hub H1 has no "IPO IPO" duplication.
[ ] /listed-ipos/ shows listing price and gain columns.
[ ] /glossary/ uses the glossary template (A-Z index, not archive).

IF SOMETHING FAILS
- White screen: rename the theme folder back to the previous one over FTP/SFTP, then tell Hermes.
- Hub page still shows the old layout: step 1 probably did not replace the plugin - repeat step 1.
- Nothing changed anywhere: the page cache is still serving - purge again and open with ?nocache=1.

SHA256 checksums:
01_ipob-hubs-1.3.13.zip        43b3769cd5fe5f6feb960bc80cba38e1c82125b945cde492918834a95e0ae171
02_ipob-data-1.1.3.zip         bf10774b01920eb0ed930e5d689ab4d8016d55b6e420a3d8e77bef001a2f4f83
03_ipob-glossary-1.0.1.zip     9c1563d11a2e46c05f61dba837971458aea4e93193fd28e4f1d3c915b752c6ed
04_ipobulletin-v4.1.5.zip      047163a2e8954918b36921a7ceac2a8be8c6a08ccb18c4dc3a28e225ea2bf315
