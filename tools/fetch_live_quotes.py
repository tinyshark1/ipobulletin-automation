import urllib.request
import json
import datetime

for sym, name in [('%5ENSEI', 'NIFTY 50'), ('%5EBSESN', 'BSE SENSEX')]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        meta = data['chart']['result'][0]['meta']
        ts = meta.get('regularMarketTime')
        dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
        ist = dt.astimezone(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
        price = meta.get("regularMarketPrice")
        prev = meta.get("chartPreviousClose")
        chg = price - prev
        pct = (chg / prev) * 100
        print(f"=== {name} ({sym}) ===")
        print(f"Price: {price:,.2f}")
        print(f"Previous Close: {prev:,.2f}")
        print(f"Change: {chg:+,.2f} ({pct:+.2f}%)")
        print(f"Market Time Epoch: {ts}")
        print(f"Market Time UTC: {dt.isoformat()}")
        print(f"Market Time IST: {ist.strftime('%d %b %Y, %H:%M IST')}")
        print("Raw Meta JSON:")
        print(json.dumps(meta, indent=2))
        print()
