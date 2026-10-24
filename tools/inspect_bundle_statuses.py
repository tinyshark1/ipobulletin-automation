import urllib.request
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    bundle = json.loads(r.read().decode())
    print("Upcoming statuses:")
    for item in bundle["upcoming"]:
        print(f"  {item['ipo_name']} | status={item.get('status')} | open={item.get('open_date')} | close={item.get('close_date')} | listing={item.get('listing_date')}")

    print("\nToday items:")
    for item in bundle.get("today", []):
        print(f"  {item}")
