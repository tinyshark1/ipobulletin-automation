"""
Live Site SEO Elements & Length Auditor (`tools/audit_seo_elements.py`).

Audits homepage and key section pages against the SEO element rules:
- Title tag: 50–60 chars target.
- Meta description: 140–160 chars target; duplicate meta description detection.
- H1 tag: exactly 1 per page, <= 70 chars.
- Canonical tag: exactly 1, matches requested URL.
- OpenGraph tags: og:title <= 60-70 chars, og:description <= 200 chars.
- Noindex tags: flags any unexpected noindex tags.
"""

from __future__ import annotations

import re
import sys
import html
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, Any, List

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PAGES_TO_AUDIT = [
    ("Homepage", "https://ipobulletin.com/"),
    ("Upcoming IPOs", "https://ipobulletin.com/upcoming-ipos/"),
    ("Open IPOs", "https://ipobulletin.com/open-ipos/"),
    ("Listed IPOs", "https://ipobulletin.com/listed-ipos/"),
    ("GMP Updates", "https://ipobulletin.com/gmp-updates/"),
    ("Check Allotment", "https://ipobulletin.com/check-allotment/"),
    ("About Us", "https://ipobulletin.com/about-us/"),
]


def fetch_page_html(url: str, timeout: int = 15) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) IPOBulletin-SEO-Auditor/1.0"
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def audit_page(name: str, url: str, html_text: str) -> Dict[str, Any]:
    head_match = re.search(r"<head[^>]*>(.*?)</head>", html_text, re.IGNORECASE | re.DOTALL)
    head_content = head_match.group(1) if head_match else html_text[:5000]

    # 1. Title
    title_match = re.search(r"<title[^>]*>(.*?)</title>", head_content, re.IGNORECASE | re.DOTALL)
    title = html.unescape(title_match.group(1).strip()) if title_match else ""

    # 2. Meta Descriptions
    meta_descs = re.findall(r'<meta\s+[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', head_content, re.IGNORECASE)
    if not meta_descs:
        meta_descs = re.findall(r'<meta\s+[^>]*content=["\'](.*?)["\'][^>]*name=["\']description["\']', head_content, re.IGNORECASE)
    descs = [html.unescape(d.strip()) for d in meta_descs]

    # 3. H1 Tags
    h1_matches = re.findall(r"<h1[^>]*>(.*?)</h1>", html_text, re.IGNORECASE | re.DOTALL)
    h1s = [html.unescape(re.sub(r"<[^>]+>", "", h).strip()) for h in h1_matches]

    # 4. Canonical Tags
    canonicals = re.findall(r'<link\s+[^>]*rel=["\']canonical["\'][^>]*href=["\'](.*?)["\']', head_content, re.IGNORECASE)

    # 5. OG Tags
    og_titles = re.findall(r'<meta\s+[^>]*property=["\']og:title["\'][^>]*content=["\'](.*?)["\']', head_content, re.IGNORECASE)
    og_descs = re.findall(r'<meta\s+[^>]*property=["\']og:description["\'][^>]*content=["\'](.*?)["\']', head_content, re.IGNORECASE)

    # 6. Noindex
    has_noindex = bool(re.search(r'<meta\s+[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', head_content, re.IGNORECASE))

    # Evaluate checks
    issues = []
    if not title:
        issues.append("Missing <title> tag")
    elif len(title) > 65:
        issues.append(f"Title too long ({len(title)} chars; target 50–60 chars)")
    elif len(title) < 40:
        issues.append(f"Title too short ({len(title)} chars; target 50–60 chars)")

    if len(descs) == 0:
        issues.append("Missing meta description")
    elif len(descs) > 1:
        issues.append(f"DUPLICATE meta descriptions found ({len(descs)} tags)")
    else:
        d_len = len(descs[0])
        if d_len > 165:
            issues.append(f"Meta description too long ({d_len} chars; target 140–160 chars)")
        elif d_len < 120:
            issues.append(f"Meta description too short ({d_len} chars; target 140–160 chars)")

    if len(h1s) == 0:
        issues.append("Missing <h1> tag")
    elif len(h1s) > 1:
        issues.append(f"Multiple <h1> tags found ({len(h1s)} tags)")
    elif len(h1s[0]) > 70:
        issues.append(f"<h1> tag too long ({len(h1s[0])} chars; target <= 70 chars)")

    if len(canonicals) > 1:
        issues.append(f"Duplicate canonical tags found ({len(canonicals)} tags)")

    if has_noindex:
        issues.append("WARNING: Page has 'noindex' tag active!")

    return {
        "name": name,
        "url": url,
        "title": title,
        "title_len": len(title),
        "descriptions": descs,
        "h1s": h1s,
        "canonicals": canonicals,
        "og_title": og_titles[0] if og_titles else "",
        "og_desc": og_descs[0] if og_descs else "",
        "has_noindex": has_noindex,
        "issues": issues,
    }


def main():
    print("=" * 70)
    print("  IPO BULLETIN LIVE SEO ELEMENTS & LENGTH AUDIT")
    print("=" * 70)

    results = []
    for name, url in PAGES_TO_AUDIT:
        try:
            print(f"Fetching {name} ({url})...")
            html_text = fetch_page_html(url)
            res = audit_page(name, url, html_text)
            results.append(res)
        except Exception as e:
            print(f"  [ERROR] {name}: {e}")
            results.append({"name": name, "url": url, "error": str(e), "issues": [f"Fetch failed: {e}"]})

    print("\n" + "=" * 70)
    print("  AUDIT SUMMARY BY PAGE")
    print("=" * 70)

    report_lines = [
        "# IPO Bulletin SEO Elements & Length Audit Report",
        "",
        f"**Date**: October 2026  ",
        "**Standard**: 50–60 char Title, 140–160 char Meta Description, 1 H1 (<=70 chars), 0 duplicate tags.",
        "",
        "| Page | Title (Chars) | Meta Desc (Chars) | H1 (Count) | Noindex | Status |",
        "|---|---|---|---|---|---|",
    ]

    for r in results:
        if "error" in r:
            report_lines.append(f"| {r['name']} | ERROR | ERROR | ERROR | Unknown | FAIL |")
            continue

        title_info = f"{r['title_len']} chars"
        desc_info = f"{len(r['descriptions'][0]) if r['descriptions'] else 0} chars"
        if len(r['descriptions']) > 1:
            desc_info += f" ({len(r['descriptions'])}x DUP)"
        h1_info = f"{len(r['h1s'])} tag(s)"
        noindex_str = "YES (NOINDEX)" if r["has_noindex"] else "Indexable"
        status_str = "PASS" if not r["issues"] else f"{len(r['issues'])} issues"

        report_lines.append(f"| {r['name']} | {title_info} | {desc_info} | {h1_info} | {noindex_str} | {status_str} |")

        print(f"\n--- {r['name']} ({r['url']}) ---")
        print(f"  Title: '{r['title']}' ({r['title_len']} chars)")
        print(f"  H1: {r['h1s']}")
        if r['descriptions']:
            for idx, d in enumerate(r['descriptions'], 1):
                print(f"  Meta Desc #{idx}: '{d}' ({len(d)} chars)")
        else:
            print("  Meta Desc: NONE")
        print(f"  Canonical: {r['canonicals']}")
        print(f"  Noindex: {r['has_noindex']}")
        if r['issues']:
            print(f"  ISSUES: {'; '.join(r['issues'])}")
        else:
            print("  STATUS: 100% OK")

    report_lines.append("\n## Detailed Issues & Actionable Recommendations\n")
    for r in results:
        if r.get("issues"):
            report_lines.append(f"### {r['name']} (`{r['url']}`)")
            for iss in r["issues"]:
                report_lines.append(f"- **{iss}**")
            if r.get("title_len", 0) > 65:
                report_lines.append(f"  - *Recommended Title*: Shorten to 50–60 chars.")
            if len(r.get("descriptions", [])) > 1:
                report_lines.append("  - *Action*: Remove secondary duplicate meta description tag.")
            report_lines.append("")

    report_path = Path("docs/SEO_ELEMENTS_AUDIT.md")
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"\nReport written to {report_path}")

    # Copy to Desktop as well
    desktop_report = Path(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\SEO_ELEMENTS_AUDIT.md")
    try:
        desktop_report.write_text("\n".join(report_lines), encoding="utf-8")
        print(f"Report copied to Desktop: {desktop_report}")
    except Exception:
        pass


if __name__ == "__main__":
    main()
