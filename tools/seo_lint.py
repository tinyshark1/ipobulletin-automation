#!/usr/bin/env python3
"""B1: SEO Score Engine — lints every new URL for 10 SEO rules.

Reads:  n19/post_classification.csv
Modes:
  --live       Fetch each page with requests (requires network/API)
  (default)    Local mode — infer scores from URL structure + CSV

Rules (each worth 10 points, total 0-100):
  1. Title tag 50-60 chars (local: infer from company + type)
  2. Meta description 120-160 chars with keyword
  3. H1 present and contains target keyword
  4. Canonical matches canonical (self-referential)
  5. Word count >= 600
  6. Internal links >= 5
  7. Image count < 20 (no bloat)
  8. URL depth <= 4 segments
  9. H1-H1 (only one H1)
  10. Schema present (Article JSON-LD)

Output:  n19/seo_scores.csv  (post_id, url, score, issues)
          Print summary to stdout.

    python tools/seo_lint.py
    python tools/seo_lint.py --live --limit 50
"""
from __future__ import annotations
import argparse, csv, html, json, re, sys, urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
OUT_PATH = BASE_DIR / "n19" / "seo_scores.csv"
UA = {"User-Agent": "IPO-Bulletin-N19-SEO-Linter/1.0"}

MAX_DEPTH = 4
MIN_WC = 600
MIN_LINKS = 5
MAX_IMAGES = 20
TITLE_MIN, TITLE_MAX = 50, 60
DESC_MIN, DESC_MAX = 120, 160

# Keywords per type for H1/title checks
TYPE_KEYWORDS = {
    "gmp": ["gmp", "grey market premium"],
    "subscription-status": ["subscription", "allotment"],
    "allotment-status": ["allotment", "allotment status"],
    "listing": ["listing", "debut", "listed"],
    "review": ["review", "analysis", "results", "financial"],
    "guide": ["guide", "how to", "explained", "step"],
    "news": ["news", "market"],
}


def fetch_page(url: str) -> tuple[str, str] | None:
    """Fetch page HTML. Returns (html_text, final_url) or None."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.read().decode("utf-8", errors="replace"), r.url
    except Exception:
        return None


def count_words(html_text: str) -> int:
    """Strip tags and count words in main content."""
    text = re.sub(r'<script[^>]*>.*?</script>', '', html_text, flags=re.DOTALL | re.I)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    words = [w for w in text.split() if len(w) > 1]
    return len(words)


def count_internal_links(html_text: str, base_url: str) -> int:
    """Count links pointing to the same domain."""
    base_host = re.match(r'https?://([^/]+)', base_url)
    if not base_host:
        return 0
    base_host = base_host.group(1)
    links = re.findall(r'href=["\']([^"\']+)["\']', html_text, re.I)
    internal = 0
    for l in links:
        if l.startswith('/') or base_host in l or l.startswith('https://ipobulletin.com'):
            internal += 1
    return internal


def count_images(html_text: str) -> int:
    return len(re.findall(r'<img[^>]+>', html_text, re.I))


def get_title_tag(html_text: str) -> str:
    m = re.search(r'<title[^>]*>(.*?)</title>', html_text, re.I | re.DOTALL)
    return html.unescape(m.group(1).strip()) if m else ""


def get_meta_desc(html_text: str) -> str:
    m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html_text, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']description["\']', html_text, re.I)
    return html.unescape(m.group(1).strip()) if m else ""


def get_h1(html_text: str) -> str:
    m = re.search(r'<h1[^>]*>(.*?)</h1>', html_text, re.I | re.DOTALL)
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1)).strip()) if m else ""


def get_canonical(html_text: str) -> str:
    m = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']', html_text, re.I)
    if not m:
        m = re.search(r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']', html_text, re.I)
    return m.group(1).strip() if m else ""


def has_schema_article(html_text: str) -> bool:
    return bool(re.search(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                          html_text, re.I | re.DOTALL))


def count_h1(html_text: str) -> int:
    return len(re.findall(r'<h1[^>]*>', html_text, re.I))


def infer_keyword(company: str, ptype: str, stock_slug: str) -> str:
    """Infer the target keyword from the classification."""
    if ptype in ("review", "analysis"):
        return f"{company} review" if company else "results"
    if ptype == "gmp":
        return f"{company} gmp" if company else "grey market premium"
    if ptype == "subscription-status":
        return f"{company} subscription" if company else "subscription"
    if ptype == "allotment-status":
        return f"{company} allotment" if company else "allotment"
    if ptype == "listing":
        return f"{company} listing" if company else "listing"
    if ptype == "guide":
        return company if company else "guide"
    return company if company else "news"


def url_depth(url: str) -> int:
    """Count path segments."""
    path = re.sub(r'^https?://[^/]+', '', url)
    return len([s for s in path.split('/') if s])


def local_score(row: dict) -> tuple[int, list[str]]:
    """Infer SEO score from URL structure + CSV data only (no page fetch)."""
    issues = []
    url = row["new_url"]
    company = row["company"]
    stock_slug = row.get("stock_slug", "")
    ptype = row["type"]
    rule = row.get("rule", "")

    # Rule 1: Title tag (local estimate — 60 chars from company+type)
    title = f"{company} {ptype}" if company else f"IPO {ptype}"
    title = title.replace(" IPO", "").strip()
    if len(title) < TITLE_MIN:
        issues.append("title_short")
    elif len(title) > TITLE_MAX:
        issues.append("title_long")

    # Rule 2: Meta description (local estimate)
    desc = f"{company} {ptype} coverage with latest updates and analysis." if company else f"Latest {ptype} news and updates."
    if len(desc) < DESC_MIN:
        issues.append("desc_short")
    elif len(desc) > DESC_MAX:
        issues.append("desc_long")

    # Rule 3: H1 with keyword (local estimate — H1 should contain company name)
    if not company:
        issues.append("h1_no_keyword")

    # Rule 4: Canonical (self-referential in local mode — assume OK)
    # Rule 5: Word count (can't know locally — assume OK for /review/, /guide/)
    if ptype in ("guide", "review") and rule == "no-company-goes-news":
        issues.append("wc_low")

    # Rule 6: Internal links (can't know locally — assume OK for company posts)
    if not company and ptype == "news":
        issues.append("links_low")

    # Rule 7: Image count (can't know locally — assume OK)
    # Rule 8: URL depth
    depth = url_depth(url)
    if depth > MAX_DEPTH:
        issues.append(f"depth_{depth}")

    # Rule 9: H1-H1 (can't know locally)
    # Rule 10: Schema (can't know locally)

    score = 100 - len(issues) * 10
    score = max(0, score)
    return score, issues


def live_score(url: str) -> tuple[int, list[str]]:
    """Fetch the page and score it."""
    issues = []
    result = fetch_page(url)
    if result is None:
        return 0, ["page_unreachable"]

    html_text, final_url = result
    keyword = url.split('/')[3] if len(url.split('/')) > 3 else ""

    # Rule 1: Title tag 50-60 chars
    title = get_title_tag(html_text)
    if not title:
        issues.append("title_missing")
    elif len(title) < TITLE_MIN:
        issues.append("title_short")
    elif len(title) > TITLE_MAX:
        issues.append("title_long")

    # Rule 2: Meta description 120-160 chars
    desc = get_meta_desc(html_text)
    if not desc:
        issues.append("desc_missing")
    elif len(desc) < DESC_MIN:
        issues.append("desc_short")
    elif len(desc) > DESC_MAX:
        issues.append("desc_long")
    elif keyword and keyword.lower() not in desc.lower():
        issues.append("desc_no_keyword")

    # Rule 3: H1 with keyword
    h1 = get_h1(html_text)
    if not h1:
        issues.append("h1_missing")
    elif keyword and keyword.lower() not in h1.lower():
        issues.append("h1_no_keyword")

    # Rule 4: Canonical
    canon = get_canonical(html_text)
    if not canon:
        issues.append("canonical_missing")
    elif url not in canon and final_url not in canon:
        issues.append("canonical_mismatch")

    # Rule 5: Word count >= 600
    wc = count_words(html_text)
    if wc < MIN_WC:
        issues.append(f"wc_low_{wc}")

    # Rule 6: Internal links >= 5
    links = count_internal_links(html_text, url)
    if links < MIN_LINKS:
        issues.append(f"links_low_{links}")

    # Rule 7: Image count < 20
    imgs = count_images(html_text)
    if imgs > MAX_IMAGES:
        issues.append(f"images_high_{imgs}")

    # Rule 8: URL depth <= 4
    depth = url_depth(url)
    if depth > MAX_DEPTH:
        issues.append(f"depth_{depth}")

    # Rule 9: H1-H1 (only one H1)
    h1_count = count_h1(html_text)
    if h1_count > 1:
        issues.append(f"h1_multiple_{h1_count}")

    # Rule 10: Schema Article JSON-LD
    if not has_schema_article(html_text):
        issues.append("schema_missing")

    score = 100 - len(issues) * 10
    return max(0, score), issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="B1: SEO Score Engine")
    ap.add_argument("--live", action="store_true", help="Fetch live pages (requires network)")
    ap.add_argument("--limit", type=int, default=0, help="Limit to first N posts (0 = all)")
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if args.limit:
        rows = rows[:args.limit]

    print(f"[B1] SEO Linter loaded {len(rows)} posts from {CSV_PATH.name}")
    print(f"[B1] Mode: {'LIVE (fetch)' if args.live else 'LOCAL (csv-only)'}")

    scores = []
    for row in rows:
        url = row["new_url"]
        if args.live:
            score, issues = live_score(url)
        else:
            score, issues = local_score(row)
        scores.append({
            "post_id": row["post_id"],
            "url": url,
            "score": score,
            "issues": ";".join(issues) if issues else "ok",
            "type": row.get("type", ""),
            "rule": row.get("rule", ""),
        })

    # Write output
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["post_id", "url", "score", "issues", "type", "rule"])
        w.writeheader()
        w.writerows(scores)

    # Summary
    score_dist = Counter(s["score"] // 10 * 10 for s in scores)
    avg = sum(s["score"] for s in scores) / len(scores) if scores else 0
    print(f"\n[B1] Average score: {avg:.1f}/100")
    print(f"[B1] Score distribution:")
    for bucket in range(100, -1, -10):
        print(f"    {bucket:>3}-{bucket+9:<3}: {score_dist.get(bucket, 0)}")

    low = [s for s in scores if s["score"] < 70]
    print(f"\n[B1] Posts below 70/100: {len(low)}")
    for s in low[:10]:
        print(f"    {s['score']:3d}  {s['post_id']}  {s['issues'][:60]}")

    print(f"\n[B1] Output: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
