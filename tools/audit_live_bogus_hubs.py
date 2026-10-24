import urllib.request
import json

all_terms = []
page = 1
while True:
    url = f"https://ipobulletin.com/wp-json/wp/v2/ipos?per_page=100&page={page}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8-sig")
            data = json.loads(raw)
            if not data:
                break
            all_terms.extend(data)
            page += 1
    except Exception as e:
        break

print(f"Total live ipob_ipo terms across all pages: {len(all_terms)}")

bogus_keywords = [
    'quota', 'employee', 'reservation', 'guide', 'process', 'asba', 'anchor investor portion',
    'fixed', 'exclusive', 'indian', 'ai', 'fintech', 'largest', 'bezos', 'africa'
]

bogus = []
for t in all_terms:
    name = t.get('name', '')
    slug = t.get('slug', '')
    count = t.get('count', 0)
    tid = t.get('id')
    low = name.lower()
    if any(k in low for k in bogus_keywords) or name in ['EXCLUSIVE IPO', 'Fixed IPO', 'Indian IPO', 'AI IPO', 'Fintech IPO']:
        bogus.append(t)

print(f"\nFound {len(bogus)} bogus / non-company hub terms on live:")
for b in bogus:
    print(f"  - Term ID {b['id']:3d} | Name: '{b['name']}' | Slug: '/{b['slug']}/' | Post Count: {b['count']}")
