import sys
import urllib.request
import json
import re
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
today = datetime.now(IST).date()

LISTED_BLACKLIST = [
    "hexaware", "hdb financial", "nsdl", "national securities depository",
    "tata capital", "hyundai motor", "bajaj housing", "premier energies",
    "western carriers", "krn heat", "ceigall", "firstcry", "brainbees",
    "unicommerce", "gala precision", "akums", "ola electric"
]

def is_already_listed(name, symbol=""):
    s = f"{name} {symbol}".lower()
    norm = re.sub(r"[^a-z0-9 ]+", " ", s)
    for b in LISTED_BLACKLIST:
        if b in norm:
            return True
    return False

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
with urllib.request.urlopen(req) as r:
    bundle = json.loads(r.read().decode())

upcoming_raw = bundle.get("upcoming", [])
gmp_raw = bundle.get("gmp", [])

# Build GMP lookup
gmp_by_name = {}
for g in gmp_raw:
    n = g.get("ipo_name", "").lower()
    clean_n = re.sub(r"[^a-z0-9]+", "", n)
    gmp_by_name[clean_n] = g

merged = []
for item in upcoming_raw:
    name = item.get("ipo_name", "")
    symbol = item.get("nse_symbol") or ""
    if is_already_listed(name, symbol):
        continue
    
    clean_n = re.sub(r"[^a-z0-9]+", "", name.lower())
    gmp_info = gmp_by_name.get(clean_n)
    
    status = (item.get("status") or "").lower()
    if status == "bidding":
        calc_status = "open"
    elif status == "closed":
        calc_status = "closed"
    else:
        calc_status = "upcoming"
        
    p_low = item.get("price_band_low")
    p_high = item.get("price_band_high")
    if p_low and p_high:
        price_band = f"₹{int(p_low)}–₹{int(p_high)}"
    elif p_high:
        price_band = f"₹{int(p_high)}"
    else:
        price_band = "—"
        
    merged.append({
        "name": name,
        "symbol": symbol,
        "slug": item.get("slug") or "",
        "board": item.get("issue_type") or "mainboard",
        "status": calc_status,
        "price_band": price_band,
        "open_date": item.get("open_date") or "",
        "close_date": item.get("close_date") or "",
        "gmp": gmp_info.get("gmp") if gmp_info else None,
        "gmp_percent": gmp_info.get("gmp_pct") if gmp_info else None,
    })

print(f"Total merged snapshot rows: {len(merged)}")
open_rows = [m for m in merged if m["status"] == "open"]
print(f"Open rows ({len(open_rows)}):")
for r in open_rows:
    print(f"  {r['name']} | band:{r['price_band']} | open:{r['open_date']} close:{r['close_date']} | gmp:{r['gmp']}")

upcoming_rows = [m for m in merged if m["status"] == "upcoming"]
print(f"\nUpcoming rows ({len(upcoming_rows)}): (showing first 5)")
for r in upcoming_rows[:5]:
    print(f"  {r['name']} | band:{r['price_band']} | open:{r['open_date']} | gmp:{r['gmp']}")
