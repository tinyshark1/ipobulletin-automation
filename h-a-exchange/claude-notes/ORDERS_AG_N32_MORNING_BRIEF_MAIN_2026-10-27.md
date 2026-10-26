# ORDERS FOR ANTIGRAVITY — N32: Morning Brief 07:30 IST fix on main (small PR). Claude, 27 Oct 2026

Repo: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation (real repo path only).
NO-DECISION RULE: ask nothing, finish everything, report once.
Never merge. Never push to main directly. Never touch .github/*, wp-plugin/*, wp-theme/*, FINAL_UPLOAD/*, data/*, secrets, or the live site.

## Why
The Morning Brief job runs from main (.github/workflows/morning-brief.yml, cron 0 2 * * * = 07:30 IST). main's tools/morning_brief.py has no send window, so a late GitHub start sends at any hour (the 13:08 IST email on 27 Oct). The fix exists on origin/theme/v409-n31 (commit d5bd1691 and later) but that branch is not going to main. This order moves only the Morning Brief fix.

## Steps
1. `git fetch origin`
2. `git checkout -b fix/morning-brief-ist origin/main`
3. Copy ONLY these files from origin/theme/v409-n31 (use `git checkout origin/theme/v409-n31 -- <path>`):
   - tools/morning_brief.py
   - tests/test_morning_brief_n30.py
   If a copied file imports something that does not exist on main (for example a mailer module), copy that module too, but list every extra file in the report. Do not copy anything else.
4. Behaviour that must be true (check in the code and tests):
   - Daily brief sends only between 07:25 and 08:30 IST (Asia/Kolkata, via zoneinfo). Outside the window: log "[BRIEF] skipped: outside window" and exit 0.
   - Sunday roundup window 08:55 to 10:00 IST (weekly flag).
   - One send per IST date (idempotency key). A second run on the same IST date sends nothing.
   - --force bypasses the window and idempotency checks; it is for manual use only.
   - No naive datetime.now() or date() in the send path.
5. Run `python -m pytest tests/test_morning_brief_n30.py -q` (no PYTHONUTF8). Then the full pytest with `python -m pytest tests -q --ignore=tests/test_entity_extraction.py --ignore=tests/test_thumbnails_v2.py`. Report the counts. If any test that was passing on main now fails, fix it in this PR or stop and report.
6. Commit with message "Morning Brief: send only 07:25-08:30 IST, once per IST date" and the two Co-Authored-By / Claude-Session lines from the repo rules.
7. Push `fix/morning-brief-ist`. Open a pull request into main titled "Morning Brief: 07:30 IST window and daily idempotency". Do NOT merge it.
8. Do NOT change .github/workflows/morning-brief.yml. Do NOT add a retry cron. Do NOT touch ipob-mail (its plugin upload is a separate step for Raj).

## Report (once)
- Branch and head commit.
- PR number and link.
- Files changed (exact list), and any extra file copied and why.
- Test counts: morning brief test file, and full pytest.
- Confirmation of the no-touch list above.
