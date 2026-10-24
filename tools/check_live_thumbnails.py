import urllib.request
import json
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

req = urllib.request.Request('https://ipobulletin.com/wp-json/wp/v2/posts?per_page=30', headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode('utf-8-sig')
        posts = json.loads(raw)
    print(f"Fetched {len(posts)} posts from live site.")
    
    mismatches = []
    for p in posts:
        pid = p['id']
        title = p['title']['rendered']
        link = p['link']
        mid = p.get('featured_media')
        if not mid:
            continue
        try:
            mreq = urllib.request.Request(f'https://ipobulletin.com/wp-json/wp/v2/media/{mid}', headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(mreq, timeout=10) as mresp:
                media = json.loads(mresp.read().decode('utf-8-sig'))
                media_url = media.get('source_url', '')
                media_title = media.get('title', {}).get('rendered', '')
                alt = media.get('alt_text', '')
                filename = media_url.split('/')[-1] if media_url else ''
                
                # Check known companies
                companies = ['black-opal', 'cremica', 'tata-capital', 'ather-energy', 'ntpc-green', 'swiggy', 'hyundai', 'bajaj-housing', 'waaree']
                img_company = None
                for c in companies:
                    if c in filename.lower() or c.replace('-', ' ') in media_title.lower() or c.replace('-', ' ') in alt.lower():
                        img_company = c
                        break
                
                if img_company:
                    clean_c = img_company.replace('-', ' ')
                    # Check if company name is in post title or slug
                    if clean_c not in title.lower() and clean_c not in link.lower():
                        mismatches.append({
                            'id': pid,
                            'title': title,
                            'link': link,
                            'media_id': mid,
                            'img_company': img_company,
                            'filename': filename
                        })
        except Exception as me:
            pass

    print(f"\nTotal live mismatches found: {len(mismatches)}")
    for m in mismatches:
        print(f"- Post {m['id']}: \"{m['title']}\"")
        print(f"  Wrong Image ({m['img_company']}): {m['filename']}")
        print(f"  URL: {m['link']}\n")

except Exception as e:
    print("Failed to check live posts:", e)
