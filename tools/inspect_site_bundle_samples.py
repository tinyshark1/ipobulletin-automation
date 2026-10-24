import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    bundle = json.loads(r.read().decode())
    print("Upcoming sample 0:", json.dumps(bundle["upcoming"][0], indent=2))
    print("Upcoming sample 1:", json.dumps(bundle["upcoming"][1], indent=2))
    print("GMP sample 0:", json.dumps(bundle["gmp"][0], indent=2))
