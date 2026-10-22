import urllib.request
import urllib.parse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

symbols = ['INR=X', 'BZ=F', 'GC=F', '^NSEI']
results = {}

for s in symbols:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode('utf-8'))
            chart_res = data.get('chart', {}).get('result', [])
            if chart_res:
                meta = chart_res[0].get('meta', {})
                results[s] = {
                    "symbol": s,
                    "currency": meta.get("currency"),
                    "regularMarketPrice": meta.get("regularMarketPrice"),
                    "previousClose": meta.get("previousClose"),
                    "chartPreviousClose": meta.get("chartPreviousClose"),
                    "regularMarketTime": meta.get("regularMarketTime"),
                    "exchangeTimezoneName": meta.get("exchangeTimezoneName"),
                    "full_meta": meta
                }
                price = meta.get("regularMarketPrice")
                prev = meta.get("previousClose") or meta.get("chartPreviousClose")
                chg = ((price - prev) / prev * 100) if (price is not None and prev) else 0.0
                print(f"[FETCHED] {s}: Price={price}, PrevClose={prev}, Diff%={chg:+.2f}%, Time={meta.get('regularMarketTime')}")
            else:
                print(f"[EMPTY] {s}")
    except Exception as e:
        print(f"[ERROR] {s}: {e}")
    time.sleep(2.2)

out_file = DATA_DIR / "raw_yahoo_quotes.json"
out_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
print(f"Saved {len(results)} symbols to {out_file}")
