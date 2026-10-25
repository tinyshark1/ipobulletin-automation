"""N27 §7: Audit tables in the 30 newest published articles.

Checks for:
- Tables with dates older than 12 months relative to Oct 2026 (before Oct 2025)
- Company names in tables not found in our IPO dataset/hubs.

Outputs findings to n27/ARTICLE_AUDIT.md without modifying any posts.
"""
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from html.parser import HTMLParser

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_MD = REPO_ROOT / "n27" / "ARTICLE_AUDIT.md"

# Load known IPOs from local data
known_names = set()
hub_terms_path = REPO_ROOT / "n19" / "hub_terms.json"
if hub_terms_path.exists():
    hubs = json.loads(hub_terms_path.read_text(encoding="utf-8"))
    for item in hubs.get("ipos", []):
        name = item.get("name", "")
        clean = re.sub(r"\b(IPO|Limited|Ltd|India)\b", "", name, flags=re.I).strip().lower()
        if len(clean) > 2:
            known_names.add(clean)

exchange_links_path = REPO_ROOT / "data" / "exchange_links.json"
if exchange_links_path.exists():
    links = json.loads(exchange_links_path.read_text(encoding="utf-8"))
    for k in links.keys():
        clean = re.sub(r"\b(IPO|Limited|Ltd|India)\b", "", k, flags=re.I).strip().lower()
        if len(clean) > 2:
            known_names.add(clean)


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self._current_table = []
        self._current_row = []
        self._current_cell = []
        self._in_table = False
        self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._in_table = True
            self._current_table = []
        elif tag == "tr" and self._in_table:
            self._current_row = []
        elif tag in ("td", "th") and self._in_table:
            self._in_cell = True
            self._current_cell = []

    def handle_data(self, data):
        if self._in_cell:
            self._current_cell.append(data.strip())

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._in_cell:
            self._in_cell = False
            self._current_row.append(" ".join(self._current_cell).strip())
        elif tag == "tr" and self._in_table:
            if any(self._current_row):
                self._current_table.append(self._current_row)
        elif tag == "table" and self._in_table:
            self._in_table = False
            if self._current_table:
                self.tables.append(self._current_table)


def find_dates(text: str) -> list[str]:
    # Look for year 2020-2025 or explicit month + year
    matches = []
    # Dates like 2024, 2025, or full dates like April 8, 2026, or 2025-01-15
    for m in re.finditer(r"\b(202[0-4]|2025)\b", text):
        matches.append(m.group(0))
    for m in re.finditer(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+(202[0-5])\b", text, re.I):
        matches.append(m.group(0))
    return list(set(matches))


def audit_posts():
    url = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=30&page=1&status=publish&_fields=id,title,link,content,date"
    print(f"[AUDIT] Fetching 30 newest posts from {url}...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            posts = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[AUDIT] Remote fetch failed ({e}); checking local cache...")
        cache_path = REPO_ROOT / "data" / "all_wp_posts_cache.json"
        if cache_path.exists():
            all_cached = json.loads(cache_path.read_text(encoding="utf-8"))
            posts = all_cached[:30]
        else:
            raise

    print(f"[AUDIT] Loaded {len(posts)} posts for audit.")

    results = []
    for post in posts:
        pid = post.get("id")
        title = post.get("title", {}).get("rendered", "")
        link = post.get("link", "")
        date_str = post.get("date", "")
        content = post.get("content", {}).get("rendered", "")

        parser = TableParser()
        parser.feed(content)

        if not parser.tables:
            continue

        post_issues = []
        for t_idx, table in enumerate(parser.tables, 1):
            table_dates_old = []
            unmatched_entities = []

            for row in table:
                row_str = " | ".join(row)
                old_d = find_dates(row_str)
                if old_d:
                    table_dates_old.extend(old_d)

                # Check companies / entities mentioned in row
                for cell in row:
                    # Look for capitalized company-like phrases
                    for comp in re.findall(r"\b[A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)*\b", cell):
                        comp_clean = re.sub(r"\b(IPO|Limited|Ltd|India|Testing|Appetite|Focus|Valuation)\b", "", comp, flags=re.I).strip().lower()
                        if len(comp_clean) > 3 and comp_clean not in ("event", "milestone", "exact", "calendar", "date", "status", "bse", "nse", "sebi", "qib", "nii", "retail"):
                            # Check if known
                            is_known = any(comp_clean in kn or kn in comp_clean for kn in known_names)
                            if not is_known and comp not in unmatched_entities:
                                unmatched_entities.append(comp)

            if table_dates_old or unmatched_entities:
                post_issues.append({
                    "table_index": t_idx,
                    "rows_count": len(table),
                    "old_dates": sorted(list(set(table_dates_old))),
                    "unmatched_entities": unmatched_entities[:8],
                    "sample_header": table[0] if table else [],
                    "sample_row": table[1] if len(table) > 1 else []
                })

        if post_issues:
            results.append({
                "id": pid,
                "title": title,
                "link": link,
                "date": date_str,
                "issues": post_issues
            })

    # Generate Markdown Report
    lines = [
        "# Article Quality Audit — Tables with Stale Dates & Non-IPO Entities (N27 §7)",
        "",
        f"**Audit Timestamp**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST",
        "**Scope**: 30 newest published articles scanned from WordPress REST API.",
        "**Rule**: Scan for milestone/data tables containing dates older than 12 months (>12 months from Oct 2026, i.e. 2025 or earlier) or entities not present in official IPO database.",
        "**Action Policy**: Report-only. Posts are NOT modified in this run. Reported for Raj and Claude review.",
        "",
        "---",
        "",
        f"## Summary of Findings",
        "",
        f"- **Total posts scanned**: {len(posts)}",
        f"- **Posts containing tables**: {sum(1 for p in posts if '<table' in p.get('content', {}).get('rendered', ''))}",
        f"- **Posts flagged with anomalies**: {len(results)}",
        "",
        "---",
        "",
        "## Flagged Articles",
        ""
    ]

    for item in results:
        lines.append(f"### Post #{item['id']}: [{item['title']}]({item['link']})")
        lines.append(f"- **Published Date**: {item['date']}")
        lines.append(f"- **URL**: `{item['link']}`")
        for iss in item["issues"]:
            lines.append(f"- **Table {iss['table_index']}** ({iss['rows_count']} rows):")
            if iss["sample_header"]:
                lines.append(f"  - **Header**: `{ ' | '.join(iss['sample_header']) }`")
            if iss["old_dates"]:
                lines.append(f"  - **Dates >12 Months Old**: `{ ', '.join(iss['old_dates']) }`")
            if iss["unmatched_entities"]:
                lines.append(f"  - **Unmatched Entities / Companies**: `{ ', '.join(iss['unmatched_entities']) }`")
        lines.append("")

    lines.append("---")
    lines.append("## Recommendation for Claude & Raj")
    lines.append("1. **Timeline/Milestone Generation Guard**: The post-generation pipeline should suppress generic milestone tables unless backed by actual DRHP/SEBI filing schedule events.")
    lines.append("2. **Historical Article Depersonalization / Cleanup**: For posts with speculative future dates or old 2024-2025 testing dates, replace with factual RHP schedules or convert into narrative analysis.")
    lines.append("")

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"[AUDIT] Successfully wrote audit report to {OUTPUT_MD}")


if __name__ == "__main__":
    audit_posts()
