"""
One-off offline cleaner tool for exported post HTML / JSON (ORDERS H2).
Scans posts, removes malformed style attributes (background- color), checks for unclosed
tags/tables and abrupt ends, and outputs a list of fixed posts.
Does NOT modify the live site.
"""

import argparse
import json
import re
import sys
from pathlib import Path

def sanitize_html_content(html: str) -> tuple:
    fixes = []
    malformed_bg = len(re.findall(r"background-\s+color\s*:", html, re.I))
    if malformed_bg:
        html = re.sub(r"background-\s+color\s*:", "background-color:", html, flags=re.I)
        fixes.append(f"sanitized {malformed_bg} malformed background- color style attribute(s)")

    for prop in ["image", "size", "weight", "radius"]:
        p_count = len(re.findall(rf"(?:background|font|border)-\s+{prop}\s*:", html, re.I))
        if p_count:
            html = re.sub(rf"(background|font|border)-\s+{prop}\s*:", rf"\1-{prop}:", html, flags=re.I)
            fixes.append(f"sanitized {p_count} malformed style property attribute(s)")

    open_tables = html.lower().count("<table")
    close_tables = html.lower().count("</table")
    unclosed_table = open_tables != close_tables

    clean_body = re.sub(r'<script.*?</script>', '', html, flags=re.DOTALL | re.I)
    clean_body = re.sub(r'<style.*?</style>', '', clean_body, flags=re.DOTALL | re.I)
    clean_body = re.sub(r'<[^>]+>', ' ', clean_body).strip()
    abrupt_end = False
    if clean_body:
        last_word = clean_body.split()[-1]
        if not any(clean_body.endswith(p) for p in ('.', '!', '?', ':', '"', "'", '—', '…', ']', ')', '}')) and len(last_word) > 1:
            abrupt_end = True

    return html, fixes, unclosed_table, abrupt_end

def main():
    parser = argparse.ArgumentParser(description="One-off cleaner for exported WordPress posts")
    parser.add_argument("--input", required=True, help="Input export JSON or HTML file")
    parser.add_argument("--output-report", default="cleaned_posts_report.json", help="Path to output report")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"Error: input file {in_path} does not exist.")
        sys.exit(1)

    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    posts = data if isinstance(data, list) else [data]
    results = []

    for p in posts:
        content = p.get("content", "")
        if isinstance(content, dict):
            content = content.get("rendered", "")
        clean_html, fixes, unclosed_tbl, abrupt = sanitize_html_content(content)
        if fixes or unclosed_tbl or abrupt:
            results.append({
                "id": p.get("id"),
                "title": p.get("title", {}).get("rendered", "") if isinstance(p.get("title"), dict) else p.get("title"),
                "fixes": fixes,
                "unclosed_table": unclosed_tbl,
                "abrupt_end": abrupt
            })

    out_path = Path(args.output_report)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"Analyzed {len(posts)} posts. Found {len(results)} posts needing fixes. Report saved to {out_path}.")

if __name__ == "__main__":
    main()
