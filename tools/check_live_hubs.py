import urllib.request
import json

url = "https://ipobulletin.com/wp-json/wp/v2/ipos?per_page=100"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8-sig")
        terms = json.loads(raw)
        print(f"Total live ipos terms: {len(terms)}")
        for t in terms:
            name = t.get('name')
            slug = t.get('slug')
            count = t.get('count')
            tid = t.get('id')
            link = t.get('link')
            # Check for suspicious or bogus terms
            suspicious = any(w in name.lower() for w in ['quota', 'employee', 'reservation', 'guide', 'rule', 'process'])
            flag = " [BOGUS/FLAGGED]" if suspicious else ""
            print(f"  ID {tid:3d}: {name:<45} (/{slug}/) count={count}{flag}")
except Exception as e:
    print(f"Error checking live hubs: {e}")
