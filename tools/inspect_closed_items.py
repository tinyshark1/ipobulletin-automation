import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/ipos/upcoming", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    data = json.loads(r.read().decode())
    items = [i for i in data.get("data", []) if i.get("status") == "closed"]
    print(f"Closed items count: {len(items)}")
    for i in items:
        print(json.dumps(i, indent=2))
