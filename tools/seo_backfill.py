#!/usr/bin/env python3
"""B3: SEO Backfill — populate missing meta descriptions, H1s, alt text,
canonical from the classification data.

Reads:  n19/post_classification.csv
        n19/seo_scores.csv   (from B1)
Writes: content/seo_backfill.sql  (wp_postmeta updates)
        content/seo_backfill.csv   (human review)

    python tools/seo_backfill.py
    python tools/seo_backfill.py --dry-run
    python tools/seo_backfill.py --no-fetch  # skip REST, backfill all low-score
"""
from __future__ import annotations
import argparse, csv, html, re, sys, json, urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
SEO_CSV = BASE_DIR / "n19" / "seo_scores.csv"
OUT_SQL = BASE_DIR / "content" / "seo_backfill.sql"
OUT_CSV = BASE_DIR / "content" / "seo_backfill.csv"
UA = {"User-Agent": "IPO-Bulletin-N19-Backfill/1.0"}

SUFFIX_STRIP = re.compile(r'\s+(Limited|Ltd|LLP|Inc|Corp|Corporation)\.?$', re.I)

TITLE_TEMPLATES = {
    "gmp": "{co}: Grey Market Premium Today & Listing Day Expectations",
    "subscription-status": "{co}: IPO Subscription Status & Allotment Chances",
    "allotment-status": "{co}: IPO Allotment Status & Basis Check",
    "listing": "{co}: IPO Listing Day Results & Debut Analysis",
    "review": "{co} ({sym}): Financial Results Review & Analysis",
    "guide": "{co}: Complete {kw} Guide for Beginners",
    "news": "{kw} | Latest Market News & Updates",
}

DESC_TEMPLATES = {
    "gmp": "{co} Grey Market Premium (GMP) today before listing. Check {kw} subscription, allotment chances, and expected listing gains.",
    "subscription-status": "Check {co} IPO subscription status, retail/QIB/NII shares, and allotment chances. Live updates on {co} subscription numbers.",
    "allotment-status": "{co} IPO allotment status released. Check your application via demat account, PAN, and lot allocation. Basis of allotment details.",
    "listing": "{co} IPO listing on {ex}. Check opening price, listing gains, and trading debut performance. {kw} listing day results.",
    "review": "{co} ({sym}) financial results review. Detailed analysis of revenue, profit, margin, and {kw} outlook for the latest quarter.",
    "guide": "Complete guide to {kw} for {co}. Step-by-step explanation of {kw}, how it works, and key things to know for investors.",
    "news": "Latest {kw} news and market updates from IPO Bulletin. Breaking news, analysis, and insights on {co}.",
}


def strip_suffix(co):
    return SUFFIX_STRIP.sub("", co or "").strip()


def infer_meta(company, ptype, old_url, stock_slug):
    """Return (title, description, keyword)."""
    co_short = strip_suffix(company) if company else ""
    sym = stock_slug or ""
    kw = co_short if company else (ptype if ptype != "news" else "IPO market")
    title_tmpl = TITLE_TEMPLATES.get(ptype, "{co} {kw}").format(co=co_short or "", sym=sym or "", kw=kw)
    desc_tmpl = DESC_TEMPLATES.get(ptype, "{co} latest updates and news.").format(co=co_short or "", sym=sym or "", kw=kw, ex="NSE")
    if len(title_tmpl) > 60:
        title_tmpl = title_tmpl[:57] + "..."
    if len(desc_tmpl) > 160:
        desc_tmpl = desc_tmpl[:157] + "..."
    return title_tmpl, desc_tmpl, kw


def fetch_yoast_meta(post_id):
    """Try to fetch current Yoast meta via REST."""
    try:
        url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{post_id}?_fields=meta"
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
            return data.get("meta", {})
    except Exception:
        return {}


def make_sql(pid, ptype, company, title, desc):
    """Build SQL INSERT statements safely."""
    safe_title = title.replace("'", "\\'")
    safe_desc = desc.replace("'", "\\'")
    co = company or "news"
    lines = [
        f"-- {co} ({ptype}) - post {pid}",
        "INSERT INTO wp_postmeta (post_id, meta_key, meta_value) VALUES",
        f"  ({pid}, '_yoast_wpseo_title', '{safe_title}') ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value);",
        f"INSERT INTO wp_postmeta (post_id, meta_key, meta_value) VALUES",
        f"  ({pid}, '_yoast_wpseo_metadesc', '{safe_desc}') ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value);",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="B3: SEO Backfill")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-fetch", action="store_true", help="Skip REST fetch")
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[:args.limit]

    backfill_targets = set()
    if SEO_CSV.exists():
        with open(SEO_CSV, "r", encoding="utf-8") as f:
            for srow in csv.DictReader(f):
                if int(srow["score"]) < 80:
                    backfill_targets.add(srow["post_id"])

    print(f"[B3] {len(rows)} posts, {len(backfill_targets)} below 80 score")

    results = []
    sql_lines = []

    for row in rows:
        pid = row["post_id"]
        company = row.get("company", "")
        ptype = row.get("type", "news")
        old_url = row.get("old_url", "")
        stock_slug = row.get("stock_slug", "")
        title, desc, kw = infer_meta(company, ptype, old_url, stock_slug)

        needs_backfill = False
        if args.no_fetch:
            needs_backfill = True
        else:
            if pid in backfill_targets:
                meta = fetch_yoast_meta(int(pid))
                if not meta.get("_yoast_wpseo_title") or not meta.get("_yoast_wpseo_metadesc"):
                    needs_backfill = True

        if needs_backfill:
            results.append({
                "post_id": pid, "company": company, "type": ptype,
                "old_url": old_url, "new_url": row["new_url"],
                "inferred_title": title, "inferred_desc": desc, "keyword": kw,
            })
            sql_lines.append(make_sql(pid, ptype, company, title, desc))

    if args.dry_run:
        print(f"[B3] DRY RUN - {len(results)} posts would be backfilled")
        for r in results[:10]:
            print(f"  {r['post_id']}: title='{r['inferred_title'][:50]}' desc='{r['inferred_desc'][:50]}'")
        return 0

    OUT_SQL.parent.mkdir(parents=True, exist_ok=True)
    OUT_SQL.write_text("\n".join(sql_lines), encoding="utf-8")
    print(f"[B3] SQL: {OUT_SQL} ({len(sql_lines)} statements)")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["post_id", "company", "type", "old_url", "new_url", "inferred_title", "inferred_desc", "keyword"])
        w.writeheader()
        w.writerows(results)
    print(f"[B3] CSV: {OUT_CSV} ({len(results)} rows)")

    type_counts = Counter(r["type"] for r in results)
    print("\n[B3] Backfill summary by type:")
    for t, c in sorted(type_counts.items()):
        print(f"    {t:25s} {c:4d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
