import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
try:
    with urllib.request.urlopen(req) as r:
        bundle = json.loads(r.read().decode())
        print("Bundle keys:", list(bundle.keys()) if isinstance(bundle, dict) else len(bundle))
        for k, v in bundle.items():
            print(f"Key '{k}': {type(v)}, count={len(v) if isinstance(v, (list, dict)) else v}")
except Exception as e:
    print("Bundle error:", e)
