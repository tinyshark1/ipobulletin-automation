UPLOAD STEPS - checked by Hermes on 26 Oct 2026 (N28: theme 4.1.15, hubs 1.3.17, data 1.2.2, accounts 1.0.5, glossary 1.1.1)
==================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.5.zip   (reader sign-in modal replaces 'IB' text tile with IPO Bulletin brand logo)
2. 02_ipob-data-1.2.2.zip       (page cache purge hooks on data push & short Cache-Control header)
3. 03_ipob-glossary-1.1.1.zip   (hydrates dictionary & fixes viewport tooltip preview)
4. 01_ipob-hubs-1.3.17.zip     (official documents table & JSON-LD DigitalDocument schema)
Then the theme: Appearance > Themes > Add New > Upload Theme:
5. 04_ipobulletin-v4.1.15.zip   (choose "Replace current with uploaded" - home open cards fill, archive 12-grid, documents block)

DO NOT UPLOAD OR ACTIVATE YET
- 05_ipob-permalinks-2.0.0.zip  changes every post URL. It is the LAST step and waits until Claude says so.
  (Its AIOSEO title/description fallback also comes with it, so that waits too.)

AFTER THE UPLOADS
1. Settings > Permalinks > click "Save Changes" once (refreshes the rules).
2. Glossary: any WP admin page now shows a blue box "IPO Bulletin Glossary" at the top. Click its "Import glossary terms" button once if terms need resync.
3. Clear LiteSpeed Cache (LiteSpeed Cache > Toolbox > Purge All).

5-MINUTE CHECK (tell Claude any item that fails)
- Home page: "Current Open Public Issues" renders compact card grid (4 col desktop, 2 col tablet, 1 col phone) with min 4 cards filling soonest upcoming under "Opening soon" chip: https://ipobulletin.com/
- /upcoming-ipos/ & /ipo-calendar/: strictly upcoming issues in upcoming, listed entities (SMC, Zetwerk, NSE) never appear under upcoming, counters match rows exactly
- Hub pages (e.g. /ipo/core4-engineers-ipo/): "Official Filings & Regulatory Documents" section lists verified PDF links (target="_blank" rel="nofollow noopener") and builds DigitalDocument JSON-LD schema
- Reader sign-in modal: click "Sign in" in header - modal shows IPO Bulletin logo image, no "IB" tile
- Archive & search pages (e.g. /category/market-analysis/, /category/ipo-guides/, search): 12 cards/page (4x3 desktop, 3 tablet-lg, 2 tablet, 1 phone) with numbered pagination (Previous / 1 2 3 ... / Next)
- No "critical error" message anywhere

IF ANYTHING BREAKS
Re-upload the previous theme/plugin zips from the _old folder, or restore the UpdraftPlus backup.

CHECKSUMS
SHA256SUMS.txt lists a hash for each file. Compare with: Get-FileHash <file> in PowerShell.
