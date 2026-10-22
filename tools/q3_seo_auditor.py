import json
import re
import os
import sys
from collections import Counter, defaultdict
from urllib.parse import urlparse
import csv

def strip_tags(html_text):
    if not html_text:
        return ""
    text = re.sub(r'<script.*?</script>', '', html_text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    return ' '.join(text.split())

def extract_links(html_text):
    if not html_text:
        return []
    # Find all href in <a ...>
    raw_links = re.findall(r'<a\s+[^>]*?href=["\']([^"\']+)["\']', html_text, flags=re.IGNORECASE)
    return raw_links

def normalize_slug(url):
    if not url:
        return ""
    parsed = urlparse(url)
    path = parsed.path.strip('/')
    parts = path.split('/')
    return parts[-1] if parts else ""

def clean_url(url):
    if not url:
        return ""
    parsed = urlparse(url)
    path = parsed.path
    if not path.endswith('/') and '.' not in path.split('/')[-1]:
        path += '/'
    return f"https://ipobulletin.com{path}"

def main():
    print("Loading data...")
    cache_path = 'data/all_wp_posts_cache.json'
    if not os.path.exists(cache_path):
        print(f"Error: {cache_path} not found")
        sys.exit(1)

    posts = json.load(open(cache_path, encoding='utf-8'))
    print(f"Loaded {len(posts)} posts from {cache_path}")

    # Build post lookup
    posts_by_id = {}
    posts_by_url = {}
    posts_by_slug = {}

    for p in posts:
        pid = p['id']
        link = clean_url(p['link'])
        slug = normalize_slug(link)
        title = p['title']['rendered'] if isinstance(p['title'], dict) else str(p['title'])
        content_html = p['content']['rendered'] if isinstance(p['content'], dict) else str(p['content'])
        text = strip_tags(content_html)
        words = len(text.split())

        item = {
            'id': pid,
            'title': title,
            'link': link,
            'slug': slug,
            'date': p.get('date', ''),
            'categories': p.get('categories', []),
            'content_html': content_html,
            'text': text,
            'word_count': words,
            'title_len': len(title),
            'links_out': [],
            'internal_links_out': [],
            'incoming_links': []
        }
        posts_by_id[pid] = item
        posts_by_url[link] = item
        posts_by_slug[slug] = item

    # 1. Titles & Descriptions Coverage
    print("\n--- 1. TITLES & DESCRIPTIONS AUDIT ---")
    title_lens = [p['title_len'] for p in posts_by_id.values()]
    avg_title_len = sum(title_lens) / len(title_lens)
    short_titles = [p for p in posts_by_id.values() if p['title_len'] < 30]
    optimal_titles = [p for p in posts_by_id.values() if 30 <= p['title_len'] <= 60]
    long_titles = [p for p in posts_by_id.values() if 60 < p['title_len'] <= 70]
    very_long_titles = [p for p in posts_by_id.values() if p['title_len'] > 70]

    print(f"Total posts: {len(posts_by_id)}")
    print(f"Titles present: {len(posts_by_id)} (100%)")
    print(f"Title length min: {min(title_lens)}, max: {max(title_lens)}, avg: {avg_title_len:.1f}")
    print(f"Short (<30 chars, under-optimized): {len(short_titles)}")
    print(f"Optimal (30-60 chars, Google SERP safe): {len(optimal_titles)} ({len(optimal_titles)/len(posts)*100:.1f}%)")
    print(f"Long (61-70 chars, potential truncation): {len(long_titles)} ({len(long_titles)/len(posts)*100:.1f}%)")
    print(f"Very Long (>70 chars, guaranteed truncation in SERP): {len(very_long_titles)} ({len(very_long_titles)/len(posts)*100:.1f}%)")

    # 2. Duplicate Titles & Near-Duplicates
    print("\n--- 2. DUPLICATE TITLES AUDIT ---")
    title_counter = Counter([p['title'] for p in posts_by_id.values()])
    exact_dup_titles = {t: c for t, c in title_counter.items() if c > 1}
    print(f"Exact duplicate title strings: {len(exact_dup_titles)}")

    # Near duplicates: normalize title
    def normalize_title_text(t):
        t = t.lower()
        t = re.sub(r'[^a-z0-9\s]', ' ', t)
        words = [w for w in t.split() if w not in ('ipo', 'in', 'and', 'the', 'of', 'for', 'to', 'a', 'on', 'with', 'as', 'at', 'today', 'shares', 'stock', 'bulletin')]
        return ' '.join(words)

    norm_title_map = defaultdict(list)
    for p in posts_by_id.values():
        nt = normalize_title_text(p['title'])
        # use first 5 significant words
        key = ' '.join(nt.split()[:5])
        norm_title_map[key].append(p)

    clusters = {k: v for k, v in norm_title_map.items() if len(v) > 1 and len(k) > 5}
    print(f"High-similarity title clusters (first 5 core words matching): {len(clusters)} clusters ({sum(len(v) for v in clusters.values())} posts)")

    # 3. Canonical Map & Permalink Structure
    print("\n--- 3. CANONICAL MAP & URL STRUCTURE ---")
    category_prefixes = Counter()
    non_https = []
    trailing_slash_missing = []
    uppercase_urls = []

    for p in posts_by_id.values():
        raw_url = p['link']
        parsed = urlparse(raw_url)
        if parsed.scheme != 'https':
            non_https.append(raw_url)
        if not parsed.path.endswith('/'):
            trailing_slash_missing.append(raw_url)
        if any(c.isupper() for c in parsed.path):
            uppercase_urls.append(raw_url)

        parts = parsed.path.strip('/').split('/')
        if len(parts) > 1:
            prefix = parts[0]
            category_prefixes[prefix] += 1
        else:
            category_prefixes['[root_or_single_slug]'] += 1

    print(f"URL Scheme: {len(posts_by_id) - len(non_https)} HTTPS, {len(non_https)} HTTP")
    print(f"Trailing slashes missing: {len(trailing_slash_missing)}")
    print(f"Uppercase characters in URL: {len(uppercase_urls)}")
    print("URL Path Prefixes breakdown:")
    for pref, count in category_prefixes.most_common():
        print(f"  /{pref}/: {count} posts ({count/len(posts)*100:.1f}%)")

    # 4. Internal Links & Orphan Pages
    print("\n--- 4. INTERNAL LINKS & ORPHAN PAGES AUDIT ---")
    core_pages = {
        'https://ipobulletin.com/': 0,
        'https://ipobulletin.com/upcoming-ipos/': 0,
        'https://ipobulletin.com/open-ipos/': 0,
        'https://ipobulletin.com/gmp-updates/': 0,
        'https://ipobulletin.com/listed-ipos/': 0,
        'https://ipobulletin.com/check-allotment/': 0,
        'https://ipobulletin.com/about-us/': 0,
        'https://ipobulletin.com/contact-us/': 0,
        'https://ipobulletin.com/privacy-policy/': 0,
        'https://ipobulletin.com/terms-and-conditions/': 0,
    }

    total_internal_links = 0
    posts_with_zero_links_out = 0
    external_domains_cited = Counter()

    for pid, p in posts_by_id.items():
        links = extract_links(p['content_html'])
        p['links_out'] = links
        int_links = []
        for l in links:
            parsed = urlparse(l)
            domain = parsed.netloc.lower()
            if domain in ('ipobulletin.com', 'www.ipobulletin.com') or (domain == '' and l.startswith('/')):
                # Internal link
                target_url = clean_url(f"https://ipobulletin.com{parsed.path}")
                int_links.append(target_url)
                # Check core pages
                if target_url in core_pages:
                    core_pages[target_url] += 1
                # Check target post
                target_slug = normalize_slug(target_url)
                if target_url in posts_by_url:
                    posts_by_url[target_url]['incoming_links'].append(p['link'])
                elif target_slug in posts_by_slug:
                    posts_by_slug[target_slug]['incoming_links'].append(p['link'])
            elif domain:
                external_domains_cited[domain] += 1

        p['internal_links_out'] = int_links
        total_internal_links += len(int_links)
        if len(int_links) == 0:
            posts_with_zero_links_out += 1

    in_degrees = [len(p['incoming_links']) for p in posts_by_id.values()]
    orphan_posts = [p for p in posts_by_id.values() if len(p['incoming_links']) == 0]
    one_link_posts = [p for p in posts_by_id.values() if len(p['incoming_links']) == 1]
    two_to_five_posts = [p for p in posts_by_id.values() if 2 <= len(p['incoming_links']) <= 5]
    well_linked_posts = [p for p in posts_by_id.values() if len(p['incoming_links']) > 5]

    print(f"Total internal links extracted from article bodies: {total_internal_links}")
    print(f"Average internal links per post: {total_internal_links/len(posts_by_id):.2f}")
    print(f"Posts with 0 internal links outgoing: {posts_with_zero_links_out} ({posts_with_zero_links_out/len(posts)*100:.1f}%)")
    print(f"Incoming link distribution (In-degree):")
    print(f"  Orphan posts (0 incoming internal links from other articles): {len(orphan_posts)} ({len(orphan_posts)/len(posts)*100:.1f}%)")
    print(f"  Weakly linked posts (1 incoming link): {len(one_link_posts)} ({len(one_link_posts)/len(posts)*100:.1f}%)")
    print(f"  Moderately linked (2-5 incoming links): {len(two_to_five_posts)} ({len(two_to_five_posts)/len(posts)*100:.1f}%)")
    print(f"  Strongly linked (>5 incoming links): {len(well_linked_posts)} ({len(well_linked_posts)/len(posts)*100:.1f}%)")

    print("\nCore pages incoming link counts from article bodies:")
    for curl, count in core_pages.items():
        print(f"  {curl}: {count} links")

    print("\nTop 5 External Authority Domains Cited in Articles:")
    for dom, count in external_domains_cited.most_common(5):
        print(f"  {dom}: {count} citations")

    # 5. Thin-Page List & Word Counts
    print("\n--- 5. THIN-PAGE AUDIT ---")
    word_counts = [p['word_count'] for p in posts_by_id.values()]
    avg_words = sum(word_counts) / len(word_counts)
    thin_under_300 = [p for p in posts_by_id.values() if p['word_count'] < 300]
    borderline_300_600 = [p for p in posts_by_id.values() if 300 <= p['word_count'] < 600]
    standard_600_1000 = [p for p in posts_by_id.values() if 600 <= p['word_count'] < 1000]
    comprehensive_1000_plus = [p for p in posts_by_id.values() if p['word_count'] >= 1000]

    print(f"Word count stats: min={min(word_counts)}, max={max(word_counts)}, avg={avg_words:.1f}, median={sorted(word_counts)[len(word_counts)//2]}")
    print(f"Thin posts (<300 words, high Google Helpful Content risk): {len(thin_under_300)} ({len(thin_under_300)/len(posts)*100:.1f}%)")
    print(f"Borderline (300-599 words): {len(borderline_300_600)} ({len(borderline_300_600)/len(posts)*100:.1f}%)")
    print(f"Standard (600-999 words): {len(standard_600_1000)} ({len(standard_600_1000)/len(posts)*100:.1f}%)")
    print(f"Comprehensive (>=1000 words): {len(comprehensive_1000_plus)} ({len(comprehensive_1000_plus)/len(posts)*100:.1f}%)")

    # Save summary stats to json for reporting
    stats = {
        'total_posts': len(posts_by_id),
        'title_stats': {
            'avg_len': avg_title_len,
            'short_count': len(short_titles),
            'optimal_count': len(optimal_titles),
            'long_count': len(long_titles),
            'very_long_count': len(very_long_titles)
        },
        'duplicate_clusters_count': len(clusters),
        'category_prefixes': dict(category_prefixes),
        'internal_links': {
            'total': total_internal_links,
            'avg_per_post': total_internal_links / len(posts_by_id),
            'orphans': len(orphan_posts),
            'one_link': len(one_link_posts),
            'two_to_five': len(two_to_five_posts),
            'well_linked': len(well_linked_posts),
            'zero_links_out': posts_with_zero_links_out
        },
        'core_pages_links': core_pages,
        'word_count_stats': {
            'avg_words': avg_words,
            'thin_under_300': len(thin_under_300),
            'borderline_300_600': len(borderline_300_600),
            'standard_600_1000': len(standard_600_1000),
            'comprehensive_1000_plus': len(comprehensive_1000_plus)
        },
        'top_orphans': [{'id': p['id'], 'title': p['title'], 'link': p['link'], 'words': p['word_count']} for p in orphan_posts[:20]],
        'top_thin': [{'id': p['id'], 'title': p['title'], 'link': p['link'], 'words': p['word_count']} for p in thin_under_300[:20]]
    }

    with open('data/seo_baseline_computed_stats.json', 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2)
    print("\nSaved computed stats to data/seo_baseline_computed_stats.json")

if __name__ == '__main__':
    main()
