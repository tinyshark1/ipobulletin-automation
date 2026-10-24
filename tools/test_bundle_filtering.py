import urllib.request
import json
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
today = datetime.now(IST).date()

# Known listed blacklist from work order / listed register
LISTED_COMPANIES = {
    "hexaware", "hexaware technologies", "hdb financial", "hdb financial services",
    "nsdl", "national securities depository", "tata capital", "hyundai motor india",
    "hyundai", "bajaj housing finance", "premier energies", "western carriers",
    "krn heat exchanger", "ceigall india", "firstcry", "brainbees", "unicommerce",
    "gala precision", "akums drugs", "ola electric"
}

def is_listed(name):
    norm = "".join(c for c in name.lower() if c.isalnum() or c.isspace()).strip()
    return any(l in norm for l in LISTED_COMPANIES)

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    bundle = json.loads(r.read().decode())

upcoming_raw = bundle.get("upcoming", [])
print(f"Total upcoming raw: {len(upcoming_raw)}")

open_items = []
upcoming_items = []

for item in upcoming_raw:
    name = item.get("ipo_name", "")
    if is_listed(name):
        print(f"FILTERED OUT LISTED COMPANY: {name}")
        continue
    status = (item.get("status") or "").lower()
    if status == "bidding" or status == "open":
        open_items.append(item)
    elif status == "upcoming":
        upcoming_items.append(item)

print(f"Open items after filter: {len(open_items)}")
for o in open_items:
    print(f"  Open: {o['ipo_name']} ({o['issue_type']}) - {o['open_date']} to {o['close_date']}")

print(f"\nUpcoming items after filter (first 10): {len(upcoming_items)}")
for u in upcoming_items[:10]:
    print(f"  Upcoming: {u['ipo_name']} ({u['issue_type']}) - open:{u['open_date']}")
