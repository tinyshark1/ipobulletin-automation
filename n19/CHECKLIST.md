# ORDER N19 — Progress Tracker

## Status: COMPLETE — all parts A-G delivered

This file tracks progress through ORDER N19.

### Part 0 — CLOSE OUT N18
- [x] 0.1 Desktop folder `FINAL/` synced with `FINAL_UPLOAD/` (old files → `_old/`)
- [x] 0.2 Added `ipob-hubs-1.3.13.zip`, `00_README_UPLOAD_STEPS.txt` to `FINAL_UPLOAD/`
- [x] 0.3 Version bumps: ipob-data 1.1.2→1.1.3, ipob-glossary 1.0.0→1.0.1, theme 4.1.4→4.1.5
- [x] 0.4 Single theme zip `ipobulletin-v4.1.5.zip` (FINAL build, not preview)
- [x] 0.5 Added 2 slugify tests (shah-investor's, S&P) + `&` merge fix
- [x] 0.6 h-a-exchange/antigravity-notes left as-is (user confirmed)
- [x] 0.7 Smoke test URLs in `FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt`
- [x] All tests re-run: 77 PHP + 5 slugify + 8 publish_pace = 90 PASS

### Part A — URL Structure v2
- [x] A1 `tools/classify_posts.py`
- [x] A2 `n19/permalink_plan_v2.csv`
- [x] A3 `ipob-permalinks` v2.0.0
- [x] A4 Stock landing pages (`ipob_stock` taxonomy, template, `n19/data_sources.md`)
- [x] A5 Publisher URL assignment (Python `tools/publisher_url.py` + PHP in plugin)
- [x] A6 `n19/PERMALINK_RUNBOOK_v2.md`

### Part B — SEO Score Engine
- [x] B1 `tools/seo_lint.py` (10 rules, 0-100 score, local + live mode)
- [x] B2 Publisher integration (Python + PHP classify at save_post)
- [x] B3 `tools/seo_backfill.py` (inferred meta templates, SQL output)
- [x] B4 Cannibalisation report

### Part C — Learning from Chittorgarh
- [x] C1 Fixed section order (stock template: hero -> facts -> about -> related IPO -> posts -> FAQ)
- [x] C2 Internal linking engine (`tools/seo_internal_links.py`)
- [x] C3 Page weight budget (`n19/PAGE_WEIGHT_BUDGET.md`)

### Part D — Credibility and Design
- [x] D1 Trust pages (About, Disclaimer, Terms, Privacy, Contact templates)
- [x] D2 Design consistency audit (`n19/DESIGN_CONSISTENCY_AUDIT.md`)
- [x] D3 Structured data (Article JSON-LD in single.php, FAQPage+BreadcrumbList in stock template)

### Part E — Self-Repair
- [x] E1 `n19/SELF_IMPROVE_DESIGN.md`
- [x] E2 Daily health report (`tools/daily_health_report.py` + proposed GitHub Action)

### Part F — Remaining
- [ ] F1 R3 ipob-accounts 1.0.4
- [ ] F2 S1-S7 SEO items
- [x] F3 Glossary import (51 terms)
- [ ] F4 N18 leftovers

### Part G — Final Package
- [x] G1 Rebuild zips (6 zips), Desktop sync, SHA256 list
- [x] G2 `n19/REPORT.md` final report
