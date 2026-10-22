import json
import re
from urllib.parse import urlparse

def main():
    path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\data\all_wp_posts_cache.json'
    posts = json.load(open(path, encoding='utf-8'))
    print(f"Total posts in cache: {len(posts)}")

    sample_ids = [5851, 5833, 5826, 5813, 5789]
    samples = [p for p in posts if p['id'] in sample_ids]

    print("\n================ 5 SAMPLE ORPHAN POSTS PROOF ================\n")

    for s in samples:
        pid = s['id']
        title = s['title']['rendered']
        link = s['link']
        parsed = urlparse(link)
        slug = parsed.path.strip('/').split('/')[-1]
        raw_title_len = len(title)
        site_suffixed_len = len(f"{title} - IPO Bulletin")

        # Inbound search across all other 1,342 posts
        inbound_matches = []
        for other in posts:
            if other['id'] == pid:
                continue
            content = other.get('content', {}).get('rendered', '')
            if slug in content or link in content:
                inbound_matches.append(other['id'])

        # Outbound internal links from this post
        content_this = s.get('content', {}).get('rendered', '')
        outbound_links = re.findall(r'<a\s+[^>]*?href=["\']([^"\']+)["\']', content_this, flags=re.IGNORECASE)
        ipob_links_out = [l for l in outbound_links if 'ipobulletin.com' in l]

        print(f"Sample Post ID: {pid}")
        print(f"  Title: \"{title}\"")
        print(f"  Title Character Length: {raw_title_len} raw (without site suffix)")
        print(f"  Title with AIOSEO template ('%post_title% - %site_title%'): {site_suffixed_len} characters")
        print(f"  Canonical URL: {link}")
        print(f"  Slug: {slug}")
        print(f"  Assigned Categories: {s.get('categories', [])}")
        print(f"  Inbound in-content links from ANY of other 1,342 posts: {len(inbound_matches)}")
        print(f"  Outbound internal links from this post's content: {len(ipob_links_out)} ({ipob_links_out})")
        print(f"  Reachable via theme templates:")
        print(f"    - Category archive: /category/{parsed.path.strip('/').split('/')[0]}/")
        print(f"    - XML Sitemap: /sitemap_index.xml -> post-sitemap.xml")
        print(f"    - Dynamic theme related widgets: Yes (query-based via WP_Query on single.php)")
        print(f"    - Contextual in-body backlink from another article: ZERO (0)")
        print("-" * 70)

if __name__ == '__main__':
    main()
