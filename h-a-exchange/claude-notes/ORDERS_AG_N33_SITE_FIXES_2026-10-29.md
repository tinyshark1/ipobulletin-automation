# ORDERS FOR ANTIGRAVITY — N33: live-site fixes on the 4.0.9 theme and plugins. Claude, 29 Oct 2026

Repo: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation (real repo path only).
Branch: create `theme/v409-n33` from `origin/theme/v409-n31`. Never merge. Never push to main. Never touch `.github/*`, `wp-plugin/ipob-permalinks`, `data/*`, secrets, or the live WordPress site.
NO-DECISION RULE: ask nothing, finish everything, report once.

Why you (AG): you own the WordPress theme, plugins, packaging and local PHP/pytest runs. Jules has a separate order (ORDERS_JULES_N33) for the Python data and audit tasks. Don't do those.

## Tasks (in this order)

### 1. Glossary links missing on live pages (highest priority)
Live check 29 Oct: company page /ipo/sfc-environmental-technologies-ipo shows "Lot size" and "GMP" as plain text, not links. Glossary terms exist in WordPress (68 ipob_term posts) and the plugin ipob-glossary 1.1.1 loads on the homepage.
- Find where the 4.1.x line calls the glossary auto-linking and tooltip hooks (search for `ipob_glossary`, `ipob-glossary`, `glossary.js`, `ipob_term` in wp-theme/ipobulletin-v4 and wp-plugin/ipob-glossary).
- Confirm the 4.0.9 folder (`wp-theme/ipobulletin-v4-409`) calls the same hooks. If it doesn't, add them.
- Add the "Terms used on this page" strip to company pages (taxonomy-ipob_ipo.php) linking lot size, price band, GMP, ASBA, allotment, SME IPO, market maker. Only show terms that exist as glossary posts.
- Test: a fixed post fixture with the words "lot size" and "GMP" renders a link to the glossary term; the strip is present on a company page fixture.

### 2. Company page fixes (from the 29 Oct screenshot)
- Remove the stray "SI" chip above the lot calculator. Find its source and delete it.
- Subscription box: when bidding has not closed or day 1 data is missing, show "Bidding data appears after day 1" instead of a dash.
- Documents section: confirm it renders (RHP/DRHP/prospectus links, or "Documents will appear here once the offer document is filed"). Add it if missing.
- Test: no "—" placeholder in the subscription box when there is no data; no stray chip text; Documents heading present.

### 3. Morning Brief: prepare, do not decide
The send window decision belongs to Raj. Do NOT change the window in tools/morning_brief.py.
- Write n33/MORNING_BRIEF_OPTIONS.md with the current behaviour (window 07:25–08:30 IST, skip otherwise), the last four runs (from `gh run list --workflow morning-brief.yml`, with their UTC and IST times), and two implementation sketches for Raj to choose from: (A) an external scheduler calling workflow_dispatch at 02:00 UTC, and (B) a widened window with the wording change it would need. Don't implement either.
- Make sure the job's SEND=true manual dispatch still works with `--force` (test only; do not run it live).

### 4. Packaging and checks
- Rebuild FINAL_UPLOAD only if files under wp-theme/ipobulletin-v4-409 or wp-plugin/ipob-data, ipob-accounts, ipob-glossary changed. Otherwise leave FINAL_UPLOAD unchanged.
- Run `php -l` on every changed PHP file and the PHP test runner (`python tests/run_php_tests.py`). Paste the summary line.
- Run pytest for the morning brief files only: `python -m pytest tests/test_morning_brief_n30.py tests/test_morning_brief.py -q`.

## Report (once)
- Branch and head commit.
- For each task 1–4: done / not done, and the file list changed.
- The PHP and pytest summary lines (paste them).
- Anything you couldn't do, with the reason.
- Confirm: no .github, no ipob-permalinks, no live changes, nothing merged.
