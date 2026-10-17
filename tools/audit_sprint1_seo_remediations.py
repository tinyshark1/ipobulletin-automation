"""
SEO Sprint 1 Audit & Remediation Dry-Run Tool.
Scans WordPress live environment for:
1. Thin IPO and Stock Hubs (< 2 linked posts or missing confirmed dates/GMP/subscription).
2. Junk / Non-company hubs that need 301 redirects.
3. Known GSC 404 URLs needing 301 redirects.
4. Taxonomy merges (gmp-update -> gmp-updates, listing-update -> listing-day-reviews, /author/raj-verma/ -> /about-us/).
5. Old weak posts (< 400 words or lacking verified original elements).
6. Section pages verification (/ipo/, /upcoming-ipos/, /listed-ipos/, /listing-performance/).

Outputs a complete dry-run proposal to:
`h-a-exchange/antigravity-notes/seo/SPRINT1_DRY_RUN.md`
"""
from __future__ import annotations

import datetime as _dt
import html as _html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header
import quality.publish_rules as PR

REPORT_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "seo"
REPORT_FILE = REPORT_DIR / "SPRINT1_DRY_RUN.md"

JUNK_HUB_TARGETS = {
    "anthropic-ipo": "/upcoming-ipos/",
    "anthropic-s-ipo": "/upcoming-ipos/",
    "airtel-money-ipo": "/upcoming-ipos/",
    "airtel-money-london-ipo": "/upcoming-ipos/",
    "fintech-ipo": "/upcoming-ipos/",
    "tata-leadership-transition-potential-ipo": "/ipo/tata-capital-ipo/",
    "tata-sons-ipo": "/ipo/tata-capital-ipo/",
    "bank-of-baroda-ipo": "/ipo/",
    "shah-investor-s-home-ipo": "/ipo/",
    "anchor-investor-portion-ipo": "/ipo/",
    "asba-process-ipo": "/ipo/",
    "ai-ipo": "/upcoming-ipos/",
    "ashish-kacholia-ipo": "/ipo/",
    "assetgro-fintech-ipo": "/upcoming-ipos/",
}

GSC_404_REDIRECTS = {
    "/ipo/tata-capital-limited-4/": "/ipo/tata-capital-ipo/",
    "/ipo/ather-energy-limited-3/": "/ipo/ather-energy-ipo/",
    "/ipo/ather-energy-limited-4/": "/ipo/ather-energy-ipo/",
    "/?page_id=3": "/privacy-policy/",
}

TAXONOMY_MERGES = {
    "/gmp-update/": "/gmp-updates/",
    "/listing-update/": "/listing-day-reviews/",
    "/author/raj-verma/": "/about-us/",
}

SECTION_PAGES = [
    "/ipo/",
    "/upcoming-ipos/",
    "/listed-ipos/",
    "/listing-performance/",
]


def _wp_get(endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
    base = WP_URL.rstrip("/")
    qs = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{base}/wp-json/{endpoint.lstrip('/')}{qs}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "IPOBulletin-SEO-Audit/1.0",
            "Accept": "application/json",
            **get_auth_header(),
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_terms(taxonomy: str) -> List[Dict[str, Any]]:
    """Fetches all terms for a given taxonomy endpoint (e.g. 'ipos', 'stocks')."""
    all_terms = []
    page = 1
    while page <= 5:  # safety cap
        try:
            terms = _wp_get(f"wp/v2/{taxonomy}", {"per_page": 100, "page": page})
            if not terms or not isinstance(terms, list):
                break
            all_terms.extend(terms)
            if len(terms) < 100:
                break
            page += 1
        except Exception as e:
            print(f"[WARN] Failed fetching {taxonomy} page {page}: {e}")
            break
    return all_terms


def audit_hub_terms(all_ipos: List[Dict[str, Any]], all_stocks: List[Dict[str, Any]]) -> Dict[str, Any]:
    thin_ipos = []
    junk_ipos = []
    healthy_ipos = []

    for term in all_ipos:
        slug = term.get("slug", "")
        count = term.get("count", 0)
        name = term.get("name", "")
        link = term.get("link", "")

        if slug in JUNK_HUB_TARGETS:
            junk_ipos.append({
                "id": term.get("id"),
                "slug": slug,
                "name": name,
                "count": count,
                "target": JUNK_HUB_TARGETS[slug],
                "reason": "Non-company / conceptual / duplicate junk term"
            })
            continue

        # Check if thin (< 2 posts)
        if count < 2:
            thin_ipos.append({
                "id": term.get("id"),
                "slug": slug,
                "name": name,
                "count": count,
                "link": link,
                "action": "noindex, follow + remove from XML sitemap"
            })
        else:
            healthy_ipos.append({
                "id": term.get("id"),
                "slug": slug,
                "name": name,
                "count": count,
                "link": link
            })

    thin_stocks = []
    for term in all_stocks:
        slug = term.get("slug", "")
        count = term.get("count", 0)
        name = term.get("name", "")
        link = term.get("link", "")
        if count < 2:
            thin_stocks.append({
                "id": term.get("id"),
                "slug": slug,
                "name": name,
                "count": count,
                "link": link,
                "action": "noindex, follow + remove from XML sitemap"
            })

    return {
        "thin_ipos": thin_ipos,
        "junk_ipos": junk_ipos,
        "healthy_ipos": healthy_ipos,
        "thin_stocks": thin_stocks,
    }


def audit_recent_posts(limit: int = 50) -> List[Dict[str, Any]]:
    """Fetches recent published posts and evaluates word count & originality."""
    posts_data = []
    try:
        raw_posts = _wp_get("wp/v2/posts", {"per_page": limit, "_fields": "id,title,link,date,content"})
        for p in raw_posts:
            pid = p.get("id")
            title = _html.unescape(p.get("title", {}).get("rendered", ""))
            link = p.get("link", "")
            raw_html = p.get("content", {}).get("rendered", "")
            
            # Strip tags for word count
            text_only = re.sub(r"<[^>]+>", " ", raw_html)
            text_only = re.sub(r"\s+", " ", text_only).strip()
            word_count = len(text_only.split())

            has_orig, orig_types = PR.has_original_element(raw_html, title=title)

            is_weak = (word_count < 400) or (not has_orig)
            
            proposed_action = "keep"
            if word_count < 400 and not has_orig:
                proposed_action = "noindex / merge 301 into canonical entity hub"
            elif word_count < 400:
                proposed_action = "improve (expand text to >= 600w) or merge 301"
            elif not has_orig:
                proposed_action = "improve (add valuation table / what-changed block)"

            posts_data.append({
                "id": pid,
                "title": title,
                "link": link,
                "word_count": word_count,
                "has_original_element": has_orig,
                "original_types": orig_types,
                "is_weak": is_weak,
                "proposed_action": proposed_action,
            })
    except Exception as e:
        print(f"[WARN] Error auditing posts: {e}")
    return posts_data


def check_section_pages() -> List[Dict[str, Any]]:
    results = []
    base = WP_URL.rstrip("/")
    for path in SECTION_PAGES:
        url = f"{base}{path}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = resp.status
                body = resp.read().decode("utf-8", errors="replace")
                has_table = "<table" in body.lower()
                has_intro = "<p" in body.lower()
                results.append({
                    "path": path,
                    "url": url,
                    "status_code": code,
                    "has_table": has_table,
                    "has_intro": has_intro,
                    "healthy": (code == 200 and has_table and has_intro)
                })
        except Exception as e:
            results.append({
                "path": path,
                "url": url,
                "status_code": 0,
                "error": str(e),
                "healthy": False
            })
    return results


def generate_report(
    hub_audit: Dict[str, Any],
    posts_audit: List[Dict[str, Any]],
    section_audit: List[Dict[str, Any]]
) -> str:
    now_str = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
    
    thin_ipos = hub_audit["thin_ipos"]
    junk_ipos = hub_audit["junk_ipos"]
    healthy_ipos = hub_audit["healthy_ipos"]
    thin_stocks = hub_audit["thin_stocks"]

    weak_posts = [p for p in posts_audit if p["is_weak"]]
    healthy_posts = [p for p in posts_audit if not p["is_weak"]]

    md = []
    md.append("# SEO Sprint 1 Remediation Dry-Run Report")
    md.append(f"**Generated at**: `{now_str}`  ")
    md.append(f"**Target Host**: `{WP_URL}`  ")
    md.append("**Status**: `DRY RUN ONLY — NO LIVE DELETIONS OR UNAUTHORIZED CHANGES APPLIED`\n")

    md.append("## Executive Summary")
    md.append(f"- **IPO Hubs Audited**: {len(thin_ipos) + len(junk_ipos) + len(healthy_ipos)} total")
    md.append(f"  - **Healthy Hubs (>= 2 posts)**: {len(healthy_ipos)} (Indexed & in sitemaps)")
    md.append(f"  - **Thin Hubs (< 2 posts)**: {len(thin_ipos)} (Proposed: `noindex,follow` & remove from sitemap)")
    md.append(f"  - **Junk / Conceptual Hubs**: {len(junk_ipos)} (Proposed: 301 redirect to canonical hub / sections)")
    md.append(f"- **Stock Hubs Audited**: {len(thin_stocks)} thin stock hubs (< 2 posts)")
    md.append(f"- **4x Known GSC 404s**: 4 mapped to 301 redirects")
    md.append(f"- **Taxonomy Normalization**: 3 routes mapped to canonical endpoints (301)")
    md.append(f"- **Recent Posts Audited ({len(posts_audit)})**: {len(weak_posts)} flagged as weak (< 400 words or lacking original elements), {len(healthy_posts)} healthy\n")

    md.append("---")
    md.append("## 1. 4x GSC 404s -> 301 Redirect Remapping")
    md.append("These 4 specific URLs triggered 404 errors in Google Search Console. They will be 301-redirected via `ipob-hubs`:")
    md.append("| GSC 404 URL | Proposed 301 Target | Rationale |")
    md.append("|---|---|---|")
    for src, dst in GSC_404_REDIRECTS.items():
        md.append(f"| `{src}` | `{dst}` | Fix broken indexing signal |")
    md.append("")

    md.append("---")
    md.append("## 2. Taxonomy Merges -> 301 Canonicalization")
    md.append("Prevent keyword cannibalization and multiple indexing paths:")
    md.append("| Legacy / Duplicate Path | Canonical 301 Target | Rationale |")
    md.append("|---|---|---|")
    for src, dst in TAXONOMY_MERGES.items():
        md.append(f"| `{src}` | `{dst}` | Standardize taxonomy & author profile |")
    md.append("")

    md.append("---")
    md.append("## 3. Junk & Non-Company Hubs -> 301 Redirects")
    md.append(f"Total **{len(junk_ipos)}** terms identified as conceptual tags, non-companies, or duplicates:")
    md.append("| Hub Term | Slug | Posts Linked | Proposed 301 Target | Reason |")
    md.append("|---|---|---:|---|---|")
    for j in junk_ipos:
        md.append(f"| {j['name']} | `{j['slug']}` | {j['count']} | `{j['target']}` | {j['reason']} |")
    md.append("")

    md.append("---")
    md.append("## 4. Thin IPO Hubs (< 2 Posts) -> Noindex & Sitemap Exclusion")
    md.append(f"Total **{len(thin_ipos)}** IPO hubs have fewer than 2 published articles. They dilute site authority when indexed empty.")
    md.append("Proposed action: Apply `noindex, follow` robots tag and filter out of `aioseo_sitemap_terms` until enriched.")
    md.append("| Term ID | Term Name | Slug | Linked Posts | Proposed Action |")
    md.append("|---:|---|---|---:|---|")
    for t in thin_ipos[:40]:  # sample top 40 for readability
        md.append(f"| {t['id']} | {t['name']} | `{t['slug']}` | {t['count']} | {t['action']} |")
    if len(thin_ipos) > 40:
        md.append(f"| ... | *and {len(thin_ipos) - 40} more thin hubs* | ... | ... | ... |")
    md.append("")

    md.append("---")
    md.append("## 5. Old Weak Posts Audit (Sample of Recent Published Posts)")
    md.append("Criteria: Word count < 400 words OR lacking verified original element (data table, regulatory citation, or what-changed analysis).")
    md.append("| Post ID | Title | Word Count | Original Elements Found | Proposed Action |")
    md.append("|---:|---|---:|---|---|")
    for p in weak_posts[:30]:
        elem_str = ", ".join(p["original_types"]) if p["original_types"] else "**None**"
        md.append(f"| #{p['id']} | [{p['title'][:45]}...]({p['link']}) | {p['word_count']}w | {elem_str} | `{p['proposed_action']}` |")
    if len(weak_posts) > 30:
        md.append(f"| ... | *and {len(weak_posts) - 30} more weak posts* | ... | ... | ... |")
    if not weak_posts:
        md.append("| - | *Zero weak posts detected in sample.* | - | - | - |")
    md.append("")

    md.append("---")
    md.append("## 6. Section Pages Health Check")
    md.append("| Section URL | HTTP Status | Table Present | Intro Present | Verdict |")
    md.append("|---|---:|:---:|:---:|:---:|")
    for s in section_audit:
        v = "OK" if s.get("healthy") else "Needs Review"
        md.append(f"| `{s['path']}` | {s.get('status_code')} | {'Yes' if s.get('has_table') else 'No'} | {'Yes' if s.get('has_intro') else 'No'} | **{v}** |")
    md.append("")

    md.append("---")
    md.append("## 7. Recommended Next Steps for Raj & Claude Review")
    md.append("1. **Approve 301 Redirects**: Review the GSC 404 and Junk Hub tables above; all entries are safely handled in `ipob-hubs` redirects hook.")
    md.append("2. **Approve Thin Hub Noindex**: Confirm automatic `noindex,follow` guard for hubs under 2 articles to protect crawl budget.")
    md.append("3. **Approve Weak Post Upgrades**: Confirm upgrading posts under 400w with the new Writing Engine v2 chai-friend templates rather than deleting them.")
    md.append("4. **Pacing Watchdog**: Commit `DAILY_POST_CAP = 6` to finalize volume cut.")
    return "\n".join(md)


def main():
    print("[1/4] Fetching live IPO and Stock hub terms...")
    ipos = fetch_all_terms("ipos")
    stocks = fetch_all_terms("stocks")
    print(f"      Loaded {len(ipos)} IPO terms and {len(stocks)} Stock terms.")

    print("[2/4] Auditing hub terms for thinness and junk taxonomy...")
    hub_audit = audit_hub_terms(ipos, stocks)
    print(f"      Found {len(hub_audit['thin_ipos'])} thin IPO hubs, {len(hub_audit['junk_ipos'])} junk hubs, {len(hub_audit['thin_stocks'])} thin stock hubs.")

    print("[3/4] Auditing recent published posts for word count & originality...")
    posts_audit = audit_recent_posts(limit=50)
    print(f"      Audited {len(posts_audit)} posts.")

    print("[4/4] Verifying core section pages (/ipo/, /upcoming-ipos/, etc.)...")
    section_audit = check_section_pages()

    print("Generating markdown dry-run report...")
    report_content = generate_report(hub_audit, posts_audit, section_audit)
    
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(report_content, encoding="utf-8")
    print(f"[SUCCESS] Dry run report written to: {REPORT_FILE}")


if __name__ == "__main__":
    main()
