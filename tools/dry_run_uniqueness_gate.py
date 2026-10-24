import os
import json
import urllib.request
import re
import sys
from typing import Dict, Any, List
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parent.parent

def fetch_last_30_posts():
    base = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
    url = f"{base}/wp-json/wp/v2/posts?per_page=30&_fields=id,title,content,categories,date,link"
    req = urllib.request.Request(url, headers={"User-Agent": "IPO-DryRun/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    posts = fetch_last_30_posts()
    print(f"Fetched {len(posts)} recent posts from live site.")

    from quality.publish_rules import has_original_element
    from quality.prepublish_gate import check_same_entity_similarity_90d, _norm
    import html
    import sqlite3
    from content.dedup import is_entity_match, extract_entity_from_title
    from quality.prepublish_gate import _similarity

    # Pre-fetch 90d published titles
    con = sqlite3.connect("data/published.db")
    cur = con.cursor()
    cur.execute("SELECT id, title, published_at FROM published_articles ORDER BY id DESC")
    all_db_rows = cur.fetchall()
    con.close()

    results = []
    lacks_orig_count = 0
    dup_blocked_count = 0
    passed_count = 0

    for i, p in enumerate(posts, 1):
        pid = p["id"]
        raw_title = p.get("title", {}).get("rendered", "")
        title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
        content = p.get("content", {}).get("rendered", "")
        
        orig_ok, orig_reasons = has_original_element(content, title=title)
        
        # Check against DB rows that are NOT this post itself
        # (Exclude posts with identical title or wp_post_id)
        other_titles = [r[1] for r in all_db_rows if r[1] and _norm(r[1]) != _norm(title)]
        
        entity_dup = check_same_entity_similarity_90d(title, exclude_title=title)
        
        status = "PUBLISH"
        reasons = []
        if not orig_ok:
            status = "DRAFT"
            reasons.append("Lacks original element (table/quote/analysis)")
            lacks_orig_count += 1
        if entity_dup:
            status = "BLOCK"
            reasons.append(f"90d similarity: {entity_dup}")
            dup_blocked_count += 1
        if orig_ok and not entity_dup:
            passed_count += 1

        results.append({
            "num": i,
            "id": pid,
            "title": title,
            "orig_ok": orig_ok,
            "orig_reasons": orig_reasons,
            "entity_dup": entity_dup,
            "status": status,
            "reasons": reasons
        })

    print("\n=== DRY RUN REPORT: LAST 30 POSTS ===")
    print(f"Total Evaluated: {len(results)}")
    print(f"Passed (Publish): {passed_count} ({passed_count/len(results)*100:.1f}%)")
    print(f"Sent to Draft (Lacks Original Element): {lacks_orig_count} ({lacks_orig_count/len(results)*100:.1f}%)")
    print(f"Blocked (90d Semantic Duplicate): {dup_blocked_count} ({dup_blocked_count/len(results)*100:.1f}%)\n")

    for r in results:
        status_tag = f"[{r['status']}]"
        print(f"{r['num']:2d}. {status_tag:9s} Post #{r['id']}: {r['title']}")
        if r["reasons"]:
            print(f"    Reason: {'; '.join(r['reasons'])}")
        elif r["orig_reasons"]:
            print(f"    Original Elements: {', '.join(r['orig_reasons'])}")

if __name__ == "__main__":
    main()
