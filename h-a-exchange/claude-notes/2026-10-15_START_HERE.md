# START HERE: instructions for Antigravity (15 Oct 2026)

From Raj (owner), written by Claude (manager/reviewer). You are the builder.

1. Read `h-a-exchange/claude-notes/2026-10-14_MASTER_BRIEF.md` fully (incl. Appendix A and B). It replaces all earlier messages. Follow its rules and DO NOT TOUCH list strictly.
2. Then this file's extra tasks below.

## Status
- GitHub billing fixed: Pro plan; Actions budget $20/month with a hard stop (set by Claude). Do not change billing.
- Minutes are still limited until your cost-cut PR is merged: run tests locally, never trigger workflow runs for testing.

## COST TARGET (top priority, part of brief section 2)
Total GitHub Actions usage across ALL my repos must stay **under 1,800 minutes/month**, with ZERO loss of work: same 10 posts/day, every gate and the daily audit kept, thehinduclub-portal and other repos keep working.

1. Measure minutes per workflow per repo (last 14 days); report the table.
2. `publish.yml`: hourly at :07 IST, 07:07–22:07 (`cron: '37 1-16 * * *'`).
3. Early exit: the FIRST step (before checkout/pip) checks if this hour's slot is filled or the daily cap reached, and ends the job in seconds if so.
4. pip cache, shallow checkout (`fetch-depth: 1`), no unnecessary artifact uploads.
5. Merge welcome / alerts / bounces / winback / seo-audit / monitor into one daily maintenance workflow where safe (or lowest safe frequency).
6. CI only on `pull_request` with paths-ignore (docs, notes, skills, .agent, *.md).
7. `timeout-minutes` and `concurrency` on every job.
8. Check thehinduclub-portal workflows the same way (PR there too).
9. In the PR, show before/after estimated minutes per month.
10. Proposal only (don't build): moving publishing to Cloud Run free tier so GitHub minutes drop near zero.

## Extra tasks
A. Check whether any workflow commits/pushes to main (e.g. data/state files via GITHUB_TOKEN). List each in your report. Do NOT enable branch protection yourself.
B. Add `CODEOWNERS` naming @tinyshark1 as owner of everything.
C. Add `.github/pull_request_template.md` with checklist: full test count (passed/failed of ~534), DO NOT TOUCH list checked, what changed, how to verify, screenshots/links, rollback steps.
D. One GitHub Issue per brief section (1–8) on a Projects board: To do / Doing / Review / Done. Keep it updated.

## First report: `h-a-exchange/antigravity-notes/DAILY_2026-10-15.md`
1. Publishing resumed after billing fix? (time + link of first new post)
2. GA4 theme v3.7.4 discarded? (confirm)
3. Minutes-per-workflow table + cost-cut PR link with full test count
4. The 22 keyword-edited posts (before/after)
5. Answer to task A

Keep the report short (under 60 lines) so Claude can review it cheaply. When unsure, write in `QUESTIONS.md` and wait for Raj.
