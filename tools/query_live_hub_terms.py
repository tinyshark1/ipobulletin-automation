import urllib.request, json

def fetch_terms():
    terms = []
    page = 1
    while True:
        url = f'https://ipobulletin.com/wp-json/wp/v2/ipos?per_page=100&page={page}'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode('utf-8-sig'))
                if not data:
                    break
                terms.extend(data)
                page += 1
        except Exception as e:
            break
    return terms

terms = fetch_terms()
print(f'Total live terms fetched: {len(terms)}')

target_names = [
    'employee', 'africa', 'anchor', 'asba', 'fixed', 'ai', 'fintech', 'exclusive',
    'indian', 'bezos', 'openai', 'airtel', 'hyundai', 'dudani', 'inox', 'roongta',
    'royal chain', 'sai urja', 'ss retail', 'vaibhav', 'assetgro'
]

matching = []
for t in terms:
    name = t['name'].lower()
    slug = t['slug']
    for target in target_names:
        if target in name or target in slug:
            matching.append(t)
            break

matching.sort(key=lambda x: x['id'])
print(f"{'ID':4} | {'Posts':5} | {'Term Name':38} | {'Slug':35}")
print('-' * 85)
for t in matching:
    print(f"{t['id']:4} | {t['count']:5} | {t['name']:38} | {t['slug']:35}")
