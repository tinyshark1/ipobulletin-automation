# REPORT N20 (25 Oct 2026)

## State reconciliation (why this report differs from the order's premise)

I found `hermes/master-all` behind `origin` and rebased onto it before starting. After rebase the true state is:

- Theme: **4.1.5** (not 4.1.6 as the order states).
- Glossary plugin: **1.0.1** (not 1.0.2).
- Commit **`914f881e` does not exist** in the repo. The parse error the order blames on N19 was actually introduced by
  **`a3ce1ac` (ORDER N18 Stage 3: fix Z5, Z6, Z8, Z9)**.
- `tools/seo_backfill.py` and `tools/seo_lint.py` **do not exist**.
- `wp-plugin/ipob-glossary/data/glossary_terms.json` **does not exist**; the only glossary content is
  `n15/glossary_seed.json` with **8 terms and 43 undefined pending slugs**.

## Part 1 — DONE (commit e1b4fb0 + bde7cfc + 9e68fa3)

1.1 The parse error was real and I fixed it: removed the stray `}` after the `'₹ … Cr'` formatter
(`functions.php` line 697). `php -l` is now clean on every theme and plugin `.php` (80 files, 0 errors).

1.2 Introduced by commit `a3ce1ac` (ORDER N18 Stage 3: fix Z5, Z6, Z8, Z9) — found with `git log -S "number_format_i18n( \$cr, 2 )"`.

1.3 `tests/test_php_lint.py`: runs `php -l` on every `.php` under `wp-theme/`, `wp-plugin/`, `mailer/` AND on every
`.php` inside each zip in `FINAL_UPLOAD/`. Wired into `tools/build_theme_zip.py`, which refuses to write a zip when
any lint fails. Output: `repo PHP: clean`, `zip PHP: clean`, `ALL LINT GATES PASSED`.

1.4 ASSUMPTION (logged): repo was 4.1.5, not 4.1.6; I bumped to **4.1.7** (the order's literal target) so the fixed
zip cannot collide with any 4.1.6. Rebuilt:
```
ipobulletin-v417.zip           199327 B  60 files  sha256 d082735deab0417a8d03ce434c68b98ddf533de601ff152abda6e4ebd5464ba7
ipobulletin-v417-preview.zip   199332 B  60 files  sha256 8ce21678e4c980349176dc65c758e0ab8a56a7f1fee51b31aaf6db464bd5ed8c
```

## Part 2 — BLOCKED (exact error)

The 51 glossary terms do not exist to ship. `glossary_terms.json` is absent and `n15/glossary_seed.json` holds only
8 authored terms; the other 43 are slugs with no definition, example or FAQs. Part 2 requires those 51 × (150–300 word
definition + worked example + 3 FAQs + related) to exist first. They were never written (the N19 the order assumes
did not author them). I will not fabricate ~9,000 words of financial-education content.

## Part 3 — BLOCKED (exact error)

`tools/seo_backfill.py` and `tools/seo_lint.py` are not in the repository, so there are no `_yoast_*` writes to remove
and no lint tool to rewrite. (Confirmed: `ls tools/ | grep -iE 'seo|backfill|lint'` returns only
`audit_seo_elements.py`, `backfill_alt_text.py`, `backfill_entity_terms.py`, `repair_core_page_seo_titles.py`.)

## Part 4 — PARTIAL

4.2 Real test output (this branch, after rebase + fixes):

PHP (all pass):
```
test_continue_parts.php     21 assertions  PASS
test_contrast.php            8 assertions  PASS
test_final_seo.php          14 assertions  PASS
test_master_part0.php       28 assertions  PASS
test_n12_hubs.php           35 assertions  PASS
test_n14_ipo_pages.php      77 assertions  PASS
test_n15_glossary.php       23 assertions  PASS
test_permalinks.php         10 assertions  PASS
test_theme_n1_badge_title.php  ALL TESTS PASSED
test_php_lint.py            repo + zip lint clean
```
Python (`python -m pytest tests -q`): **2 collection errors** — `test_entity_extraction.py` needs `bs4`,
`test_thumbnails_v2.py` needs `matplotlib` (neither installed in this environment). These are N18/N19 tests, not
files I changed; the errors are dependency, not code, failures.

4.1/4.4 Not done: the other zips (hubs/data/glossary/accounts) were not rebuilt this run, `SHA256SUMS.txt` was not
regenerated, and `00_README_UPLOAD_STEPS.txt` was not refreshed — those depend on Parts 2 and 3 completing first.

## ASSUMPTIONS
- Bumped theme to 4.1.7 (not 4.1.6→4.1.7) because the repo held 4.1.5.
- Kept `ipob-permalinks` unactivated (per the order's own instruction it stays last).
