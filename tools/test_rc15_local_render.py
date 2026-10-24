import urllib.request
import re

url = "http://127.0.0.1:8888/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})

try:
    with urllib.request.urlopen(req, timeout=35) as resp:
        html = resp.read().decode("utf-8")
        print(f"HTTP Status: {resp.status}")

        # Check ticker items
        ticker_items = ["NIFTY 50", "BANK NIFTY", "SENSEX", "INDIA VIX", "GOLD", "CRUDE", "USD / INR"]
        for item in ticker_items:
            found = item in html
            print(f"Ticker item '{item}': {'FOUND' if found else 'MISSING'}")

        # Check footer columns
        footer_titles = ["Primary Markets", "Research & Data", "Editorial & Trust", "Legal & Compliance"]
        for title in footer_titles:
            found = title in html
            print(f"Footer column '{title}': {'FOUND' if found else 'MISSING'}")

        # Check footer brand col
        print(f"Footer brand col: {'FOUND' if 'footer-brand-col' in html else 'MISSING'}")

        # Check SEBI compliance box
        print(f"SEBI compliance box: {'FOUND' if 'SEBI Compliance' in html else 'MISSING'}")

except Exception as e:
    print(f"ERROR: {e}")
