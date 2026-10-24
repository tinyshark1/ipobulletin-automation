UPLOAD STEPS - checked by Claude on 25 Oct 2026 (N21 package)
=================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.4.zip
2. 02_ipob-data-1.1.3.zip
3. 03_ipob-glossary-1.0.3.zip   (contains the 51 glossary terms)
4. 01_ipob-hubs-1.3.14.zip
Then the theme: Appearance > Themes > Add New > Upload Theme:
5. 04_ipobulletin-v4.1.7.zip    (choose "Replace current with uploaded"; this one fixes a PHP error present in v4.1.4 to v4.1.6)

DO NOT UPLOAD OR ACTIVATE YET
- 05_ipob-permalinks-2.0.0.zip  changes every post URL. It is the LAST step and waits until Claude says so.
  (Its AIOSEO title/description fallback also comes with it, so that waits too.)

AFTER THE UPLOADS
1. Settings > Permalinks > click "Save Changes" once (refreshes the rules).
2. Glossary: any WP admin page now shows a blue box "IPO Bulletin Glossary" at the top. Click its "Import glossary terms" button once. The box then says "Last run: N created, N updated, N skipped" (about 51 in total).
3. Clear LiteSpeed Cache (LiteSpeed Cache > Toolbox > Purge All).

5-MINUTE CHECK (tell Claude any item that fails)
- Home page loads: https://ipobulletin.com/
- https://ipobulletin.com/glossary/ lists the terms; https://ipobulletin.com/glossary/gmp/ opens and shows FAQs
- One IPO page opens, for example https://ipobulletin.com/ipo/core4-engineers-ipo/ (old -sme- link should forward to it)
- /open-ipos/ and /listed-ipos/ load
- No "critical error" message anywhere

IF ANYTHING BREAKS
Re-upload the previous theme/plugin zips from the old folder, or restore the UpdraftPlus backup.

CHECKSUMS
SHA256SUMS.txt lists a hash for each file. Compare with: Get-FileHash <file> in PowerShell.
