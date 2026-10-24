# ORDER N20/N21 — Final Upload Steps

## Plugin install order (in WP admin > Plugins > Add New > Upload)

1. ipob-accounts 1.0.4              (06_ipob-accounts-1.0.4.zip)
2. ipob-data 1.1.3                  (02_ipob-data-1.1.3.zip)
3. ipob-glossary 1.0.3              (03_ipob-glossary-1.0.3.zip) — includes data/glossary_terms.json
4. ipob-hubs 1.3.14                 (01_ipob-hubs-1.3.14.zip) — includes ipob_stock taxonomy slug change "stock" -> "stocks"
5. ipob-permalinks 2.0.0            (05_ipob-permalinks-2.0.0.zip) — URL routing + publisher URL assignment + AIOSEO fallback
6. ipobulletin-v4 4.1.7             (04_ipobulletin-v4.1.7.zip) — stock template, trust pages, Article JSON-LD, FAQPage JSON-LD

## Post-install steps

1. Go to Settings > Permalinks and click "Save Changes" (flush rewrite rules).
2. Upload `ipob_post_url_map_v2` option from `n19/post_classification.csv` (or use the admin Import button in ipob-permalinks Tools page).
3. Run `python tools/seo_lint.py` to generate `n20/seo_lint_results.csv`.
4. Run `python tools/seo_backfill.py` to generate `content/seo_backfill.csv` and `content/aioseo_inferred_map.json`.
5. Verify: `curl -s https://ipobulletin.com/stocks/oil-india/` returns 200.

## Smoke test (5-minute checklist)

After installing + activating ALL plugins (except permalinks — see below):

- [ ] Site home loads: `https://ipobulletin.com/`
- [ ] `/glossary/` lists 51 terms
- [ ] `/glossary/gmp/` shows FAQs (FAQPage JSON-LD)
- [ ] One IPO hub loads: `https://ipobulletin.com/ipo/fusion-cx-ipo/`
- [ ] `/stocks/` route returns 200 (not 404) — once permalinks is activated

## IMPORTANT: ipob-permalinks v2 must NOT be activated until Raj says so

It is the LAST step. It changes ALL post URLs (301 redirects from old to new),
flushes rewrite rules, and assigns new URLs at publish time. Activating it
before all other plugins and the URL map are ready will cause 404s.

## AIOSEO setup

The site uses AIOSEO (not Yoast). `seo_backfill.py` writes NO Yoast meta and
NO SQL. Instead, `ipob-permalinks.php` section A registers two filter-based fallbacks:
- `aioseo_title` — supplies inferred title when AIOSEO's title is empty or equals the raw post title
- `aioseo_description` — supplies inferred description when AIOSEO's description is empty

Both filter names verified from official AIOSEO docs:
- https://aioseo.com/docs/aioseo_title/
- https://aioseo.com/docs/aioseo_description/

Human-set titles/descriptions are never overridden.

## SHA256 checksums

See `FINAL_UPLOAD/SHA256SUMS.txt` for file hashes (7 entries, no self-reference).

## Files in this package

- `FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt` — this file
- `FINAL_UPLOAD/01_ipob-hubs-1.3.14.zip`
- `FINAL_UPLOAD/02_ipob-data-1.1.3.zip`
- `FINAL_UPLOAD/03_ipob-glossary-1.0.3.zip` (includes data/glossary_terms.json)
- `FINAL_UPLOAD/04_ipobulletin-v4.1.7.zip`
- `FINAL_UPLOAD/05_ipob-permalinks-2.0.0.zip` (with AIOSEO fallback filters)
- `FINAL_UPLOAD/06_ipob-accounts-1.0.4.zip`
- `FINAL_UPLOAD/SHA256SUMS.txt`
- `FINAL_UPLOAD/_old/` — previous versions archived
