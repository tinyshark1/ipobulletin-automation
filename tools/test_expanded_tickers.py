import requests
import json

symbols = {
    'NIFTY 50': '^NSEI',
    'BANK NIFTY': '^NSEBANK',
    'SENSEX': '^BSESN',
    'INDIA VIX': '^INDIAVIX',
    'GOLD': 'GC=F',
    'BRENT CRUDE': 'BZ=F',
    'USD/INR': 'INR=X'
}

headers = {'User-Agent': 'Mozilla/5.0'}

for name, sym in symbols.items():
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            meta = data.get('chart', {}).get('result', [{}])[0].get('meta', {})
            price = meta.get('regularMarketPrice')
            prev = meta.get('previousClose') or meta.get('chartPreviousClose') or price
            pct = ((price - prev) / prev * 100) if prev else 0
            print(f"PASS: {name} ({sym}) -> {price} ({pct:+.2f}%)")
        else:
            print(f"FAIL: {name} ({sym}) -> HTTP {r.status_code}")
    except Exception as e:
        print(f"ERROR: {name} ({sym}) -> {e}")
