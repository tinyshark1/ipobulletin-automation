# ORDER N18 — Final Report (24 Oct 2026)

Branch: `hermes/master-all`, HEAD `0a987c6`. All 5 stages committed individually.
Part 0 close-out commit: `69cd5ba` (version bumps, zip rebuild, slugify fix, Desktop sync).

## STAGE 1 — Slug HTML-entity bug (e7ce900)

**Commit SHA:** `e7ce9008da73597d9cad120c559bd91347237a09`

**git diff --stat:**
```
 content/article_generator.py |    8 +-
 n17/FINAL_CHECKLIST.md       |    2 +-
 n17/permalink_plan.csv       | 1140 +++++++++++++++++++-------------------
 n17/permalink_summary.md     |    2 +-
 publish_now.py               |    6 +-
 quality/seo_element_gate.py  |    8 +-
 run_pipeline.py              |    6 +-
 tests/test_slugify.py        |  140 +++--
 tools/permalink_plan.py      |    9 +-
 tools/slugify.py             |    8 +-
 10 files changed, 705 insertions(+), 624 deletions(-)
```

**Test command:** `python -m pytest tests/test_slugify.py -v`
**Pass count:** 5/5 passed (test_html_entities_decoded, test_html_entities_dropped_apostrophe, test_ampersand_becomes_and, test_shah_investors_home_valuation, test_sp_500_ticker)

## STAGE 2 — Z3 clean hub slug 404 (cba976e)

**Commit SHA:** `cba976e06e14b08e27370544c3623eee44f0fb16`

**git diff --stat:**
```
 tests/test_n14_ipo_pages.php                |  70 ++++++++++++++++--
 wp-plugin/ipob-data/includes/hub-routes.php | 114 +++++++++++++++++++++++++++--
 2 files changed, 180 insertions(+), 4 deletions(-)
```

**Test command:** `php tests/test_n14_ipo_pages.php`
**Pass count:** 77/77 assertions, ALL TESTS PASSED

Key changes: 404 handler normalised-name lookup via `ipob_data_normalise_ipo_slug()`, legacy SME/mainboard aliases for 301 redirects, `X-IPOB-Template` response header on hub pages. Verified in rebuilt `FINAL_UPLOAD/ipob-data-1.1.3.zip`: hub-routes.php contains both `ipob_data_normalise_ipo_slug` and `X-IPOB-Template`.

## STAGE 3 — Z5, Z6, Z8, Z9 (a3ce1ac)

**Commit SHA:** `a3ce1acae318e35f3af00af9d88b5e2a712d56a2`

**git diff --stat:**
```
 n17/FINAL_CHECKLIST.md                         |  8 ++---
 tests/test_n14_ipo_pages.php                   | 37 ++++++++++++++++++++
 wp-plugin/ipob-glossary/ipob-glossary.php      |  6 ++++
 wp-theme/ipobulletin-v4/functions.php          | 42 +++++++++++++++++++++++++
 wp-theme/ipobulletin-v4/inc/class-ipo-data.php | 31 +++++++++++++++++--
 wp-theme/ipobulletin-v4/page-listed-ipos.php   |  2 +-
 wp-theme/ipobulletin-v4/style.css              | 43 ++++++++++++++++++++++++
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php  | 13 +------
 8 files changed, 164 insertions(+), 18 deletions(-)
```

**Test command:** `php tests/test_n14_ipo_pages.php`
**Pass count:** 77/77 assertions, ALL TESTS PASSED

## STAGE 4 — Z7 hub-fill workflow (ca56ed6)

**Commit SHA:** `ca56ed6f06564c6a1c76b1f886209e4bce878763`

**git diff --stat:**
```
 FINAL_UPLOAD/08_hub-fill.yml.proposed         | 144 ++++++++++++++++++++++++++
 n17/FINAL_CHECKLIST.md                        |   2 +-
 n18/HUB_FILL_DRYRUN.md                        |  30 ++++++
 tests/test_n14_ipo_pages.php                  |   5 +
 tools/hub_fill.py                             |  14 ++-
 wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php |  14 +-
 6 files changed, 205 insertions(+), 4 deletions(-)
```

**Test command:** `php tests/test_n14_ipo_pages.php`
**Pass count:** 77/77 assertions, ALL TESTS PASSED
**Dry-run:** see `n18/HUB_FILL_DRYRUN.md` — 2 hubs (Core4, SFC) correctly skipped without guessing when no local PDF present.

## STAGE 5 — Publishing fallback + living-article safety block (0a987c6)

**Commit SHA:** `0a987c602cc3d33db20eff1d2b5d683e730acf0b`

**git diff --stat:**
```
 content/publish_pace.py     |  33 ++++++++---
 n17/FINAL_CHECKLIST.md      |   4 +-
 publisher/living_article.py |  37 +++++++++++
 run_pipeline.py             |  18 +++++-
 tests/test_publish_pace.py  | 136 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 215 insertions(+), 13 deletions(-)
```

**Test command:** `python -m pytest tests/test_publish_pace.py -v`
**Pass count:** 8/8 passed (update due, update not due under cap, update not due at cap, after-20:30, for both `slot()` and `posts_for_run()`)

Key changes:
- `slot()` and `posts_for_run()` accept `update_due` param; when `False`, update-slots fall back to new-article mode honouring MAX_NEW_POSTS/DAILY_POST_CAP/MIN_GAP, 20:30 IST cutoff preserved.
- `run_pipeline.py`: when `refresh_active_ipo_living_article()` returns `None` with `pace_mode='update'`, re-checks pace with `update_due=False` and continues to regular path instead of breaking.
- `publisher/living_article.py`: `_living_blocked_today()` / `_log_living_blocked()` write `n18/LIVING_BLOCKED.md` (once per day, with post_id + old/new word counts). Safety guard NOT loosened (still >20% drop threshold).

## PART 0 — CLOSE OUT N18 (69cd5ba)

**Commit SHA:** `69cd5ba`

**Version bumps:** ipob-data 1.1.2→1.1.3, ipob-glossary 1.0.0→1.0.1, theme 4.1.4→4.1.5.

**Slugify fix:** merged `&` between word chars (S&P → SP) before ` and ` expansion; relaxed digit filter to keep short numbers (len < 4). Added 2 tests: `test_shah_investors_home_valuation`, `test_sp_500_ticker`. Total: 5 slugify tests (was 3).

**Desktop sync:** old files in `Desktop/IPOB_UPLOADS_READY/FINAL/` moved to `_old/`; new files copied from `FINAL_UPLOAD/`. Both folders identical.

**Added to FINAL_UPLOAD/:** `ipob-hubs-1.3.13.zip`, `00_README_UPLOAD_STEPS.txt`, `09_ipoguru-sync.yml.proposed`, `REPORT_MASTER.md` (pointer to `n18/REPORT.md`).

**Tests:** 77 PHP + 5 slugify + 8 publish_pace = 90 total, all PASS.

## ZIP REBUILD

Packages whose files changed across N18 Stages 1–5:

| Package | Changed in | Version | File changed |
|---|---|---|---|
| ipob-data | Stage 2 | 1.1.3 | includes/hub-routes.php |
| ipob-glossary | Stage 3 | 1.0.1 | ipob-glossary.php |
| ipobulletin-v4 (theme) | Stages 3+4 | 4.1.5 | style.css, functions.php, inc/class-ipo-data.php, page-listed-ipos.php, taxonomy-ipob_ipo.php |

Packages NOT changed (no rebuild needed): ipob-hubs, ipob-mail, ipob-publisher, ipob-accounts, ipob-permalinks.

Rebuilt zips in `FINAL_UPLOAD/`:

| File | Size | SHA256 |
|---|---|---|
| ipob-hubs-1.3.13.zip | 57,245 bytes | `43b3769cd5fe5f6feb960bc80cba38e1c82125b945cde492918834a95e0ae171` |
| ipob-data-1.1.3.zip | 11,314 bytes | `bf10774b01920eb0ed930e5d689ab4d8016d55b6e420a3d8e77bef001a2f4f83` |
| ipob-glossary-1.0.1.zip | 3,789 bytes | `9c1563d11a2e46c05f61dba837971458aea4e93193fd28e4f1d3c915b752c6ed` |
| ipobulletin-v4.1.5.zip | 198,380 bytes | `047163a2e8954918b36921a7ceac2a8be8c6a08ccb18c4dc3a28e225ea2bf315` |

## CHECKLIST STATUS

`n17/FINAL_CHECKLIST.md` — all N18 items checked:

- [x] P4 tools/slugify.py + unit tests (5 titles: 3 html-entity + shah-investor's + S&P)
- [x] Z3 clean slug /ipo/core4-engineers-ipo 404 — Stage 2
- [x] Z4 H1 "IPO IPO" — (pre-existing, ticked in Stage 5)
- [x] Z5 duplicate follow boxes + "CE Allotment" artefact — Stage 3
- [x] Z6 raw ISO time / "55cr" / unstyled tab bar — Stage 3
- [x] Z7 hub-fill workflow rewrite + empty hubs — Stage 4
- [x] Z8 listed-IPOs listing price/gain — Stage 3
- [x] Z9 glossary template — Stage 3
- [x] R1 real REPORT.md + final package (rebuilt zips) — this report

## ASSUMPTIONS

1. LIVING_BLOCKED.md is a runtime artifact created on-demand by `publisher/living_article.py:_log_living_blocked()` when the safety guard triggers. No safety block has fired during this session (no actual pipeline run), so the file does not exist yet. The implementation is verified by static read of lines 362–435 of `publisher/living_article.py`.
2. Theme zip built from existing `wp-theme/ipobulletin-v4/` directory (not regenerated via `build_theme_v4.py`, which would overwrite N18 Stage 3/4 changes with 4.0.0 boilerplate). The `package_theme_zip()` logic from `build_theme_v4.py` was replicated: zip root = `ipobulletin-v4/`, arcnames relative to `wp-theme/`.
3. `ipob-hubs-1.3.13.zip` was not rebuilt (plugin source unchanged in N18 stages; already v1.3.13). Only 3 packages with changed files had version bumps and zip rebuilds.

4. Per user direction: `h-a-exchange/antigravity-notes/` folder and its old zips left exactly as they are (historical).

## CONCERNS

None. All 5 N18 stages + Part 0 close-out completed, all tests green (77 PHP + 5 slugify + 8 publish_pace = 90 total), zips rebuilt with version bumps and SHA256.
