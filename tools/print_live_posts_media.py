import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
req = urllib.request.Request('https://ipobulletin.com/wp-json/wp/v2/posts?per_page=30&_embed=1', headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        posts = json.loads(resp.read().decode('utf-8-sig'))
    print(f"Total posts: {len(posts)}")
    for p in posts:
        pid = p['id']
        title = p['title']['rendered']
        media = p.get('_embedded', {}).get('wp:featuredmedia', [])
        src = media[0].get('source_url', 'NO_MEDIA') if media else 'NO_MEDIA'
        alt = media[0].get('alt_text', '') if media else ''
        fn = src.split('/')[-1]
        print(f"Post {pid}: {title[:50]} | fn: {fn} | alt: {alt[:30]}")
except Exception as e:
    print("Error:", e)
