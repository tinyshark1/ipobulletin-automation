import urllib.request
import json

endpoints = [
    "https://api.ipobulletin.com/api/v1/ipos/upcoming",
    "https://api.ipobulletin.com/api/v1/ipos/listed",
    "https://api.ipobulletin.com/api/v1/ipos/recent",
    "https://api.ipobulletin.com/api/v1/ipos",
    "https://api.ipobulletin.com/openapi.json",
    "https://api.ipobulletin.com/health"
]

for url in endpoints:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "test/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())
            print(f"SUCCESS {url}: {type(data)} with {len(data) if isinstance(data, (list, dict)) else 0} items")
    except Exception as e:
        print(f"FAIL {url}: {e}")
