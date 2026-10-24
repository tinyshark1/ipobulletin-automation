import os

path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\cloud\markets_feed.py'
with open(path, 'rb') as f:
    data = f.read()

target = b"""            prev = meta.get("previousClose") or meta.get("chartPreviousClose") or price
            prev = float(prev) if prev else price
            chg_pct = round(((price - prev) / prev * 100), 2) if prev else 0.0""".replace(b'\n', b'\r\n')

replacement = b"""            prev = meta.get("previousClose") or meta.get("chartPreviousClose") or price
            prev = float(prev) if prev else price
            if cfg["type"] in ("forex", "commodity") and (abs(price - prev) < 1e-6 or prev == 0.0):
                chg_pct = None  # Show '\xe2\x80\x94' for flat/untraded previousClose == price per Claude review
            else:
                chg_pct = round(((price - prev) / prev * 100), 2) if prev else 0.0""".replace(b'\n', b'\r\n')

if target in data:
    data = data.replace(target, replacement, 1)
    with open(path, 'wb') as f:
        f.write(data)
    print("cloud/markets_feed.py updated successfully!")
else:
    print("Target not found in cloud/markets_feed.py")
