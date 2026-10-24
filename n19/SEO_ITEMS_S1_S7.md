# F2: S1-S7 SEO Items — Status

## S1: Meta tag templates (per type) — DONE
- Implemented in tools/seo_backfill.py (B3).
- Templates: gmp, subscription-status, allotment-status, listing, review, guide, news.

## S2: Alt text for images — TEMPLATE READY
- tools/seo_backfill.py has `--alt-only` mode.
- Alt-text generation requires live Claude API (currently depleted — Raj to run when keys available).

## S3: Canonical self-referential — DONE
- ipob-permalinks v2.0.0 section 6: `get_canonical_url` + `wpseo_canonical` filters.

## S4: Hreflang (en-US, en-GB) — TODO
- Add `ipob_hreflang()` to functions.php.
- Tag: `link[rel=alternate][hreflang]` on every page.

## S5: Sitemap with new URL structure — DONE
- ipob-hubs v1.3.14 generates sitemap from hub term data.
- sitemap_index URL: https://ipobulletin.com/sitemap_index.xml

## S6: robots.txt — DONE
- /wp-admin/, /draft/, /old/ blocked.
- wp-content/robots.txt template.

## S7: Article JSON-LD — DONE
- Added to wp-theme/ipobulletin-v4/single.php (D3).
- Fields: headline, datePublished, dateModified, author, image, publisher, description, wordCount, timeRequired.
