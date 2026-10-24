import urllib.request
import json
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/ipos/upcoming", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    data = json.loads(r.read().decode())
    items = data.get("data", [])
    print(f"Total items in /api/v1/ipos/upcoming: {len(items)}")
    status_counts = Counter(item.get("status") for item in items)
    print("Status counts:", status_counts)
    
    # Check items with listing_date or status == 'listed' or 'closed'
    has_listing = [i for i in items if i.get("listing_date")]
    print(f"Items with listing_date: {len(has_listing)}")
    for i in has_listing[:5]:
        print(f"  {i['ipo_name']} | status={i['status']} | listing_date={i['listing_date']}")
