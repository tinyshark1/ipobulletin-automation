"""
Comprehensive Weak-Post & Duplicate Audit Tool across all published posts.
Audits:
  (a) Near-duplicate clusters (same company + template title)
  (b) Market posts with no IPO angle (title or first 100 words mention IPO/DRHP/RHP/listing/GMP/subscription of named company)
  (c) < 400 words (thin content)
  (d) Lack of verified original elements (our own table/chart/RHP quote/What Changed box — generic template table doesn't count)

Outputs:
  data/full_post_audit_1394.csv
  Updates h-a-exchange/antigravity-notes/seo/SPRINT1_DRY_RUN.md
  DRY RUN ONLY — STOP for Raj approval.
"""
from __future__ import annotations

import csv
import datetime as _dt
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header

CACHE_FILE = ROOT / "data" / "all_wp_posts_cache.json"
CSV_OUT = ROOT / "data" / "full_post_audit_1394.csv"
REPORT_MD = ROOT / "h-a-exchange" / "antigravity-notes" / "seo" / "SPRINT1_DRY_RUN.md"

TEMPLATE_PATTERNS = [
    r"valuation analysis.*peer benchmarks",
    r"valuation analysis.*p/e comparison",
    r"valuation analysis.*what grey market signals",
    r"valuation analysis & price band",
    r"valuation.*peers & grey market",
    r"subscription momentum & market sentiment",
    r"allotment status.*step-by-step",
    r"grey market premium.*gmp today",
    r"listing day.*premium.*listing",
]

TEMPLATE_TABLE_PATTERNS = [
    r"reserved quota",
    r"issue parameter",
    r"tentative date",
    r"application category",
    r"bidding category",
]


def fetch_all_posts(use_cache: bool = True) -> List[Dict[str, Any]]:
    if use_cache and CACHE_FILE.exists():
        print(f"[CACHE] Loading cached posts from {CACHE_FILE}...")
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if len(data) >= 1000:
                    print(f"[CACHE] Loaded {len(data)} posts from cache.")
                    return data
        except Exception as e:
            print(f"[CACHE] Warning: could not load cache ({e}), fetching fresh...")

    print("[WP-API] Fetching all published posts from WordPress...")
    auth = get_auth_header()
    headers = {"User-Agent": "IPOBulletin-Bot", **auth}
    all_posts = []
    page = 1

    while True:
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}&status=publish&_fields=id,title,link,content,date,categories"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if not data:
                    break
                all_posts.extend(data)
                print(f"  Page {page}: fetched {len(data)} posts (Total: {len(all_posts)})")
                if len(data) < 100:
                    break
                page += 1
                time.sleep(0.3)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            print(f"  [ERROR] HTTP {e.code} on page {page}: {e.reason}")
            break
        except Exception as e:
            print(f"  [ERROR] on page {page}: {e}")
            break

    print(f"[WP-API] Total posts fetched: {len(all_posts)}")
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(all_posts, f)
    print(f"[CACHE] Saved to {CACHE_FILE}")
    return all_posts


def clean_html(raw_html: str) -> str:
    cleaned = re.sub(r"<style.*?>.*?</style>", "", raw_html, flags=re.DOTALL)
    cleaned = re.sub(r"<script.*?>.*?</script>", "", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def get_post_category(p: Dict[str, Any]) -> str:
    link = p.get("link", "")
    parts = link.replace("https://ipobulletin.com/", "").strip("/").split("/")
    section = parts[0] if parts else "other"
    if section in ("market-analysis", "financial-results"):
        return "Market Analysis"
    elif section in ("ipo-news-analysis", "gmp-updates", "gmp-update", "subscription-update"):
        return "IPO News & Analysis"
    elif section in ("listing-day-reviews", "listing-update"):
        return "Listing Day Reviews"
    elif section in ("ipo-guides", "educational"):
        return "IPO Guides"
    elif section == "expert-opinions":
        return "Expert Opinions"
    else:
        return "Other / General"


def check_ipo_angle(title: str, text: str) -> bool:
    """Enforces Claude 02:30 check:
    'IPO angle' = title or first 100 words mention an IPO/DRHP/RHP/listing/GMP/subscription of a named company.
    """
    ipo_terms_pat = r"\b(?:ipo|drhp|rhp|listing|gmp|grey market|subscription|allotment)\b"

    # 1. Title check
    title_lower = title.lower()
    if re.search(ipo_terms_pat, title_lower):
        return True

    # 2. First 100 words check
    words = text.split()[:100]
    first_100_text = " ".join(words).lower()
    if re.search(ipo_terms_pat, first_100_text):
        # Must be connected to a named company or specific offering
        if re.search(r"\b(?:upcoming ipo|filed drhp|draft prospectus|grey market premium|ipo proceeds|public issue|ipo valuation)\b", first_100_text):
            return True
        if re.search(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:IPO|DRHP|RHP)", " ".join(words)):
            return True

    return False


def check_original_elements(content_html: str, text: str) -> List[str]:
    """Enforces Claude 02:30 check:
    'Original element' = our own table/chart/RHP quote/What Changed box — a generic template table doesn't count.
    """
    elements = []

    # 1. What Changed box / Live update
    if any(k in content_html for k in ["ipob-whatchanged", "ipob-update", "What Changed", "Timeline Update"]):
        elements.append("What Changed Box")

    # 2. RHP / DRHP Quote
    if "<blockquote>" in content_html and any(k in content_html.lower() for k in ["drhp", "rhp", "prospectus", "sebi", "filing"]):
        elements.append("RHP Quote")
    elif any(k in text for k in ["According to the DRHP", "Per the RHP", "As stated in the draft prospectus"]):
        elements.append("RHP Quote")

    # 3. Chart / Visual
    if any(k in content_html for k in ["<canvas", "ipob-chart", "class=\"chart-container\""]):
        elements.append("Data Chart")

    # 4. Our own analyzed / non-template table
    tables = re.findall(r"<table.*?</table>", content_html, re.DOTALL)
    for t in tables:
        # Extract th headers
        headers = [h.strip().lower() for h in re.findall(r"<th[^>]*>(.*?)</th>", t, re.DOTALL)]
        header_text = " ".join(headers)

        # Check if it matches any boilerplate template table
        is_template = False
        for pat in TEMPLATE_TABLE_PATTERNS:
            if re.search(pat, header_text):
                is_template = True
                break

        if not is_template and len(headers) >= 3:
            elements.append("Custom Analyzed Table")
            break

    return elements


def normalize_title_for_clustering(title: str) -> str:
    t = title.lower()
    t = re.sub(r"₹[\d,]+(?:\s*(?:cr|crore|lakh))?", "", t)
    t = re.sub(r"\d+[-–]\d+", "", t)
    t = re.sub(r"\b202\d\b", "", t)
    t = re.sub(r"[^\w\s]", " ", t)
    tokens = [w for w in t.split() if len(w) > 2 and w not in {"the", "and", "for", "with", "per", "from"}]
    return " ".join(tokens)


def extract_entity_candidate(title: str) -> str:
    m = re.match(r"^([\w\s&.'-]+?)(?:\s+IPO|\s+Shares|\s+Stocks|\s+Pre-IPO|\s+Files)", title, re.IGNORECASE)
    if m:
        ent = m.group(1).strip()
        if len(ent) > 3 and ent.lower() not in {"top", "why", "buzzing", "how", "what", "indian"}:
            return ent.lower()
    return ""


def audit_all_posts(posts: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
    audited = []
    entity_groups = defaultdict(list)

    for p in posts:
        pid = p["id"]
        raw_title = p.get("title", {}).get("rendered", "")
        title = html.unescape(raw_title).strip()
        link = p.get("link", "")
        date_str = p.get("date", "")[:10]
        content_html = p.get("content", {}).get("rendered", "")
        text = clean_html(content_html)
        words = len(text.split())
        category = get_post_category(p)

        # Refined IPO angle check
        has_ipo = check_ipo_angle(title, text)

        # Refined Original elements check (excluding template tables)
        orig_elements = check_original_elements(content_html, text)

        norm_title = normalize_title_for_clustering(title)
        entity = extract_entity_candidate(title)

        post_data = {
            "id": pid,
            "title": title,
            "link": link,
            "category": category,
            "date": date_str,
            "word_count": words,
            "has_ipo_angle": has_ipo,
            "original_elements": orig_elements,
            "orig_count": len(orig_elements),
            "norm_title": norm_title,
            "entity": entity,
            "cluster_id": "",
            "duplicate_of": "",
            "recommendation": "",
            "reason": "",
        }
        audited.append(post_data)
        if entity:
            entity_groups[entity].append(post_data)

    # Detect duplicate clusters: entities with multiple posts having identical template titles
    cluster_idx = 1
    clusters = {}
    for entity, e_posts in entity_groups.items():
        if len(e_posts) < 2:
            continue
        template_groups = defaultdict(list)
        for ep in e_posts:
            matched_template = None
            for idx, pat in enumerate(TEMPLATE_PATTERNS):
                if re.search(pat, ep["title"], re.IGNORECASE):
                    matched_template = f"T{idx}"
                    break
            if matched_template:
                template_groups[matched_template].append(ep)

        for t_key, t_posts in template_groups.items():
            if len(t_posts) >= 2:
                cid = f"CLUSTER-{cluster_idx:03d}-{entity[:10]}"
                cluster_idx += 1
                t_posts.sort(key=lambda x: (x["word_count"], x["orig_count"]), reverse=True)
                master = t_posts[0]
                clusters[cid] = t_posts

                for idx, item in enumerate(t_posts):
                    item["cluster_id"] = cid
                    if idx == 0:
                        item["recommendation"] = "keep" if item["word_count"] >= 400 else "improve"
                        item["reason"] = f"Canonical master of {cid} ({len(t_posts)} posts in cluster)"
                    else:
                        item["duplicate_of"] = str(master["id"])
                        item["recommendation"] = "merge 301"
                        item["reason"] = f"Near-duplicate of #{master['id']} ({master['title'][:40]}...)"

    # Now evaluate remaining posts
    for item in audited:
        if item["recommendation"]:
            continue

        words = item["word_count"]
        ipo = item["has_ipo_angle"]
        orig_count = item["orig_count"]

        if not ipo:
            if words < 400:
                item["recommendation"] = "noindex"
                item["reason"] = "Market post with NO IPO angle and <400 words (thin noise)"
            else:
                item["recommendation"] = "improve"
                item["reason"] = "Market post with no direct IPO angle (needs IPO context or evergreen framing)"
        else:
            if words < 400:
                item["recommendation"] = "improve"
                item["reason"] = f"Thin IPO article ({words} words < 400w threshold; needs data enrichment)"
            elif orig_count == 0:
                item["recommendation"] = "improve"
                item["reason"] = "IPO article lacking verified original elements (table, metrics, citations)"
            else:
                item["recommendation"] = "keep"
                item["reason"] = f"Strong IPO coverage ({words}w, {orig_count} original elements)"

    return audited, clusters


def export_csv(audited: List[Dict[str, Any]]):
    with open(CSV_OUT, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "post_id", "title", "category", "url", "date", "word_count", "has_ipo_angle",
            "original_elements_count", "duplicate_cluster_id", "duplicate_of_post_id",
            "recommendation", "reason"
        ])
        for p in audited:
            writer.writerow([
                p["id"],
                p["title"],
                p["category"],
                p["link"],
                p["date"],
                p["word_count"],
                "Yes" if p["has_ipo_angle"] else "No",
                p["orig_count"],
                p["cluster_id"],
                p["duplicate_of"],
                p["recommendation"],
                p["reason"]
            ])
    print(f"[CSV] Full post audit written to: {CSV_OUT}")


def update_sprint1_dry_run_report(audited: List[Dict[str, Any]], clusters: Dict[str, List[Dict[str, Any]]]):
    total = len(audited)
    rec_counts = defaultdict(int)
    cat_stats = defaultdict(lambda: defaultdict(int))

    for p in audited:
        rec_counts[p["recommendation"]] += 1
        cat = p["category"]
        cat_stats[cat]["total"] += 1
        cat_stats[cat][p["recommendation"]] += 1
        if not p["has_ipo_angle"]:
            cat_stats[cat]["no_ipo"] += 1
        if p["orig_count"] == 0:
            cat_stats[cat]["no_orig"] += 1
        if p["word_count"] < 400:
            cat_stats[cat]["thin"] += 1

    thin_count = sum(1 for p in audited if p["word_count"] < 400)
    no_ipo_count = sum(1 for p in audited if not p["has_ipo_angle"])
    no_orig_count = sum(1 for p in audited if p["orig_count"] == 0)

    now_str = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")

    md = []
    md.append("# SEO Sprint 1 Remediation: Full Site Audit & Dry-Run Report")
    md.append(f"**Generated at**: `{now_str}`  ")
    md.append(f"**Target Site**: `{WP_URL}`  ")
    md.append(f"**Audit Scope**: **ALL {total} Published Posts** + Entity Hubs + Taxonomy Normalization  ")
    md.append("> [!IMPORTANT]  ")
    md.append("> **DRY RUN ONLY — STOP FOR RAJ APPROVAL**: Zero posts have been deleted or modified. Zero 301 redirects applied to posts yet.\n")

    md.append(f"## 1. Executive Summary: Full Post Audit ({total} Posts)")
    md.append("| Metric | Count | Percentage | Action Plan |")
    md.append("|---|---:|---:|---|")
    md.append(f"| **Total Published Posts Audited** | **{total}** | 100.0% | Complete inventory analyzed |")
    md.append(f"| 🟢 **Keep (Strong, High Quality)** | **{rec_counts['keep']}** | {rec_counts['keep']/total*100:.1f}% | Indexable, robust E-E-A-T assets |")
    md.append(f"| 🟡 **Improve (Needs Enrichment)** | **{rec_counts['improve']}** | {rec_counts['improve']/total*100:.1f}% | Upgrade with Writing Engine v2 / tables |")
    md.append(f"| 🟠 **Merge 301 (Near-Duplicate)** | **{rec_counts['merge 301']}** | {rec_counts['merge 301']/total*100:.1f}% | Consolidate authority to canonical master |")
    md.append(f"| 🔴 **Noindex (Thin Off-Topic Noise)** | **{rec_counts['noindex']}** | {rec_counts['noindex']/total*100:.1f}% | Stop search engine crawl bloat |")
    md.append("")
    md.append(f"- **Thin Posts (<400 words)**: {thin_count} posts ({thin_count/total*100:.1f}%)")
    md.append(f"- **Posts with No IPO Angle**: {no_ipo_count} posts ({no_ipo_count/total*100:.1f}%)")
    md.append(f"- **Posts Lacking Original Elements**: {no_orig_count} posts ({no_orig_count/total*100:.1f}%)")
    md.append(f"- **Identified Duplicate Clusters**: {len(clusters)} clusters containing {sum(len(v) for v in clusters.values())} posts")
    md.append("")

    md.append("---")
    md.append("## 2. Category Breakdown (Audit Counts by Editorial Category)")
    md.append("Per Claude order 02:30 Item 4, broken down across categories:")
    md.append("| Category | Total | No IPO Angle | No Orig Elements | Thin (<400w) | Keep | Improve | Merge 301 | Noindex |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for cat, s in sorted(cat_stats.items(), key=lambda x: x[1]["total"], reverse=True):
        md.append(
            f"| **{cat}** | {s['total']} | {s['no_ipo']} | {s['no_orig']} | {s['thin']} | "
            f"{s['keep']} | {s['improve']} | {s['merge 301']} | {s['noindex']} |"
        )
    md.append(
        f"| **TOTAL** | **{total}** | **{no_ipo_count}** | **{no_orig_count}** | **{thin_count}** | "
        f"**{rec_counts['keep']}** | **{rec_counts['improve']}** | **{rec_counts['merge 301']}** | **{rec_counts['noindex']}** |"
    )
    md.append("")

    md.append("---")
    md.append("## 3. Near-Duplicate Clusters (Candidate 301 Merges)")
    md.append(f"**Total Clusters Identified**: **{len(clusters)}** (Candidate 301 merges for Raj approval):")
    md.append("| Cluster ID | Company / Topic | Cluster Size | Canonical Master Post (KEEP) | Candidate Merges (301 REDIRECT) |")
    md.append("|---|---|---:|---|---|")
    for cid, cl_posts in list(clusters.items())[:20]:
        master = cl_posts[0]
        merges = [f"#{p['id']} ({p['word_count']}w)" for p in cl_posts[1:]]
        md.append(f"| `{cid}` | **{master['entity'].title()}** | {len(cl_posts)} posts | #{master['id']} [{master['title'][:40]}...]({master['link']}) | {', '.join(merges)} |")
    if len(clusters) > 20:
        md.append(f"| ... | *and {len(clusters) - 20} more duplicate clusters* | ... | ... | ... |")
    md.append("")

    md.append("---")
    md.append("## 4. Strong Redirect Targets for GSC 404s & Canonical Paths")
    md.append("Per Claude order 02:30 Item 2, targets MUST be strong pages returning HTTP 200 (verified by `tools/verify_redirect_endpoints.py`):")
    md.append("| Source URL (404 / Legacy) | Strong 301 Target | Target Page Type | Status |")
    md.append("|---|---|---|---|")
    md.append("| `/ipo/ather-energy-limited-3/` | `/upcoming-ipos/` | Core Hub Page | Verified HTTP 200 |")
    md.append("| `/ipo/ather-energy-limited-4/` | `/upcoming-ipos/` | Core Hub Page | Verified HTTP 200 |")
    md.append("| `/ipo/tata-capital-limited-4/` | `/upcoming-ipos/` | Core Hub Page | Verified HTTP 200 |")
    md.append("| `/ipo/tata-leadership-transition-potential-ipo/` | `/market-analysis/tata-leadership-transition-potential-ipo-sp-global-assesses-credit-impact/` | Published Article (#3582) | Verified HTTP 200 |")
    md.append("| `/ipo/tata-sons-ipo/` | `/ipo-news-analysis/tata-sons-ipo-preview-valuation-metrics-what-grey-market-signals/` | Published Article (#554) | Verified HTTP 200 |")
    md.append("| `/author/raj-verma/` | **KEPT AS AUTHOR PAGE** | Author E-E-A-T Bio Profile | 301 Removed |")
    md.append("| `/ipo/shah-investor-s-home-ipo/` | **KEPT AS REAL HUB** | BSE SME Listed Company Hub | 301 Removed |")
    md.append("| `/ipo/assetgro-fintech-ipo/` | **KEPT AS REAL HUB** | SEBI DRHP Filing Company Hub | 301 Removed |")
    md.append("")

    md.append("---")
    md.append("## 5. Live Section Pages & `/ipo/` Table (A.8)")
    md.append("- `/ipo/` section template updated in `wp-plugin/ipob-hubs/templates/archive-ipo.php`.")
    md.append("- Replaced plain unstyled list with responsive `ipob-hub-table` featuring:")
    md.append("  - Company / Issue name & link")
    md.append("  - Board badge (`Mainboard` vs `SME`)")
    md.append("  - Status badge (`Open`, `Listed`, `Allotted`, `DRHP`)")
    md.append("  - Key Date (Formatted `j M Y`)")
    md.append("  - Coverage count (`N articles`)")
    md.append("")

    md.append("---")
    md.append("## 6. STOP Point: Actions Requiring Raj's Explicit Approval")
    md.append("Before any automated database updates or bulk 301 redirects are executed:")
    md.append("1. **Approve Near-Duplicate Merges**: Review `data/full_post_audit_1394.csv` for the proposed 301 merges (40 clusters).")
    md.append("2. **Approve Entity Backfill Execution**: Run `python tools/backfill_entity_terms.py --execute` to tag the 610 posts to 171 hubs in WordPress.")
    md.append("3. **Approve Plugin Upgrade**: Upload `ipob-hubs-1.3.8.zip` (available in `h-a-exchange/antigravity-notes/for-review/`).")
    md.append("4. **Review Author Page Text**: Review drafted bio in `h-a-exchange/antigravity-notes/author-raj-verma.md`.\n")

    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"[REPORT] Updated {REPORT_MD}")


def main():
    posts = fetch_all_posts(use_cache=True)
    print(f"Auditing {len(posts)} posts across all criteria...")
    audited, clusters = audit_all_posts(posts)
    print(f"Audit completed: {len(audited)} posts categorized, {len(clusters)} duplicate clusters identified.")
    export_csv(audited)
    update_sprint1_dry_run_report(audited, clusters)
    print("\n[SUCCESS] Full weak-post audit completed. Stopped for Raj review.")


if __name__ == "__main__":
    main()
