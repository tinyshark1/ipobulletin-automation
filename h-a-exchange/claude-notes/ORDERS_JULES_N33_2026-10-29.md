# ORDERS FOR JULES — N33: data, tests and audit tasks for ipobulletin.com. Claude, 29 Oct 2026

Repo: tinyshark1/ipobulletin-automation on GitHub.
Branch: create `jules/n33` from `origin/main`. Open pull requests into `main`. Never merge. Never push to main. Never touch `.github/*`, `wp-plugin/*`, `wp-theme/*`, `FINAL_UPLOAD/*`, `data/*`, secrets, or the live site.
NO-DECISION RULE: ask nothing, finish everything, report once.

Why you (Jules): these are self-contained Python and test tasks, plus audit writing, that can be done from the repo alone. Antigravity has a separate order (ORDERS_AG_N33) for the WordPress theme and plugins. Don't do those.

## Tasks

### 1. Test the bridge push guards (tools/push_ipo_data.py)
- Add tests for: shrink guard (refuses when the cleaned payload has under 50% of the current bridge rows, prints "refusing shrink", exits 0); network error exits non-zero and prints the HTTP status; the app password and API key never appear in any printed output.
- Use the fixture tests/fixtures/api_site_bundle_2026-10-25.json. Mock the network; no live calls.
- Open PR 1.

### 2. Test the timeline rule (T+3 working days)
- Write a pure function test for the rule: allotment = close + 1 working day; refund and credit = close + 2 working days; listing = close + 3 working days; weekends skipped (Sat and Sun). Use the case close Wed 29 Oct 2026 → allotment Fri 30 Oct, refund and credit Mon 2 Nov, listing Tue 3 Nov.
- If the function already exists in research/ or tools/, test it. If not, write it in tools/ipo_dates.py and test it. Do not change the theme.
- Open PR 2.

### 3. Glossary terms accuracy audit (read-only)
- Read wp-plugin/ipob-glossary/data/glossary_terms.json (68 terms). For each term, check the definition is factually right for Indian IPOs (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker, anchor, QIB, NII, T+3, etc.).
- Write n33/GLOSSARY_AUDIT.md: term, current definition, problem (or "OK"), suggested fix. Do not edit the JSON file in this PR.
- Flag any definition that could mislead a retail reader. Keep the tone neutral.
- Open PR 3 (the audit file only).

### 4. Write the external scheduler runbook (docs only)
- Write n33/EXTERNAL_TRIGGER_RUNBOOK.md: how a free external cron service (for example cron-job.org) can call GitHub's workflow_dispatch API for morning-brief.yml at 02:00 UTC. Include the exact HTTP request, the headers, what token scope is needed, and where Raj should store the token. Do not include any real token.
- State clearly that this is an option for Raj to choose; it is not set up.
- Open PR 4.

### 5. Email list checks (read-only)
- Read the ipob-mail plugin's REST endpoints and tools/morning_brief.py. List every field the Morning Brief reads from WordPress, and whether each has a test. Write n33/MAIL_CONTRACT.md. Don't change code.

## Report (once)
- For each task: PR link (or "audit only, no PR"), files changed, test counts.
- Paste the pytest summary line for the test files you added.
- Anything you couldn't do, with the reason.
- Confirm: no .github, no wp-plugin or wp-theme changes, nothing merged, nothing pushed to main.
