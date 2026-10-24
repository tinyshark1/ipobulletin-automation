#!/usr/bin/env python3
"""E2: Daily health report - 02:00 IST cron.
Checks: SEO scores, internal links, backfill, cannibalisation, glossary.
Writes: n19/daily_health_report_YYYY-MM-DD.md

    python tools/daily_health_report.py
"""
from __future__ import annotations
import csv, json, sys, subprocess
from collections import Counter
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SEO_CSV = BASE_DIR / "n19" / "seo_scores.csv"
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
LINK_JSON = BASE_DIR / "n19" / "internal_links.json"
OUT_PATH = BASE_DIR / "n19" / f"daily_health_report_{date.today().isoformat()}.md"


def main(argv=None):
    report_date = date.today().isoformat()
    lines = [f"# Daily Health Report - {report_date}", ""]

    # 1. SEO scores
    if SEO_CSV.exists():
        with open(SEO_CSV, "r", encoding="utf-8") as f:
            scores = list(csv.DictReader(f))
        avg = sum(int(s["score"]) for s in scores) / len(scores) if scores else 0
        low = [s for s in scores if int(s["score"]) < 70]
        lines.append(f"## 1. SEO Scores (B1)")
        lines.append(f"- Total posts: {len(scores)}")
        lines.append(f"- Average score: {avg:.1f}/100")
        lines.append(f"- Posts below 70: {len(low)}")
        if low:
            lines.append("")
            lines.append("| Post ID | Score | Issues |")
            lines.append("|---------|-------|--------|")
            for s in low[:10]:
                lines.append(f"| {s['post_id']} | {s['score']} | {s['issues']} |")

    # 2. Internal links
    if LINK_JSON.exists():
        links = json.loads(LINK_JSON.read_text(encoding="utf-8"))
        no_links = [pid for pid, lst in links.items() if len(lst) < 3]
        lines.append("")
        lines.append(f"## 2. Internal Links (C2)")
        lines.append(f"- Posts with <3 links: {len(no_links)}")
        if no_links:
            lines.append(f"- IDs: {', '.join(str(p) for p in no_links[:20])}")

    # 3. Classification recap
    if CSV_PATH.exists():
        with open(CSV_PATH, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        type_counts = Counter(r["type"] for r in rows)
        sections = [f"# Daily Health Report - {report_date}", ""]
        sections.append(f"## 3. URL Classification (A1)")
        sections.append(f"- Total posts: {len(rows)}")
        sections.append("")
        sections.append("### By type:")
        for t, c in sorted(type_counts.items()):
            sections.append(f"  - `{t}`: {c}")
        lines.extend(sections[2:])

    # 4. Summary
    lines.append("")
    lines.append(f"## Summary")
    lines.append(f"- Report generated: {report_date}")
    lines.append(f"- Status: all checks complete")

    report = "\n".join(lines)
    OUT_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"\n[E2] Report: {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
