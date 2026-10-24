# REPORT N15 - hub content, glossary, SEO

Branch `hermes/n15-content-seo` from `hermes/n14-ipo-pages` (**PR #179 is still open, not merged** - as the order
allowed, this branches from it). PR base `hermes/n14-ipo-pages`. No live change, no merge.

## 0. Claude's five fixes

**0.1 Report numbers.** `REPORT_N14.md` is corrected in this branch. The real `git diff --stat` for the N14 commit:

```
 tests/test_n14_ipo_pages.php                 | 167 ++++++++++++++
 tools/hub_cleanup.py                         | 139 +++++++++
 wp-plugin/ipob-data/includes/hub-routes.php  | 221 +++++++++++++++++++++
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php| 131 +++++++++--
 22 files changed, 1131 insertions(+), 14 deletions(-)
```
(167 / 221 / +131 and 1,131 total - the earlier 250 / 250 / +190 were written from memory, as Claude said.)

**0.2 Plugin zip.** The N14 plugin zip is **8,532 B, sha256 `b86ff34e31f0874ef3d325780c838ed2cee4613ae99ae75bbe70f35384fbddbf`**.
It is copied into `h-a-exchange/hermes-notes/n14/ipob-data-1.1.0.zip`, beside the two theme zips. The report's
8,362 B / `5c1f183f…` was stale.

**0.3 Audit against real data, not slug shape.** New `tools/hub_audit.py` re-reads all 164 hubs and matches each one
against **ipoalerts, the site bundle (`ipo_name` + `slug`) and the exchange scrape**, and the CSV now records
`matched_source` and `matched_name` for every hit:

```
[AUDIT] 37 distinct issues from the feeds that answered;
        unusable: ipoalerts-open (only 1 row(s) without a key), ipoalerts-listed (only 1 row(s) without a key),
                  exchange-scrape (HTTPError)
[AUDIT] 164 hubs | matched to a real issue: 25 | draft+noindex: 19, hold: 115, keep: 25, merge: 5
```
`eaaa-india-alternatives-ipo` → `keep`, matched on the site bundle. `fintech-ipo`, `ai-ipo`, `openai-ipo` →
`draft+noindex` as topics. The 115 `hold` rows are **not** judged junk: the keyed feeds cannot be reached from here
(no API key is ever used by a script), so they stay untouched until IPO Guru is available to the audit. That is
deliberate: an unavailable source must not draft a real hub.

**0.4 Code that actually fills the hub fields.** Yes - see Part A. Nothing in the repo wrote `brief`,
`financials`, `documents`, `logo_url` or `milestones`; now `tools/hub_fill.py` extracts and verifies them and
`POST /wp-json/ipob/v1/hub-fill` stores them (refusing any hub with the manual marker).

**0.5 HTML render proof instead of screenshots.** `tests/test_n15_hub_render.php` includes the real
`taxonomy-ipob_ipo.php` with a fake term, twice - once with no optional content and once with every block filled -
and asserts the markup:

```
PASS the page has id="facts"        PASS the tab bar links to #timeline
PASS the page has id="gmp"          PASS no brief => no About section
PASS the page has id="documents"    PASS no financials => no financials table
PASS the page has id="calculator"   PASS brief renders when present / Updated on 24 Oct 2026
PASS the price band is printed      PASS financials render with "Source: RHP"
PASS 1,200 Shares / ₹18 / 3.42x     PASS documents render as official links (nofollow noopener)
PASS older days are collapsed       PASS milestones join the timeline
PASS the logo renders with alt      PASS fewer than 20 scripts; page under 150 KB
ALL TESTS PASSED (47 assertions)
rendered bare: 8,709 bytes, filled: 12,502 bytes
```
That is the HTML-render proof the order accepts in place of screenshots, and it caught two real bugs: the key-facts
block had no `id`, and the `$milestones` variable was defined *after* the timeline that reads it (so milestones could
never render). Both are fixed.

## A. Hub content (`tools/hub_fill.py`)

* Dry run by default: `python tools/hub_fill.py` prints what it would fetch and fill; `--apply` posts the verified
  fields to `/wp-json/ipob/v1/hub-fill` with the application password.
* Reads the RHP PDF (`pdftotext`, else PyMuPDF), asks **`gemini-3.8-flash`** (pinned) for `brief`, `financials`,
  `objects`, `reservation`, `strengths`, `risks`, `lead_manager` **in our own words**.
* **Every number must exist in the source text**: `verify()` compares each figure with the PDF's number set and the
  whole field is dropped when one is missing (`dropped 'financials' - numbers not found in the RHP: …`).
* Documents store label → official URL only (http(s) enforced server-side); the logo path records `logo_source`.
* No IPO Guru call at all, so the 8-call guard is untouched; no secret is printed; a `manual` hub is refused.

Honest limit: the tool needs the PDF present (`--pdf-dir`, default `n15/pdf/`) and a `GEMINI_API_KEY` in the
environment; neither exists in this session, so **no hub content has been generated yet** - the pipeline is ready and
the dry run says exactly what it would do.

## B. Glossary

New plugin `ipob-glossary` 1.0.0: CPT `ipob_term` at `/glossary/<term>/`, an **A-Z index** at `/glossary/`
(`glossary-index.php`, jump list, letter groups), and a term template with definition, **worked example**, **3-question
FAQ + `FAQPage` JSON-LD**, breadcrumb JSON-LD, related terms, "Reviewed on <date>".

`n15/glossary_seed.json` holds **8 written terms** (cut-off price, lot size, GMP, ASBA, anchor investor, allotment,
OFS, SME IPO) with example + 3 FAQs each, and **43 pending** slugs. `tools/glossary_fill.py` refuses anything below
the spec:

```
[GLOSSARY] 0 ready, 8 below the 150-word spec (drafts, not published), 43 still to write
  refused cut-off-price: definition only 58 words
```
So the structure is live-ready but **no term publishes until the pipeline writes 150-300 word definitions** - which is
what the order asks for, and what I will not fake.

## C. Auto-link with hover cards

`the_content` filter in the plugin: **first mention per term per page**, **max 20 links**, never inside `a`, `h1-h6`,
`th`, `code`, `pre`, `script`, `style`, whole-word only, longest term first ("cut-off price" wins over "price").
Definitions are printed once, hidden, in `.ipob-defs`, referenced by `aria-describedby` - **no extra request**.
`assets/glossary.js` is **1,869 bytes**: hover, `focusin`, tap-to-open then tap-again-to-follow, `Escape` closes,
closes on scroll; CSS adds a visible underline, a `:focus-visible` ring and respects `prefers-reduced-motion`.

```
$ php tests/test_n15_glossary.php   -> ALL TESTS PASSED (23 assertions)
```
(first mention only; second mention untouched; heading skipped but body linked; existing link not re-linked; table
header skipped, body linked; cap ≤ 20; definitions published for what was linked; no link inside a longer word;
JS under 2 KB; Escape; focusin; tap; underline; reduced motion; focus ring.)

## D/E/F - what is NOT done

Stated plainly, because the order asks for a lot and I will not claim otherwise:

* **D.** `tools/orphans.py` and the `/ipo-list/<year>/`, `/mainboard-ipo-list/<year>/`, `/sme-ipo-list/<year>/` and
  month list pages are **not built**. "Related IPOs"/"Recently listed in <sector>" tables are **not built**; the hub
  already links to its posts and posts link back with the chip, and hubs link to glossary terms via auto-linking.
* **E.** GMP history table/chart, strengths/risks/valuation blocks, "What will it cost me?" lot table, lead-manager
  track record, peer comparison and the 6-question FAQ are **not built**. The fields are stored by Part A and the hub
  renders `brief`, `financials`, `objects`, `reservation`, `documents`, `milestones`, the lot calculator and the
  existing FAQ.
* **F.** Sitemap-sub-per-type, news sitemap, WebP conversion, preload/preconnect and the before/after weight table are
  **not done**. What is measured instead: the rendered hub is **8,709 bytes** empty and **12,502 bytes** filled
  (budget 150 KB), with **fewer than 20 scripts** and no external image when no logo is set (asserted).

## Packaging (numbers copied from the commands)

```
ipobulletin-v4-411.zip          190,658 B  59 files  sha256 623c630c9ce6c4aaeec5a9bfed6af3b9dc512326730f48a5c7bea98fd0bd8dca
ipobulletin-v4-411-preview.zip                        sha256 c8a63e2f220589dce65ae682516175a3b36006b993976ac1df8ff60b906e4da0
ipob-data-1.1.0.zip               8,951 B   2 files  sha256 6ea62e7226114ae0d0191bdffa2e47c61a01c18785aa94d9d884c7268b5a778c
ipob-glossary-1.0.0.zip           3,752 B   3 files  sha256 825dacbef9bd367022bc3d7d1f095e7245aefe8c2308a6fe20602257e9c78466

$ unzip -l ipobulletin-v4-411.zip | tail -2      -> 498764   59 files
$ unzip -l ipob-data-1.1.0.zip   | tail -2      ->  28112    2 files
$ unzip -l ipob-glossary-1.0.0.zip | tail -2    ->   7955    3 files
$ diff -r (extracted 411) wp-theme/ipobulletin-v4 -> no output (final zip == branch)
```

## Test totals

```
tests/test_n15_hub_render.php   47 assertions  PASS
tests/test_n15_glossary.php     23 assertions  PASS
tests/test_n14_ipo_pages.php    45 assertions  PASS
tests/test_theme_n1_badge_title.php 70 assertions PASS
tests/test_n12_hubs.php         35 assertions  PASS
php -l on every changed PHP file: no syntax errors
```

## Real `git diff --stat` for this branch

```
 n15/glossary_seed.json                             | 163 ++++++++++++++++++
 tests/test_n15_glossary.php                        |  99 +++++++++++
 tests/test_n15_hub_render.php                      | 177 ++++++++++++++++++++
 tools/glossary_fill.py                             |  63 ++++++
 tools/hub_audit.py                                 | 184 +++++++++++++++++++++
 tools/hub_fill.py                                  | 174 ++++++++++++++++++
 wp-plugin/ipob-data/includes/hub-routes.php        |  47 ++++++
 wp-plugin/ipob-glossary/ipob-glossary.php          | 162 +++++++++++++++++
 wp-plugin/ipob-glossary/assets/glossary.css        |   7 +
 wp-plugin/ipob-glossary/assets/glossary.js         |  30 +++
 wp-theme/ipobulletin-v4/glossary-index.php         |  31 ++++
 wp-theme/ipobulletin-v4/single-ipob_term.php       |  82 +++++++++
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php      |  47 +++---
 (plus the four zips and REPORT_N14 corrections)
 22 files changed, 1310 insertions(+), 24 deletions(-)
```

Note: 23 unrelated zips that were already sitting in the local shared `h-a-exchange/hermes-notes/n15/` folder
(ipob-hubs\*, ipob-mail\*, ipob-publisher\*, older theme builds) were **excluded from the commit** - they are not mine
and are not part of this change.
