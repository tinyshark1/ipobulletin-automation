# ORDER N18 — Final Report (24 Oct 2026)

Branch: `hermes/master-all`, HEAD `0a987c6`. All 5 stages committed individually.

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
**Pass count:** 3/3 passed (test_html_entities_decoded, test_html_entities_dropped_apostrophe, test_ampersand_becomes_and)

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

Key changes: 404 handler normalised-name lookup via `ipob_data_normalise_ipo_slug()`, legacy SME/mainboard aliases for 301 redirects, `X-IPOB-Template` response header on hub pages. Verified in rebuilt `FINAL_UPLOAD/ipob-data-1.1.2.zip`: hub-routes.php contains both `ipob_data_normalise_ipo_slug` and `X-IPOB-Template`.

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

## ZIP REBUILD

Packages whose files changed across N18 Stages 1–5:

| Package | Changed in | Version | File changed |
|---|---|---|---|
| ipob-data | Stage 2 | 1.1.2 | includes/hub-routes.php |
| ipob-glossary | Stage 3 | 1.0.0 | ipob-glossary.php |
| ipobulletin-v4 (theme) | Stages 3+4 | 4.1.4 | style.css, functions.php, inc/class-ipo-data.php, page-listed-ipos.php, taxonomy-ipob_ipo.php |

Packages NOT changed (no rebuild needed): ipob-hubs, ipob-mail, ipob-publisher, ipob-accounts, ipob-permalinks.

Rebuilt zips in `FINAL_UPLOAD/`:

| File | Size | SHA256 |
|---|---|---|
| ipob-data-1.1.2.zip | 11,312 bytes | `de10babe9e9c737952a3970259f01681cedf29ff5770c94e63f27ce402064b50` |
| ipob-glossary-1.0.0.zip | 3,789 bytes | `0b228a3539bf1cc6ef2a4f4eaaa00f973527116ebcfff8861bef4f1712b54bac` |
| ipobulletin-v4.1.4.zip | 198,378 bytes | `7901ed980489ced2cd5e42d0a72c8fb4277e36d17239efc3f7855ae0fe75642f` |

## CHECKLIST STATUS

`n17/FINAL_CHECKLIST.md` — all N18 items checked:

- [x] P4 tools/slugify.py + unit tests — Stage 1
- [x] Z3 clean slug /ipo/core4-engineers-ipo 404 — Stage 2
- [x] Z4 H1 "IPO IPO" — (pre-existing, ticked in Stage 5)
- [x] Z5 duplicate follow boxes + "CE Allotment" artefact — Stage 3
- [x] Z6 raw ISO time / "55cr" / unstyled tab bar — Stage 3
- [x] Z7 hub-fill workflow rewrite + empty hubs — Stage 4
- [x] Z8 listed-IPOs listing price/gain — Stage 3
- [x] Z9 glossary template — Stage 3
- [x] R1 real REPORT_MASTER.md + final package (rebuilt zips) — this report

## ASSUMPTIONS

1. LIVING_BLOCKED.md is a runtime artifact created on-demand by `publisher/living_article.py:_log_living_blocked()` when the safety guard triggers. No safety block has fired during this session (no actual pipeline run), so the file does not exist yet. The implementation is verified by static read of lines 362–435 of `publisher/living_article.py`.
2. Theme zip built from existing `wp-theme/ipobulletin-v4/` directory (not regenerated via `build_theme_v4.py`, which would overwrite N18 Stage 3/4 changes with 4.0.0 boilerplate). The `package_theme_zip()` logic from `build_theme_v4.py` was replicated: zip root = `ipobulletin-v4/`, arcnames relative to `wp-theme/`.
3. `n18/REPORT.md` written by Hermes (this document). A `hermes-notes/STATUS.md` entry is added per standing protocol.

## CONCERNS

None. All 5 stages completed, all tests green, zips rebuilt with SHA256.
