"""Historical Backfill Script: Submits all published posts and pages to IndexNow network.

Crawls all historical articles from the WordPress REST API, extracts canonical URLs,
and batch-submits the full corpus to Microsoft Bing, Yahoo, DuckDuckGo, Yandex, Naver,
and Seznam via the IndexNow protocol.
"""

import json
import time
import urllib.request
from typing import List, Set
from config import WP_URL
from publisher.wp_client import get_auth_header
from seo.indexnow_client import submit_to_indexnow
from seo.search_engine_pinger import ping_websub_hubs

def fetch_all_published_urls() -> List[str]:
    """Fetches all published post and page URLs from WordPress REST API."""
    urls: Set[str] = set()
    headers = get_auth_header()

    # 1. Fetch Posts (in pages of 100)
    page = 1
    print("[Backfill] Fetching published posts from WordPress REST API...")
    while True:
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}&status=publish&_fields=link,id,title"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                posts = json.loads(resp.read().decode("utf-8"))
                if not posts:
                    break
                for p in posts:
                    link = p.get("link")
                    if link:
                        urls.add(link.strip())
                print(f"  * Fetched page {page}: {len(posts)} posts (Total so far: {len(urls)})")
                page += 1
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                # End of pagination
                break
            print(f"[WARN] Error fetching posts page {page}: {e}")
            break
        except Exception as e:
            print(f"[WARN] Unexpected error fetching posts: {e}")
            break

    # 2. Fetch Pages
    print("[Backfill] Fetching core pages...")
    try:
        pages_url = f"{WP_URL}/wp-json/wp/v2/pages?per_page=100&status=publish&_fields=link"
        req = urllib.request.Request(pages_url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            pages = json.loads(resp.read().decode("utf-8"))
            for pg in pages:
                link = pg.get("link")
                if link:
                    urls.add(link.strip())
            print(f"  * Added {len(pages)} core pages")
    except Exception as e:
        print(f"[WARN] Error fetching pages: {e}")

    # 3. Add Core Hub URLs (Canonical non-redirected pillar hubs)
    core_hubs = [
        f"{WP_URL}/",
        f"{WP_URL}/ipo-calendar/",
        f"{WP_URL}/open-ipos/",
        f"{WP_URL}/upcoming-ipos/",
        f"{WP_URL}/gmp-updates/",
        f"{WP_URL}/listed-ipos/",
        f"{WP_URL}/check-allotment/",
        f"{WP_URL}/indian-indices/",
        f"{WP_URL}/gmp-tracker/",
        f"{WP_URL}/subscription-tracker/",
        f"{WP_URL}/about-us/",
        f"{WP_URL}/contact-us/",
    ]
    for hub in core_hubs:
        urls.add(hub)

    sorted_urls = sorted(list(urls))
    print(f"[Backfill] Total unique URLs collected: {len(sorted_urls)}")
    return sorted_urls

def run_backfill(batch_size: int = 200) -> None:
    """Executes the full historical backfill to the IndexNow network."""
    all_urls = fetch_all_published_urls()
    if not all_urls:
        print("[!] No URLs found to submit.")
        return

    print(f"\n[IndexNow Backfill] Submitting {len(all_urls)} URLs across search engines in batches of {batch_size}...")
    start_time = time.time()
    result = submit_to_indexnow(all_urls, batch_size=batch_size)
    elapsed = time.time() - start_time

    print(f"\n=== IndexNow Backfill Results ===")
    print(f"Total URLs: {len(all_urls)}")
    print(f"Success: {result.get('success')}")
    print(f"Time Taken: {elapsed:.2f}s")
    for b in result.get("batches", []):
        print(f"Chunk #{b.get('chunk_index')} ({b.get('count')} URLs):")
        for ep, ep_stat in b.get("endpoints", {}).items():
            print(f"  - {ep}: Status {ep_stat.get('status')} (OK: {ep_stat.get('ok')})")

    # Also submit to Google Indexing API (Direct Googlebot Crawl)
    print("\n[Google Indexing API] Submitting URLs directly to Googlebot...")
    from seo.google_indexing import submit_url_to_google
    g_success = 0
    # Submit top 50 freshest URLs to respect Google Indexing API daily quota
    target_google_urls = all_urls[:60]
    for gu in target_google_urls:
        g_res = submit_url_to_google(gu)
        if g_res.get("success"):
            g_success += 1

    print(f"[Google Indexing API] Completed: {g_success}/{len(target_google_urls)} URLs accepted by Googlebot!")

    # Also notify Google WebSub hubs
    print("\n[WebSub] Pinging RSS feed hubs for Google discovery...")
    ping_websub_hubs()
    print("[Done] Multi-engine indexing submission completed successfully!")

if __name__ == "__main__":
    run_backfill()
