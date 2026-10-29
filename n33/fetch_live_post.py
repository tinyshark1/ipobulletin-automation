import urllib.request
import json
import os

req = urllib.request.Request(
    'https://ipobulletin.com/wp-json/wp/v2/posts?per_page=15',
    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
)
try:
    with urllib.request.urlopen(req) as resp:
        posts = json.loads(resp.read().decode('utf-8'))
    print(f"Fetched {len(posts)} posts from ipobulletin.com")
    candidates = []
    for p in posts:
        c = p.get('content', {}).get('rendered', '')
        has_gmp = 'GMP' in c
        has_lot = 'lot size' in c.lower()
        has_term = 'ipob-term' in c
        print(f"ID: {p['id']} | Slug: {p['slug']} | GMP: {has_gmp} | LotSize: {has_lot} | HasTermLink: {has_term}")
        if has_gmp and has_lot:
            candidates.append(p)
    if candidates:
        target = candidates[0]
        os.makedirs('n33', exist_ok=True)
        with open('n33/sample_live_post.json', 'w', encoding='utf-8') as f:
            json.dump(target, f, indent=2)
        print(f"\nSaved target candidate #{target['id']} ({target['slug']}) to n33/sample_live_post.json")
except Exception as e:
    print(f"Error fetching live posts: {e}")
