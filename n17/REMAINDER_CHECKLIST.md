# REMAINDER checklist (24 Oct 2026) — ticked as each item lands

1. [x] Part 5: sticky table header + zebra rows + mobile scroll fade (CSS, `style.css`)
2. [x] Part 5: contrast AA check by computed values (test)
3. [x] Part 4: "GMP (unofficial)" header, dated years on upcoming rows, "Closed" homepage pill, mobile menu complete
4. [x] Part 3: FAQPage (6 Q) + strengths/risks/valuation/KPI/lead-manager blocks, hidden when empty
5. [x] Part 11: "open today / closing soon" mail partial + unit test
6. [x] Part 7: `tools/orphans.py`
7. [x] Part 8: categories audit script + CSV (dry-run only)
8. [ ] Part 6 glossary: 43 terms + lengthen 8 (batches of 8) — IN PROGRESS, see batches below
9. [x] Part 2 (R2/Z1/Z2): one `ipob_all_issues()` drives every list table; `ipob_editor_intro()` strips any `<table>` and "Opening Soon"/"DRHP queue" block from the editor at render; open/recently-closed are non-empty from fixtures (14 assertions)
10. [ ] Part 4: year/board/month list pages, Sign In modal target — PARTIAL
11. [ ] Part 7: sub-sitemaps, news sitemap, social cards, multi-H1, WebP, preload/preconnect, alt-text, excerpts, weight table
12. [ ] Part 9.2 + 9.4: milestone engine, premium wiring
13. [ ] Part 10: sign-in modal logo/focus trap (ipob-accounts not present in this repo)
14. [ ] Part 11 rebuild: zips, README, REPORT_MASTER, STATUS

## Glossary batches
- [ ] batch 1/8 (8 terms written + committed)
- [ ] batch 2/8 … (remaining 43 + 8 lengthened)

## BLOCKED with reason
- Part 2 "pipeline table" counter and "Opening Soon" placeholder row: neither exists in the theme — the pipeline
  table and that row are produced by the Antigravity data pipeline (post_content / another repo), outside this fence.
- Part 10 sign-in modal: `wp-plugin/ipob-accounts/` is not present in this checkout; nothing to edit here.
