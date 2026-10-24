# ORDER N19 — Final Upload Steps

## Plugin install order (in WP admin > Plugins > Add New > Upload)
1. ipob-accounts 1.0.4              (06_ipob-accounts-1.0.4.zip)
2. ipob-data 1.1.3                  (02_ipob-data-1.1.3.zip)
3. ipob-glossary 1.0.2              (03_ipob-glossary-1.0.2.zip)
4. ipob-hubs 1.3.14                 (01_ipob-hubs-1.3.14.zip) — includes ipob_stock taxonomy slug change "stock" -> "stocks"
5. ipob-permalinks 2.0.0            (05_ipob-permalinks-2.0.0.zip) — URL routing + publisher URL assignment
6. ipobulletin-v4 4.1.6             (04_ipobulletin-v4.1.6.zip) — stock template, trust pages, Article JSON-LD

## Post-install steps
1. Go to Settings > Permalinks and click "Save Changes" (flush rewrite rules).
2. Run `python tools/seo_lint.py` to generate seo_scores.csv.
3. Run `python tools/seo_internal_links.py` to generate internal_links.json.
4. Run `python tools/seo_cannibalisation.py` to generate cannibalisation_report.csv.
5. Upload ipob_post_url_map via: wp option update ipob_post_url_map_v2 "$(cat n19/post_classification.csv | python -c '...')" 
   (use tools/wp_permalink_import.py if available).
6. Verify: curl -s https://ipobulletin.com/stocks/oil-india/ returns 200.

## Smoke test URLs
- https://ipobulletin.com/stocks/oil-india/              (stock hub)
- https://ipobulletin.com/ipo/fusion-cx-ipo/             (IPO hub)
- https://ipobulletin.com/glossary/grey-market-premium/  (glossary)
- https://ipobulletin.com/about/                        (trust page)
- https://ipobulletin.com/disclaimer/                   (trust page)
- https://ipobulletin.com/privacy/                      (trust page)
- https://ipobulletin.com/contact/                      (trust page)

## SHA256 checksums
See FINAL_UPLOAD/SHA256SUMS.txt for file hashes.

## Files in this package
