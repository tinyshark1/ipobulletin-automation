import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/openapi.json", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    spec = json.loads(r.read().decode())
    print("API Paths:")
    for path, methods in spec.get("paths", {}).items():
        print(f"  {path}: {list(methods.keys())}")

req2 = urllib.request.Request("https://api.ipobulletin.com/api/v1/ipos/upcoming", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req2) as r:
    up = json.loads(r.read().decode())
    print("\nUpcoming response keys:", list(up.keys()) if isinstance(up, dict) else len(up))
    if isinstance(up, dict):
        for k, v in up.items():
            print(f"Key '{k}': {type(v)}, count={len(v) if isinstance(v, list) else v}")
            if isinstance(v, list) and v:
                print("First item sample:", json.dumps(v[0], indent=2))
