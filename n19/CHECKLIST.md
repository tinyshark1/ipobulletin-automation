# ORDER N19 — Progress Tracker

## Status: Part 0 in progress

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
- [ ] B1 `tools/seo_lint.py`
- [ ] B2 Publisher integration
- [ ] B3 `tools/seo_backfill.py`
- [ ] B4 Cannibalisation report

### Part C — Learning from Chittorgarh
- [ ] C1 Fixed section order
- [ ] C2 Internal linking engine
- [ ] C3 Page weight budget

### Part D — Credibility and Design
- [ ] D1 Trust pages
- [ ] D2 Design consistency
- [ ] D3 Structured data

### Part E — Self-Repair
- [ ] E1 `n19/SELF_IMPROVE_DESIGN.md`
- [ ] E2 Daily health report workflow

### Part F — Remaining
- [ ] F1 R3 ipob-accounts 1.0.4
- [ ] F2 S1-S7 SEO items
- [ ] F3 Glossary import (51 terms)
- [ ] F4 N18 leftovers

### Part G — Final Package
- [ ] G1 Rebuild zips, Desktop sync, SHA256 list
- [ ] G2 `n19/REPORT.md` final
