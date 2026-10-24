import urllib.request
import json

req = urllib.request.Request("https://api.ipobulletin.com/api/v1/site-bundle", headers={"User-Agent": "test/1.0"})
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        bundle = json.loads(r.read().decode())
        print(f"Generated at: {bundle.get('generated_at')}")
        for item in bundle.get("gmp", [])[:8]:
            print(f"Name: {item.get('ipo_name')}")
            print(f"  status: {item.get('status')}")
            print(f"  gmp: {item.get('gmp')} | gmp_pct: {item.get('gmp_pct')}")
            print(f"  subscribed_times: {item.get('subscribed_times')}")
            print(f"  price: {item.get('price_band_low')} - {item.get('price_band_high')}")
except Exception as e:
    print(e)
