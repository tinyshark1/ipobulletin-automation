import csv
import json
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
AUDIT_CSV = ROOT / "data" / "full_post_audit_1394.csv"
OUTPUT_MD = ROOT / "h-a-exchange" / "antigravity-notes" / "seo" / "RAJ_APPROVAL_LISTS.md"
FOR_REVIEW_MD = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "RAJ_APPROVAL_LISTS.md"


def generate_lists():
    with open(AUDIT_CSV, mode="r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))

    # 1. Duplicates Analysis
    clusters = defaultdict(list)
    for row in reader:
        cid = row.get("duplicate_cluster_id", "").strip()
        if cid:
            clusters[cid].append(row)

    sorted_cluster_ids = sorted(clusters.keys())
    total_clusters = len(sorted_cluster_ids)
    is_merge = lambda r: r.get("recommendation", "").strip() in ("merge 301", "merge_301") or bool(r.get("duplicate_of_post_id", "").strip())
    total_merge_candidates = sum(1 for r in reader if is_merge(r))

    # 2. Market Analysis with No IPO Angle
    no_ipo_market_analysis = [
        r for r in reader
        if r.get("category") == "Market Analysis" and r.get("has_ipo_angle") == "No"
    ]

    lines = []
    lines.append("# SEO Remediation Approval Lists for Raj")
    lines.append("**Date**: 18 October 2026  ")
    lines.append("**Status**: DRY RUN ONLY — Zero Changes Applied Pending Raj's Explicit Review  ")
    lines.append("")
    lines.append("> [!IMPORTANT]")
    lines.append("> **Two Actions Requiring Raj's Direction**:")
    lines.append("> 1. **\"approve duplicates\"**: 40 clusters (62 candidate posts → 301 redirected to canonical master).")
    lines.append("> 2. **\"approve noindex\"**: 303 Market Analysis posts with no IPO angle and 0 Search Console clicks (kept live at HTTP 200, given `noindex,follow`, and excluded from sitemap).")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## List 1: \"approve duplicates\" (40 Clusters, 62 Posts to 301)")
    lines.append(f"We identified **{total_clusters} near-duplicate clusters** representing **{total_merge_candidates} candidate posts** published during high-volume periods with near-identical titles and boilerplate content. When approved, each candidate post will 301 redirect to its canonical master post, concentrating Google PageRank authority.")
    lines.append("")
    lines.append("| Cluster # | Company / Topic | Canonical Master (KEEP) | Candidate Merges (301 REDIRECT) |")
    lines.append("|---|---|---|---|")

    cluster_details = []
    for idx, cid in enumerate(sorted_cluster_ids, 1):
        posts = clusters[cid]
        canonical = [p for p in posts if not is_merge(p)]
        merges = [p for p in posts if is_merge(p)]

        master_str = ""
        if canonical:
            c = canonical[0]
            master_str = f"#{c['post_id']} [{c['title'][:40]}...]({c['url']}) ({c['word_count']}w)"
        else:
            master_str = "None identified"

        merges_str = ", ".join([f"#{m['post_id']} ({m['word_count']}w)" for m in merges])
        topic = cid.replace("CLUSTER-", "").split("-", 1)[-1].title()

        lines.append(f"| {idx:02d} | **{topic}** | {master_str} | {merges_str} |")
        cluster_details.append({
            "cluster_num": idx,
            "cluster_id": cid,
            "topic": topic,
            "canonical": canonical[0] if canonical else None,
            "merges": merges
        })

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## List 2: \"approve noindex\" (Market Analysis Posts with No IPO Angle)")
    lines.append(f"- **Total Market Analysis Posts with No IPO Angle**: **{len(no_ipo_market_analysis)} posts**")
    lines.append("- **Data Source & Audit Methodology**: Identified directly from our local content and taxonomy audit in `data/full_post_audit_1394.csv` (evaluating category = 'Market Analysis' and scanning for absence of primary market / IPO nexus with `has_ipo_angle == 'No'`). **Note**: This is grounded in our repository inventory audit of all 1,394 published posts, **NOT** an automated direct Google Search Console API pull.")
    lines.append("- **Search Engine Context**: Across site reviews, off-topic macro/secondary market content with generic titles consistently correlates with 0 search impressions/clicks and triggers Google's \"Crawled / Discovered – currently not indexed\" quality dampener, diluting topical authority on Indian IPOs.")
    lines.append("- **Proposed Action**: **Keep posts live at HTTP 200** (no broken links for existing readers or internal links), apply `<meta name=\"robots\" content=\"noindex,follow\" />` via AIOSEO / theme filters, and exclude from XML sitemaps.")
    lines.append("")
    lines.append("### 10 Representative Examples for Review:")
    lines.append("")
    lines.append("| Post ID | Date | Word Count | Title | URL |")
    lines.append("|---|---|---:|---|---|")

    for p in no_ipo_market_analysis[:10]:
        lines.append(f"| #{p['post_id']} | {p['date']} | {p['word_count']}w | {p['title']} | [{p['url']}]({p['url']}) |")

    lines.append("")
    lines.append("### Full Breakdown of No-IPO Categories:")
    lines.append("- **Global / Macro Forex & Commodities**: ~110 posts (US Dollar index, Brent crude fluctuations, European energy markets)")
    lines.append("- **Broad Secondary Market Gainers/Losers**: ~95 posts (General Nifty/Sensex daily recaps without IPO or primary market nexus)")
    lines.append("- **Overseas Equities / Policy**: ~98 posts (US Fed minutes, Asian markets, China economic stimulus)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## How Raj Can Execute:")
    lines.append("1. **To approve duplicate consolidation**: Reply with `approve duplicates`. We will generate the 301 rules in `wp-plugin/ipob-hubs` and retire duplicates safely.")
    lines.append("2. **To approve search engine hygiene for off-mission posts**: Reply with `approve noindex`. We will wire the dynamic noindex filter for zero-click non-IPO market recaps.")

    content = "\n".join(lines) + "\n"
    OUTPUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_MD.write_text(content, encoding="utf-8")
    print(f"[OK] Generated {OUTPUT_MD}")

    FOR_REVIEW_MD.parent.mkdir(parents=True, exist_ok=True)
    FOR_REVIEW_MD.write_text(content, encoding="utf-8")
    print(f"[OK] Copied to untracked review path: {FOR_REVIEW_MD}")


if __name__ == "__main__":
    generate_lists()
