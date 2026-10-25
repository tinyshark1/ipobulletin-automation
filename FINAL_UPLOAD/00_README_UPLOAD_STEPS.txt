UPLOAD STEPS - checked by Hermes on 26 Oct 2026 (N27: theme 4.1.14, hubs 1.3.16, data 1.2.1, glossary 1.1.1)
==================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.4.zip
2. 02_ipob-data-1.2.1.zip
3. 03_ipob-glossary-1.1.1.zip   (hydrates dictionary & fixes viewport tooltip preview)
4. 01_ipob-hubs-1.3.16.zip     (updated indexing rule: indexable with dates/price band/about block)
Then the theme: Appearance > Themes > Add New > Upload Theme:
5. 04_ipobulletin-v4.1.14.zip   (choose "Replace current with uploaded" - home 8-card grid, calendar fix, company profile & AA contrast)

DO NOT UPLOAD OR ACTIVATE YET
- 05_ipob-permalinks-2.0.0.zip  changes every post URL. It is the LAST step and waits until Claude says so.
  (Its AIOSEO title/description fallback also comes with it, so that waits too.)

AFTER THE UPLOADS
1. Settings > Permalinks > click "Save Changes" once (refreshes the rules).
2. Glossary: any WP admin page now shows a blue box "IPO Bulletin Glossary" at the top. Click its "Import glossary terms" button once if terms need resync.
3. Clear LiteSpeed Cache (LiteSpeed Cache > Toolbox > Purge All).

5-MINUTE CHECK (tell Claude any item that fails)
- Home page loads with 8 balanced research cards: https://ipobulletin.com/
- /ipo-calendar/ shows strictly upcoming issues in upcoming, listed in listed, and counters match table rows
- Hub pages (e.g. /ipo/core4-engineers-ipo/, /ipo/tonbo-ipo/) are indexable (no 'noindex' tag) and render the Company Profile block
- Glossary hover card appears smoothly on term links and allows tap on mobile / focus on keyboard
- Table headers ("What will it cost me?" and article tables) are clearly visible with AA contrast
- No "critical error" message anywhere

IF ANYTHING BREAKS
Re-upload the previous theme/plugin zips from the _old folder, or restore the UpdraftPlus backup.

CHECKSUMS
SHA256SUMS.txt lists a hash for each file. Compare with: Get-FileHash <file> in PowerShell.
