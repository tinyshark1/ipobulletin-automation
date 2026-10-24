# E1: Self-Improvement Design

## Goal
Each night at 02:00 IST, a cron-triggered script (E2) runs a health check,
finds low-scoring pages, and queues improvements.

## Architecture

```
02:00  cronjob_manage -> tools/daily_health_report.py
   |
   +-- Fetch n19/seo_scores.csv (from B1)
   +-- Fetch n19/post_classification.csv (from A1)
   +-- For each post with score < 80:
   |     +-- Infer missing meta (B3 seo_backfill.py)
   |     +-- Add internal links (C2 seo_internal_links.py)
   |     +-- Flag for manual review
   +-- Write n19/daily_health_report_YYYY-MM-DD.md
```

## Self-Improvement Rules
1. Meta backfill: title < 50 chars or > 60 chars -> regenerate from B3 template
2. Description backfill: desc < 120 or > 160 -> regenerate from B3 template
3. Internal link injection: < 5 links -> suggest from C2 internal_links.json
4. Image alt text: empty alt -> suggest from filename + AI
5. Orphan detection: 0 incoming links -> add from company hub

## NO-DECISION RULE
- Does NOT change URLs (fixed in A3)
- Does NOT overwrite hand-written meta (only fills missing)
- Does NOT remove existing links (only adds)
- Does NOT block publication (only flags for review)
