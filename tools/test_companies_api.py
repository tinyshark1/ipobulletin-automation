import urllib.request
import json

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/companies?limit=10", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    data = json.loads(r.read().decode())
    print("Companies count:", len(data.get("data", [])) if isinstance(data, dict) else len(data))
    if isinstance(data, dict) and data.get("data"):
        print("Sample company:", data["data"][0])
