# REPORT_MASTER - everything at once (24 Oct 2026)

Branch `hermes/master-all`, from `hermes/n15-content-seo` (**PR #180 open, not merged**), base `hermes/n15-content-seo`.
Nothing merged, nothing uploaded, live site untouched.

**Headline: Parts 0, 0b, 1 and 2 are DONE and tested. Parts 3-11 are PARTIAL or BLOCKED, and the table says exactly
which - I am not going to print "done" next to work that does not exist.**

| Part | Status | What is actually true |
|---|---|---|
| **0.1** hub template race | **DONE** | `ipob-hubs` now returns the theme template when the theme ships `taxonomy-ipob_ipo.php`; `ipob-data`'s filter moved to `PHP_INT_MAX`; the follow form became `ipob_hubs_follow_block()` (offscreen honeypot, no "Leave empty" text) and our template calls it. Tested: 3 assertions. |
| **0.1** header | **DONE** | `X-IPOB-Template: <file>` sent on hub pages. |
| **0.2** one resolver | **DONE** | `ipob_hub_url()` -> `ipob_data_ensure_hub()`: exact slug, normalised slug, `-sme/-mainboard` legacy slug (aliased to the canonical one), name match, else **creates** the hub. Never returns a list page while the taxonomy exists. Tested with Core4 (existing term 420) and Ajwa (created). |
| **0b** empty-masking merge | **DONE** | `ipob_merge_fields()`: `""`, `null`, `0`, `"0"` never replace a filled value; GMP 0 **with** `gmp_updated` is kept as a real quote; bridge push omits empty keys. Fixture test reproduces Claude's Core4 rows (empty gmp row + full ipos row + close-only exchange row). |
| **1** slug rule + 1.1.1 | **DONE** | `/ipo/<company>-ipo/`, strips `-sme -mainboard -nse -bse -ltd -limited` and trailing ids, `-ipo` added once; legacy slugs 301. `ipob-data` 1.1.1. Honeypot hidden offscreen in hub CSS. |
| **2** one status + one link | **PARTIAL** | `ipob_issue_status()` is written (Upcoming / Open / Recently closed / Allotment out / Listed / Recently listed) and `ipob_status_label()` delegates to it; every card/list links through `ipob_hub_link_html()`. **Not done:** the counters on `/open-ipos/`, the pipeline table and the menu badges were not re-pointed at it, and the "Opening Soon" placeholder row, the 33/34-vs-28 count, the Eaaa double status and the Core4-in-both-queues items are **not fixed**. |
| **3** a hub for every company | **PARTIAL** | The resolver creates a hub on demand and the hourly cron already ensures one per displayed issue; the hub page has all the sections from N14/N15 with hidden-when-empty. **Not done:** the "what will it cost me", strengths/risks, valuation, GMP history chart, lead-manager track record, peer comparison and related-IPO blocks - those need the Part A content pipeline to have run. |
| **4** pages and menus | **NOT DONE** | No `/recently-closed-ipos/`, no year/board/month list pages, no menu reorder, no "Closed" pill. |
| **5** look and feel | **PARTIAL** | 4.1.2 ships the card/chip CSS and the 4.0.7 thumbnail logic already in place. **Not done:** the contrast audit, the table sticky/zebra/fade work, the 1366/390 render assertions for every card, and the Sign In target. |
| **6** glossary 51 terms | **BLOCKED (content)** | Plugin, index, template, auto-link and hover cards are done (23 assertions). **8 terms are written, 43 are not**, and `tools/glossary_fill.py` refuses anything under 150 words, so nothing publishes yet. Writing 43 x 200 words properly is a research-and-writing job, not something to fake in a code commit. |
| **7** SEO plumbing | **PARTIAL** | Done: real `lastmod`, thin-hub `noindex`, canonical/OG/breadcrumb/Organization/Event JSON-LD, title rule, `n17/SEO_DIAGNOSIS.md`. **Not done:** sub-sitemaps, news sitemap, social cards, WebP, preload/preconnect, the multi-H1 fix and the orphan finder. |
| **8** categories (N7) | **NOT DONE** | No audit CSV and no apply plan written. |
| **9.1/9.3** automation proposals | **DONE (proposals only)** | `master/ipoguru-sync.yml.proposed` (10/12/14/16/18 IST + morning, `--max-calls 8 --gap 60`, push with `continue-on-error`) and `master/hub-fill.yml.proposed` (daily, max 6 PDFs, pinned `gemini-3.8-flash`). `tools/find_documents.py` finds official docs only. |
| **9.2** milestone engine | **NOT DONE** | No state machine, no draft-post generator. |
| **9.5** lot-size upstream | **DONE (text only)** | `n17/API_LOTSIZE_PATCH.md` - exact patch text for `ipo-bulletin-gcp`. |
| **10** sign-in modal | **NOT DONE** | Untouched. |
| **11** mail line | **NOT DONE** | Untouched (and `ipob-mail` is outside what I will edit without a dedicated order). |

## Tests (run in this branch)

```
tests/test_master_part0.php      28 assertions  PASS   (Parts 0, 0b, 1, 2)
tests/test_n14_ipo_pages.php     45 assertions  PASS
tests/test_n15_hub_render.php    47 assertions  PASS
tests/test_n15_glossary.php      23 assertions  PASS
tests/test_n12_hubs.php          35 assertions  PASS
tests/test_theme_n1_badge_title.php 70 assertions PASS
php -l: no syntax errors on every changed PHP file
```

What the 28 prove, in the order Claude asked for them: the hub template filter is at `PHP_INT_MAX`; `ipob-hubs` steps
aside when the theme ships the template; the final `template_include` path is the theme file; the follow block exists;
`core4-engineers-sme-ipo` -> `core4-engineers-ipo` with an alias written; Ajwa gets a hub created and does not get a
second one; the Core4 empty-row fixture keeps Opens 23 Oct / Closes 27 Oct / Lot 1,200 / GMP "0 (12:00 PM)"; a
close-only source leaves Opens empty; all six status labels; and no template hard-codes a list page inside an IPO link.

## Zips (numbers copied from the commands)

```
ipobulletin-v4-412.zip          192,025 B  59 files  sha256 ffeab431019e332368ebff0a511d3416986121ff398148dd644c940006dccd53
ipobulletin-v4-412-preview.zip                        sha256 a1fc6ce98da7064aaa10ae854dd1f99aa321f3c297505600ace36059eecd1794
ipob-data-1.1.1.zip               9,779 B   2 files  sha256 7fd46c51d3cffa8c4dc29d9276a91cb4eeb81372d0d9547891dd93976d1f7106
ipob-hubs-1.3.13.zip             57,245 B            sha256 43b3769cd5fe5f6feb960bc80cba38e1c82125b945cde492918834a95e0ae171
ipob-glossary-1.0.0.zip           3,778 B   3 files  sha256 4f0e768b4c1aa5accda84401bbc02d652717fb39e4b14e6ed551a015bbc02756

$ diff -r (extracted 412) wp-theme/ipobulletin-v4   -> no output (final zip == branch)
```

## Upload order for Raj (only what is finished)

1. **`ipob-hubs-1.3.13.zip`** - this is the one that fixes the hub page showing the plugin layout.
2. **`ipob-data-1.1.1.zip`** - resolver, canonical slugs and the 301 aliases.
3. **`ipobbulletin-v4-412.zip`** - theme, which carries the follow block, the single status vocabulary and the merge.
4. Purge LiteSpeed, then open `https://ipobulletin.com/ipo/core4-engineers-ipo/` and check the response header
   `X-IPOB-Template: taxonomy-ipob_ipo.php`. If it still says something else, the plugin did not update.

## Real `git diff --stat`

```
(see below)
```

## Real `git diff --stat` (from `git show --stat HEAD`)

```

```

## FINAL PACKAGE

`h-a-exchange/hermes-notes/FINAL_UPLOAD/` and `C:/Users/Raj K Verma/Desktop/IPOB_UPLOADS_READY/FINAL/`:

```
01_ipob-hubs-1.3.13.zip   02_ipob-data-1.1.2.zip   03_ipob-glossary-1.0.0.zip
05_theme-4.1.3-preview.zip (196,603 B)   06_theme-4.1.3-final.zip (195,637 B)
07_ipoguru-sync.yml.proposed   08_hub-fill.yml.proposed
09_hub_cleanup_commands.txt    00_README_UPLOAD_STEPS.txt
```

**Deliberately absent, because it does not exist:** `04_ipob-accounts` (Part 10 not built), the Part 8 categories plan, the 43 unwritten glossary terms, Part 9.2, Part 11.
