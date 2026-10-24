import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/companies?limit=5", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    data = json.loads(r.read().decode())
    print("Company item keys:", list(data["data"][0].keys()) if data.get("data") else "empty")
    if data.get("data"):
        print(json.dumps(data["data"][0], indent=2))
