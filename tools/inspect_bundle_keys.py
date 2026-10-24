import urllib.request
import json

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        bundle = json.loads(r.read().decode())
        print("Bundle keys:", list(bundle.keys()))
        for k in bundle.keys():
            val = bundle[k]
            if isinstance(val, (str, int, float, bool)):
                print(f"  {k}: {val}")
            elif isinstance(val, list):
                print(f"  {k}: list of length {len(val)}")
                if len(val) > 0 and isinstance(val[0], dict):
                    print(f"    sample item keys: {list(val[0].keys())}")
            elif isinstance(val, dict):
                print(f"  {k}: dict keys {list(val.keys())}")
except Exception as e:
    print("Error fetching bundle:", e)
