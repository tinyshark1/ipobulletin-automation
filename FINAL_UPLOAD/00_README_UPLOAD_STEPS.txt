IPO BULLETIN RELEASE N35 — UPLOAD & DEPLOYMENT INSTRUCTIONS
Generated: 2026-10-31
Target Base: theme/v409-n31 -> theme/v409-n35

RELEASE PACKAGES IN FINAL_UPLOAD/
--------------------------------------------------------------------------------
01_ipob-hubs-1.3.18.zip               - Plugin: Entity Hubs (A2 IST timezone fixes)
02_ipob-data-1.2.4.zip                - Plugin: Data Bridge (A3 listing fields preservation)
03_ipob-glossary-1.1.3.zip            - Plugin: Glossary (A8 68/68 SEO title & meta desc)
04_ipobulletin-v4-409-4.1.19.zip      - Theme: PRIMARY installed theme (inner folder ipobulletin-v4-409)
04b_ipobulletin-v4-4.1.19.zip         - Theme: Backup/alias theme (inner folder ipobulletin-v4)
05_ipob-permalinks-2.0.0.zip          - Plugin: Permalinks (unchanged)
06_ipob-accounts-1.0.6.zip            - Plugin: Accounts (unchanged)

EXACT UPLOAD ORDER (PLUGINS FIRST, THEN THEME, THEN PURGE CACHE)
--------------------------------------------------------------------------------
1. Upload & Replace Plugins in WP Admin -> Plugins -> Add New -> Upload Plugin:
   a) 01_ipob-hubs-1.3.18.zip       (Select 'Replace current with uploaded')
   b) 02_ipob-data-1.2.4.zip        (Select 'Replace current with uploaded')
   c) 03_ipob-glossary-1.1.3.zip    (Select 'Replace current with uploaded')

2. Upload & Replace Theme in WP Admin -> Appearance -> Themes -> Add New -> Upload Theme:
   a) 04_ipobulletin-v4-409-4.1.19.zip
      * Primary active theme on production is slug 'ipobulletin-v4-409'.
      * Select 'Replace current with uploaded'.
   b) (Optional) 04b_ipobulletin-v4-4.1.19.zip if fallback slug is kept.

3. Purge Caches & Verify:
   a) Purge object cache / transients in WordPress.
   b) Purge Cloudflare / CDN edge cache.
   c) Verify ticker and pulse box show 'Last close, 30 Oct' with real close numbers.
   d) Verify /listed-ipos/ displays debut prices and honest updating states.
   e) Verify /gmp-updates/ shows no ungrounded banner and honest status badges.
   f) Verify company page (/ipo/edelalts-ipo/) correctly shows 'EAAA' acronyms and matches API.
--------------------------------------------------------------------------------
