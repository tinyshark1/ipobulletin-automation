# PERMALINK_RUNBOOK_v2.md

## N19 URL Structure v2 — Operational Guide

### 1. URL Patterns

After migration, live posts resolve to one of these paths:

```
/ipo/<hub-slug>/<type>/            IPO hub + post type landing page
/stocks/<hub-slug>/<post-slug>/    Listed company stock landing + post
/index/<hub-slug>/<post-slug>/      Market index landing + post
/news/<post-slug>/                  No-company news
```

`<type>` ∈ { `gmp`, `subscription-status`, `allotment-status`, `listing`, `review`, `guide`, `news` }

### 2. Classification Pipeline (A1 + A5)

```
Post title  →  tools/classify_posts.py  (keyword exact-match + Claude fallback)
                │
                ├── exact-match on hub term aliases → company + confidence
                └── no match → Claude 3.5 Sonnet → company + type + confidence
                │
                └── confidence < 0.8  OR  no company  →  /news/<slug>/
                    confidence ≥ 0.8  AND  company match  →  /ipo/<slug>/<type>/
                                                             /stocks/<slug>/<post-slug>/
                                                             /index/<slug>/<post-slug>/
```

Output: `n19/post_classification.csv`
Columns: `post_id, old_url, company, stock_slug, type, new_url, confidence, rule`

### 3. WordPress Integration (A3 + A5-PHP)

The `ipob-permalinks` v2.0.0 plugin intercepts every `post_link`:
1. Loads `ipob_post_url_map` option (JSON: `post_id → new_url`).
2. If the post_id is in the map, returns the new URL.
3. The import step populates this map from `n19/post_classification.csv`.

**Publisher URL assignment (A5-PHP):** On `save_post`, the plugin calls
`ipob_classify_title_for_publish()` — a PHP shim that mirrors the Python
classifier using the same company-alias regex stored in the
`ipob_company_aliases` option. New posts get a draft URL before first save.

### 4. Import Command

```bash
cd /path/to/wp
wp post update $(cat n19/post_classification.csv | tail -n +2 | awk -F, '{print $1}') --post_name=""
python tools/wp_permalink_import.py  # pushes CSV to wp_options.ipob_post_url_map
```

### 5. Redirect Rules (.htaccess)

The v2.0.0 plugin adds 301 redirects for the old structure:

```apache
# Old category-based URLs → new structure
RewriteRule ^ipo-news-analysis/(.*)$ /ipo/$1 [R=301,L]
RewriteRule ^ipo-market-data/(.*)$ /news/$1 [R=301,L]
RewriteRule ^ipo-listing-gains/(.*)$ /news/$1 [R=301,L]
RewriteRule ^ipo-subscription-status/(.*)$ /news/$1 [R=301,L]
RewriteRule ^latest/(.*)$ /news/$1 [R=301,L]
RewriteRule ^all-news/(.*)$ /news/$1 [R=301,L]
# Category base removal
RewriteRule ^category/(.*)$ /$1 [R=301,L]
```

### 6. Collision Resolution

If two posts map to the same URL path, the second gets a `-2` suffix:

```
/ipo/fusion-cx-ipo/allotment-status/       (first post)
/ipo/fusion-cx-ipo/allotment-status-2/      (collision)
```

This is handled in `classify_posts.py::build_new_url()` and mirrored in PHP.

### 7. Edge Cases

| Case | Handling |
|------|----------|
| Post has no company match, confidence < 0.8 | → `/news/<slug>/` |
| Company matched but post type = `news` | → `/<type>/<slug>/` (e.g. `/stocks/<slug>/news/`) |
| Deleted company hub term | Post falls back to `/news/` on next re-classification |
| URL changes after re-publish | 301 from old URL registered in `ipob_redirect_map` option |

### 8. Rollback

To revert permalinks to the old category-based structure:
1. Deactivate `ipob-permalinks` v2.0.0.
2. Activate the pre-N19 backup (stored in `ipob-permalinks-backup.zip`).
3. The old `post_link` filter is restored automatically.

### 9. Verification Checklist

After a deployment with permalink changes:

- [ ] All 1,326 posts in `post_classification.csv` have a non-empty `new_url`
- [ ] No duplicate `new_url` values (collision suffixes applied)
- [ ] `wp option get ipob_post_url_map` returns a JSON with ≥1,300 entries
- [ ] Sample 301 redirect: `curl -I https://ipobulletin.com/ipo-news-analysis/fusion-cx-ipo-review/` returns 301
- [ ] Stock landing page renders: `curl -s https://ipobulletin.com/stocks/oil-india/` returns 200 with key facts
- [ ] Glossary term renders: `curl -s https://ipobulletin.com/glossary/grey-market-premium/` returns 200
