import json
import re
import sys
from collections import defaultdict, Counter
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parent.parent
cache_file = ROOT / "data" / "all_wp_posts_cache.json"

posts = json.loads(cache_file.read_text(encoding="utf-8"))
print(f"Total cached posts: {len(posts)}")

TEMPLATE_TABLE_HEADERS = [
    {"investor category", "reserved quota"},
    {"issue parameter", "details"},
    {"parameter", "details"},
    {"event", "tentative date"},
    {"milestone", "date"},
    {"application category", "lots"},
    {"bidding category", "shares"},
]

def clean_html(raw_html: str) -> str:
    cleaned = re.sub(r"<style.*?>.*?</style>", "", raw_html, flags=re.DOTALL)
    cleaned = re.sub(r"<script.*?>.*?</script>", "", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()

def get_post_category(p):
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
    # "IPO angle" = title or first 100 words mention an IPO/DRHP/RHP/listing/GMP/subscription of a named company.
    # 1. Check title
    title_lower = title.lower()
    ipo_terms_pat = r"\b(?:ipo|drhp|rhp|listing|gmp|grey market|subscription|allotment)\b"
    if re.search(ipo_terms_pat, title_lower):
        # Has an IPO term in title
        return True
    
    # 2. Check first 100 words of body text
    words = text.split()[:100]
    first_100_text = " ".join(words).lower()
    if re.search(ipo_terms_pat, first_100_text):
        # If it mentions an IPO term in the first 100 words, check if it's about a specific company
        # Not just generic macro mention like "amid ongoing IPO season"
        if re.search(r"\b(?:upcoming ipo|filed drhp|draft prospectus|grey market premium|ipo proceeds|public issue|ipo valuation)\b", first_100_text):
            return True
        if re.search(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:IPO|DRHP|RHP)", " ".join(words[:100])):
            return True
            
    return False

def check_original_elements(content_html: str, text: str) -> list[str]:
    elements = []
    
    # 1. What Changed box / Live update
    if any(k in content_html for k in ["ipob-whatchanged", "ipob-update", "What Changed", "What changed", "Timeline Update"]):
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
        hset = set(headers)
        # Check if it matches any boilerplate template table
        is_template = False
        for tmpl in TEMPLATE_TABLE_HEADERS:
            if tmpl.issubset(hset) or any(tmpl_term in " ".join(headers) for tmpl_term in ["reserved quota", "issue parameter", "tentative date"]):
                is_template = True
                break
        if not is_template and len(headers) >= 3:
            # Custom multi-column table (e.g. peer comparison or financial multi-year)
            elements.append("Custom Analyzed Table")
            break
            
    return elements

stats = defaultdict(lambda: defaultdict(int))

for p in posts:
    cat = get_post_category(p)
    title = p.get("title", {}).get("rendered", "") if isinstance(p.get("title"), dict) else str(p.get("title"))
    content = p.get("content", {}).get("rendered", "")
    text = clean_html(content)
    words = len(text.split())
    
    has_ipo = check_ipo_angle(title, text)
    orig_elems = check_original_elements(content, text)
    has_orig = len(orig_elems) > 0
    is_thin = words < 400
    
    stats[cat]["total"] += 1
    if has_ipo:
        stats[cat]["has_ipo"] += 1
    else:
        stats[cat]["no_ipo"] += 1
        
    if has_orig:
        stats[cat]["has_orig"] += 1
    else:
        stats[cat]["no_orig"] += 1
        
    if is_thin:
        stats[cat]["thin"] += 1

print("\n=== Audit Results by Category ===")
total_all = len(posts)
total_no_ipo = sum(s["no_ipo"] for s in stats.values())
total_no_orig = sum(s["no_orig"] for s in stats.values())
total_thin = sum(s["thin"] for s in stats.values())

print(f"{'Category':<25} | {'Total':<6} | {'No IPO Angle':<12} | {'No Orig Elements':<16} | {'Thin (<400w)':<12}")
print("-" * 80)
for cat, s in sorted(stats.items(), key=lambda x: x[1]["total"], reverse=True):
    print(f"{cat:<25} | {s['total']:<6} | {s['no_ipo']:<12} | {s['no_orig']:<16} | {s['thin']:<12}")
print("-" * 80)
print(f"{'TOTAL':<25} | {total_all:<6} | {total_no_ipo:<12} | {total_no_orig:<16} | {total_thin:<12}")
