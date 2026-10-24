#!/usr/bin/env python3
"""B1: SEO Score Engine — TruSEO lookalike linter.

Models AIOSEO's TruSEO on-page score. Each check carries a weight;
failing checks deduct points from 100.

Checks (17 total, 100 pts):
  1.  SEO title width <= 580 px (~60 chars)       [12]
  2.  Exactly one H1 tag                           [6]
  3.  Meta description 120-155 chars              [6]
  4.  Keyphrase in title                         [6]
  5.  Keyphrase in slug                          [6]
  6.  Keyphrase in meta description               [6]
  7.  Keyphrase in first paragraph               [6]
  8.  Keyphrase in at least one H2               [6]
  9.  Image alt text (all images have alt)       [5]
  10. Internal links >= 5                        [5]
  11. Outbound (external) links >= 1            [5]
  12. At least one image present                 [5]
  13. Keyphrase density 0.5-3.0%                 [5]
  14. No paragraph > 150 words                    [5]
  15. Transition-word share >= 30%              [5]
  16. Passive-voice share <= 10%                [5]
  17. Flesch reading ease >= 30                  [5]

Modes:
  --live       Fetch each page with urllib, check HTML.
  (default)    Local mode — infer from n19/post_classification.csv.
               Content-level checks (2,7-17) are assumed to pass;
               only structural checks (1,3,4,5,6,URL-depth) run.

Output: n20/seo_lint_results.csv
        n20/seo_lint_summary.txt

NOTE: This is an estimate of AIOSEO TruSEO, not AIOSEO's exact number.
"""
from __future__ import annotations

import argparse
import csv
import html as html_lib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "n19" / "post_classification.csv"
OUT_CSV = BASE_DIR / "n20" / "seo_lint_results.csv"
OUT_SUMMARY = BASE_DIR / "n20" / "seo_lint_summary.txt"
UA = {"User-Agent": "IPO-Bulletin-N20-SEO-Linter/1.0"}

SUFFIX_STRIP = re.compile(r"\s+(Limited|Ltd|LLP|Inc|Corp|Corporation)\.?$", re.I)

TITLE_MAX_PX = 580
TITLE_MAX_CHARS = 60
DESC_MIN, DESC_MAX = 120, 155
MIN_LINKS = 5
MAX_DEPTH = 4
MAX_PARA_WORDS = 150
MIN_TRANSITION = 0.30
MAX_PASSIVE = 0.10
MIN_FLESCH = 30
MIN_DENSITY, MAX_DENSITY = 0.005, 0.03

# Each check -> weight in points.  Sum = 100.
WEIGHTS = {
    "title_width": 12,
    "h1_count": 6,
    "meta_length": 6,
    "kw_title": 6,
    "kw_slug": 6,
    "kw_meta": 6,
    "kw_first_para": 6,
    "kw_h2": 6,
    "keyword_title": 6,  # alias
    "image_alt": 5,
    "internal_links": 5,
    "outbound_links": 5,
    "image_present": 5,
    "keyword_density": 5,
    "paragraph_length": 5,
    "transition_words": 5,
    "passive_voice": 5,
    "flesch_ease": 5,
}

TITLE_TEMPLATES = {
    "gmp":                 "{co}: Grey Market Premium Today & Listing Day",
    "subscription-status": "{co}: IPO Subscription Status & Allotment",
    "allotment-status":     "{co}: IPO Allotment Status & Basis",
    "listing":              "{co}: IPO Listing Day Results & Debut",
    "review":               "{co}: Financial Results Review",
    "guide":                "{co}: Complete {kw} Guide",
    "news":                 "{kw} Latest Market News",
}
DESC_TEMPLATES = {
    "gmp":                 "{co} Grey Market Premium (GMP) today before listing. Check subscription, allotment chances, and expected listing gains.",
    "subscription-status": "Check {co} IPO subscription status, retail/QIB/NII shares, and allotment chances. Live updates on {co} subscription numbers.",
    "allotment-status":    "{co} IPO allotment status released. Check your application via demat account, PAN, and lot allocation. Basis details.",
    "listing":             "{co} IPO listing on NSE. Check opening price, listing gains, and trading debut performance. Listing day results.",
    "review":              "{co} financial results review. Detailed analysis of revenue, profit, margin, and outlook.",
    "guide":               "Complete guide to {kw} for {co}. Step-by-step explanation of {kw}, how it works.",
    "news":                "Latest {kw} news and market updates from IPO Bulletin. Breaking news, analysis, and insights.",
}


def strip_suffix(co: str) -> str:
    return SUFFIX_STRIP.sub("", co or "").strip()


def infer_keyword(company: str, ptype: str) -> str:
    """Keyphrase: 2-4 words from company + type."""
    co = strip_suffix(company) if company else ""
    if co:
        words = co.split()
        return " ".join(words[:4])
    if ptype != "news":
        return ptype.replace("-", " ")
    return "IPO market"


def infer_title(company: str, ptype: str) -> str:
    co = strip_suffix(company) if company else ""
    kw = infer_keyword(company, ptype)
    tpl = TITLE_TEMPLATES.get(ptype, "{co} {kw}")
    title = tpl.format(co=co or "", kw=kw)
    if len(title) > TITLE_MAX_CHARS:
        title = title[:57] + "..."
    return title


def infer_desc(company: str, ptype: str) -> str:
    co = strip_suffix(company) if company else ""
    kw = infer_keyword(company, ptype)
    tpl = DESC_TEMPLATES.get(ptype, "Latest {kw} news and updates.")
    desc = tpl.format(co=co or "", kw=kw)
    if len(desc) > DESC_MAX:
        desc = desc[:152] + "..."
    return desc


def title_pixel_width(title: str) -> int:
    """AIOSEO measures title width in px. ~9 px per char on desktop SERP."""
    return len(title) * 9


def url_depth(url: str) -> int:
    path = re.sub(r"^https?://[^/]+", "", url)
    return len([s for s in path.split("/") if s])


def fetch_page(url: str):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.read().decode("utf-8", errors="replace"), r.url
    except Exception:
        return None


# ---- HTML parsing helpers ----
def get_title_tag(html_text: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.DOTALL)
    return html_lib.unescape(m.group(1).strip()) if m else ""


def get_meta_desc(html_text: str) -> str:
    """Extract <meta name="description" content="...">."""
    m = re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*name=["\']description["\']',
        html_text, re.I
    )
    if not m:
        m = re.search(
            r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']+)["\']',
            html_text, re.I
        )
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*name=["\']description',
            html_text, re.I
        )
    return html_lib.unescape(m.group(1).strip()) if m else ""


def get_h1_count(html_text: str) -> int:
    return len(re.findall(r"<h1[^>]*>", html_text, re.I))


def get_h2_texts(html_text: str) -> list:
    return [
        html_lib.unescape(re.sub(r"<[^>]+>", "", m))
        for m in re.findall(r"<h2[^>]*>(.*?)</h2>", html_text, re.I | re.DOTALL)
    ]


def get_first_paragraph(html_text: str) -> str:
    m = re.search(r"<p[^>]*>(.*?)</p>", html_text, re.I | re.DOTALL)
    return html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(1).strip())) if m else ""


def count_internal_links(html_text: str, base_url: str) -> int:
    base_host = re.match(r"https?://([^/]+)", base_url)
    if not base_host:
        return 0
    base_host = base_host.group(1)
    links = re.findall(r'href=["\']([^"\']+)["\']', html_text, re.I)
    return sum(1 for l in links if l.startswith("/") or base_host in l)


def count_outbound_links(html_text: str, base_url: str) -> int:
    base_host = re.match(r"https?://([^/]+)", base_url)
    if not base_host:
        return 0
    base_host = base_host.group(1)
    links = re.findall(r'href=["\']([^"\']+)["\']', html_text, re.I)
    return sum(1 for l in links if (l.startswith("http") or l.startswith("//")) and base_host not in l)


def get_image_info(html_text: str) -> tuple:
    imgs = re.findall(r"<img[^>]*>", html_text, re.I)
    with_alt = sum(1 for i in imgs if "alt=" in i.lower())
    return len(imgs), len(with_alt)


def get_main_text(html_text: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", "", html_text, flags=re.DOTALL | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return html_lib.unescape(text)


def count_keyphrase_density(text: str, kp: str) -> float:
    if not kp:
        return 0.0
    words = text.lower().split()
    if not words:
        return 0.0
    return text.lower().count(kp.lower()) / len(words)


def get_paragraph_word_counts(html_text: str) -> list:
    paras = re.findall(r"<p[^>]*>(.*?)</p>", html_text, re.I | re.DOTALL)
    counts = []
    for p in paras:
        ptext = html_lib.unescape(re.sub(r"<[^>]+>", "", p))
        counts.append(len(ptext.split()))
    return counts


TRANSITION_WORDS = [
    "however", "therefore", "furthermore", "moreover", "additionally", "consequently",
    "nevertheless", "nonetheless", "further", "besides", "indeed",
    "similarly", "likewise", "meanwhile", "subsequently", "accordingly",
    "for example", "for instance", "in addition", "in contrast", "on the other hand",
]


def count_transition_words(text: str) -> float:
    words = text.lower().split()
    if not words:
        return 0.0
    tw = sum(1 for w in words if w.strip(".,;:!?") in TRANSITION_WORDS)
    for phrase in [p for p in TRANSITION_WORDS if " " in p]:
        tw += text.lower().count(phrase)
    return tw / len(words)


def count_passive_voice(text: str) -> float:
    words = text.split()
    if not words:
        return 0.0
    passive = re.findall(
        r"\b(?:is|am|are|was|were|being|been|be)\s+\w+ed\b",
        text.lower(), re.I
    )
    return len(passive) / len(words)


def flesch_reading_ease(text: str) -> float:
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    words = len(text.split())
    syllables = len(re.findall(r"[aeiouy]+", text.lower()))
    if words == 0:
        return 100.0
    return 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)


def local_score(row: dict) -> tuple:
    """Infer SEO score from the classification CSV only (no page fetch)."""
    issues = []
    url = row["new_url"]
    company = row.get("company", "")
    ptype = row.get("type", "news")

    keyword = infer_keyword(company, ptype)
    title = infer_title(company, ptype)
    desc = infer_desc(company, ptype)

    # 1. Title width
    px = title_pixel_width(title)
    if px > TITLE_MAX_PX:
        issues.append("title_width")

    # 3. Meta description length
    dlen = len(desc)
    if dlen < DESC_MIN or dlen > DESC_MAX:
        issues.append("meta_length")

    # 4. Keyphrase in title
    if keyword.lower() not in title.lower():
        issues.append("kw_title")

    # 5. Keyphrase in slug
    path = re.sub(r"^https?://[^/]+", "", url)
    segments = [s for s in path.split("/") if s]
    slug_text = " ".join(segments)
    if keyword.lower() not in slug_text.lower():
        issues.append("kw_slug")

    # 6. Keyphrase in meta description
    if keyword.lower() not in desc.lower():
        issues.append("kw_meta")

    # URL depth
    depth = url_depth(url)
    if depth > MAX_DEPTH:
        issues.append("depth")

    score = max(0, 100 - len(issues) * 7)
    return score, issues


def live_score(url: str, keyword: str) -> tuple:
    """Fetch the page and run the full TruSEO-like check."""
    issues = []
    result = fetch_page(url)
    if result is None:
        return 0, ["page_unreachable"]

    html_text, _ = result

    # 1. SEO title width
    title = get_title_tag(html_text)
    if not title:
        issues.append("title_missing")
    else:
        px = title_pixel_width(title)
        if px > TITLE_MAX_PX:
            issues.append("title_width")

    # 2. H1 count
    h1_count = get_h1_count(html_text)
    if h1_count == 0:
        issues.append("h1_missing")
    elif h1_count > 1:
        issues.append("h1_multiple")

    # 3. Meta description
    desc = get_meta_desc(html_text)
    if not desc:
        issues.append("meta_missing")
    else:
        dlen = len(desc)
        if dlen < DESC_MIN or dlen > DESC_MAX:
            issues.append("meta_length")

    # 4. Keyphrase in title
    if keyword and keyword.lower() not in title.lower():
        issues.append("kw_title")

    # 5. Keyphrase in slug
    path = re.sub(r"^https?://[^/]+", "", url)
    segments = [s for s in path.split("/") if s]
    slug_text = " ".join(segments)
    if keyword and keyword.lower() not in slug_text.lower():
        issues.append("kw_slug")

    # 6. Keyphrase in meta
    if keyword and keyword.lower() not in desc.lower():
        issues.append("kw_meta")

    # 7. Keyphrase in first paragraph
    first_para = get_first_paragraph(html_text)
    if keyword and keyword.lower() not in first_para.lower():
        issues.append("kw_first_para")

    # 8. Keyphrase in H2
    h2_texts = get_h2_texts(html_text)
    has_kw_h2 = keyword and any(keyword.lower() in h2.lower() for h2 in h2_texts)
    if not has_kw_h2:
        issues.append("kw_h2")

    # 9. Image alt
    total_imgs, imgs_with_alt = get_image_info(html_text)
    if total_imgs > 0 and imgs_with_alt == 0:
        issues.append("image_alt")

    # 10. Internal links
    internal = count_internal_links(html_text, url)
    if internal < MIN_LINKS:
        issues.append("internal_links")

    # 11. Outbound links
    outbound = count_outbound_links(html_text, url)
    if outbound < 1:
        issues.append("outbound_links")

    # 12. Image present
    if total_imgs == 0:
        issues.append("image_present")

    # 13. Keyphrase density
    main_text = get_main_text(html_text)
    density = count_keyphrase_density(main_text, keyword)
    if density < MIN_DENSITY or density > MAX_DENSITY:
        issues.append("keyword_density")

    # 14. Paragraph length
    para_counts = get_paragraph_word_counts(html_text)
    max_para = max(para_counts) if para_counts else 0
    if max_para > MAX_PARA_WORDS:
        issues.append("paragraph_length")

    # 15. Transition words
    tshare = count_transition_words(main_text)
    if tshare < MIN_TRANSITION:
        issues.append("transition_words")

    # 16. Passive voice
    pshare = count_passive_voice(main_text)
    if pshare > MAX_PASSIVE:
        issues.append("passive_voice")

    # 17. Flesch reading ease
    fle = flesch_reading_ease(main_text)
    if fle < MIN_FLESCH:
        issues.append("flesch_ease")

    score = max(0, 100 - sum(WEIGHTS.get(i, 5) for i in issues))
    return score, issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="B1: SEO Linter (TruSEO lookalike)")
    ap.add_argument("--live", action="store_true", help="Fetch live pages (requires network)")
    ap.add_argument("--limit", type=int, default=0, help="First N posts (0=all)")
    args = ap.parse_args(argv)

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[:args.limit]

    print(f"[B1] Loaded {len(rows)} posts from {CSV_PATH.name}")
    print(f"[B1] Mode: {'LIVE' if args.live else 'LOCAL (csv-only)'}")

    scores = []
    all_issues = []
    for row in rows:
        url = row["new_url"]
        company = row.get("company", "")
        ptype = row.get("type", "news")

        if args.live:
            keyword = infer_keyword(company, ptype)
            score, issues = live_score(url, keyword)
        else:
            score, issues = local_score(row)

        if issues:
            all_issues.extend(issues)
        scores.append({
            "post_id": row["post_id"],
            "url": url,
            "score": score,
            "issues": ";".join(issues) if issues else "ok",
            "type": ptype,
            "rule": row.get("rule", ""),
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["post_id", "url", "score", "issues", "type", "rule"])
        w.writeheader()
        w.writerows(scores)
    print(f"[B1] Results: {OUT_CSV} ({len(scores)} rows)")

    score_dist = Counter(s["score"] // 10 * 10 for s in scores)
    avg = sum(s["score"] for s in scores) / len(scores) if scores else 0
    above_80 = sum(1 for s in scores if s["score"] >= 80)
    mid50_79 = sum(1 for s in scores if 50 <= s["score"] < 80)
    below_50 = sum(1 for s in scores if s["score"] < 50)
    issue_counts = Counter(all_issues)

    print(f"\n[B1] Average score: {avg:.1f}/100")
    print("[B1] Score distribution:")
    for bucket in range(100, -1, -10):
        print(f"    {bucket:>3}-{bucket+9:<3}: {score_dist.get(bucket, 0)}")
    print(f"\n[B1] 80+: {above_80}  |  50-79: {mid50_79}  |  below 50: {below_50}")
    print("[B1] Top 5 failing checks:")
    for check, count in issue_counts.most_common(5):
        print(f"    {check}: {count}")

    OUT_SUMMARY.write_text(
        f"B1 SEO Lint Summary (TruSEO lookalike)\n"
        f"Mode: {'LIVE' if args.live else 'LOCAL (csv-only)'}\n"
        f"Posts: {len(scores)}\n"
        f"Average: {avg:.1f}/100\n"
        f"80+: {above_80}  50-79: {mid50_79}  below 50: {below_50}\n"
        f"Top 5 failing checks:\n"
        + "".join(f"  {c}: {n}\n" for c, n in issue_counts.most_common(5))
        + "\nNOTE: Local mode only checks structural rules (title width, "
        "meta length, keyphrase in title/slug/description, URL depth).\n"
        "      Content-level checks (H1, images, readability) require --live mode.\n",
        encoding="utf-8"
    )
    print(f"[B1] Summary: {OUT_SUMMARY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
