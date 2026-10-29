# ORDERS FOR JULES — N33: four self-contained tasks. Claude, 29 Oct 2026

Repo: github.com/tinyshark1/ipobulletin-automation. Work on a NEW branch from `main` for each task and open a pull request into `main`. Do NOT merge anything. One PR per task. Never touch secrets or the live site.
WHY JULES: these are well-scoped Python, test and data jobs that can be done and checked from the repo alone with no running WordPress. A second agent (Antigravity) works at the same time on the theme and plugin PHP. Do not edit its files: wp-theme/*, PHP and JS in wp-plugin/*, FINAL_UPLOAD/*.

Each task below is a complete prompt. Paste them into Jules one at a time, J1 first (it is urgent).

---
## J1 (URGENT): Morning Brief must be configurable, and able to send late once
Branch: `fix/morning-brief-config` from main. PR title: "Morning Brief: configurable send window and optional late catch-up".

Context: tools/morning_brief.py (merged in PR #188) sends only between 07:25 and 08:30 IST (daily) and 08:55 to 10:00 IST (Sunday roundup), once per IST date. The GitHub workflow .github/workflows/morning-brief.yml has cron `0 2 * * *` (07:30 IST) but GitHub has been starting the job about 6 hours late (13:05 to 14:08 IST on 25 to 28 Oct). The job logs "[BRIEF] skipped: outside window (13:37 IST, need 07:25-08:30 IST)" and sends nothing, so subscribers get no email. The owner has not yet chosen how to schedule it, so the code must support several choices through environment variables, without editing any workflow file.

Do:
1. Read tools/morning_brief.py, mailer/brief.py, mailer/stats.py and tests/test_morning_brief_n30.py first.
2. Read these env vars (all optional, HH:MM in IST, 24 h): BRIEF_WINDOW_START_IST (default 07:25), BRIEF_WINDOW_END_IST (default 08:30), BRIEF_WEEKLY_WINDOW_START_IST (default 08:55), BRIEF_WEEKLY_WINDOW_END_IST (default 10:00). Defaults must keep today's behaviour exactly.
3. Add BRIEF_LATE_CUTOFF_IST (default empty = off). When set (for example 14:30) and the run starts after the window end but before the cutoff, and today's IST date has not been sent yet, send anyway and log "[BRIEF] late send allowed (HH:MM IST, cutoff HH:MM)". After the cutoff, skip as today. The email must still show the real send time in words (it already uses the run time, keep that).
4. Add FORCE env var (true/1) that behaves like the existing --force flag, so the owner can add a workflow input later.
5. Invalid values (bad format, end before start, cutoff before window end) must fall back to defaults and log one warning line. Never crash.
6. One send per IST date must still hold in every mode. Keep exit code 0 for skips.
7. Tests with a fixed clock (no real time): defaults unchanged at 13:37 (skip) and at 07:30 (send); late cutoff 14:30 sends at 13:37 once and not twice; cutoff 12:00 skips at 13:37; weekly window env; FORCE env; invalid values fall back.
8. Add docs/MORNING_BRIEF.md (short): the env vars, defaults, and three ready settings the owner can paste into the workflow env block (a) keep strict 07:25 to 08:30, (b) allow late send until 14:30, (c) manual catch-up using FORCE. Do not edit the workflow.
9. Run `python -m pytest tests/test_morning_brief_n30.py tests/test_morning_brief.py tests/test_email_alerts_prefs.py tests/test_email_metrics.py -q` and the full suite `python -m pytest tests -q --ignore=tests/test_entity_extraction.py --ignore=tests/test_thumbnails_v2.py`. Four tests fail on main already (listed in J2); do not count them against you, just report totals.
Do not touch: .github/*, wp-plugin/*, wp-theme/*, other mailer modules unless a test needs it (then list why).
Report: PR link, files changed, test totals.

---
## J2: Four tests that already fail on main
Branch: `fix/main-baseline-tests` from main. PR title: "Fix or skip four pre-existing failing tests". Run these four first and confirm they fail on a clean main:
- tests/test_entity_hubs.py::test_guide_titles_never_extract_companies_and_get_clean_story_tag (`is_company("Shareholder Quota")` returns True, it must be False; fix the logic in media/product_hint.py with the smallest correct change and keep every other test green)
- tests/test_q4_schema_markup.py::test_10_samples_schema_validation (needs data/all_wp_posts_cache.json, which is not in the repo; make it `pytest.skip` with a clear reason when the file is absent; do not create fake data)
- tests/test_q5_internal_linking.py::test_determinism_and_reproducibility (empty posts cache; same skip rule)
- tests/test_welcome_series.py::test_bundled_day0_template_matches_the_pipeline_template (the bundled wp-plugin/ipob-mail/templates/welcome-day0.json differs from the output of tools/build_welcome_template.py). Do NOT change anything under wp-plugin/. Report in the PR description exactly what differs (a short diff summary) and which side looks right. Leave this test as it is, and mark it with a clear xfail reason only if the owner has approved that; otherwise leave it failing and say so.
Run the full suite before and after and report the counts. Do not touch .github/*, wp-theme/*, wp-plugin/*.

---
## J3: Broken workflow file addons-check.yml
Branch: `fix/addons-check-yaml` from main. PR title: "Fix invalid addons-check.yml".
GitHub reports: "Invalid workflow file: .github/workflows/addons-check.yml#L1 (Line: 6, Col: 5): you may only define one of `paths` and `paths-ignore` for a single event". The owner approves a change to THIS FILE ONLY. Read the file, keep its intent, and make the smallest valid fix (for example one `paths` list using `!` exclusions, or the single filter that matches the intent). Validate with a YAML parse and, if available, actionlint, and show the output in the PR description. Do not change any other workflow, and do not change what the workflow runs. If the intent cannot be kept, say so and propose the smallest alternative without applying it.

---
## J4: SEO titles and descriptions for the 68 glossary terms (data only)
Branch: `content/glossary-seo-meta` from main. PR title: "Glossary: SEO titles and meta descriptions for 68 terms".
Context: the glossary term pages are scored 50 to 52 out of 100 in the SEO plugin because the SEO titles and meta descriptions are too short (titles about 230 to 280 pixels, descriptions about 210 to 280 pixels). File: wp-plugin/ipob-glossary/data/glossary_terms.json (68 terms). Antigravity edits the plugin's PHP and JS, you edit ONLY this JSON file plus a new test.
Do:
1. Read the JSON and the plugin PHP (read only) to see which fields feed the SEO title and meta description. If no field exists for them, do not edit the PHP: put the proposed values in a new file n33/glossary_seo_meta.json (term slug, seo_title, seo_description) and describe in the PR how to wire it. If fields exist, update them in place.
2. Titles: 50 to 60 characters, include the term and "IPO" context, end with "| IPO Bulletin" only if the length still fits. Descriptions: 140 to 155 characters, one clear sentence in plain English that defines the term and what it means for an IPO investor. Unique for every term.
3. Accuracy rules: no investment advice, no promises, no "guaranteed", "sure-shot", "best" or "risk-free", no new facts that are not in the existing definition of that term. Where a term could look like advice (for example GMP), say it is unofficial or informational.
4. Add tests/test_glossary_seo_meta.py: all 68 terms present, lengths in range, titles and descriptions unique, banned words absent, valid JSON with unchanged slugs and definitions.
5. Do not run any importer and do not change definitions, slugs or ids.
Report: PR link, count updated, three sample titles with descriptions.
