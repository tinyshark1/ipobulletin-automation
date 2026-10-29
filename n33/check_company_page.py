import urllib.request
import re

url = "https://ipobulletin.com/ipo/sfc-environmental-technologies-ipo/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
try:
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode("utf-8")
    print(f"Fetched {url} (Length: {len(html)} bytes)")
    print("glossary.css loaded:", "glossary.css" in html)
    print("glossary.js loaded:", "glossary.js" in html)
    print("IPOB_GLOSSARY_TERMS in html:", "IPOB_GLOSSARY_TERMS" in html)
    print("ipob-term in html:", "ipob-term" in html)
    print("Terms used on this page in html:", "Terms used on this page" in html)
    print("ipob-hub-glossary-chips in html:", "ipob-hub-glossary-chips" in html)
    print("SI chip in html:", ">SI<" in html or "> SI <" in html or "SI" in html)
    
    # Check lot calculator area
    lot_pos = html.find("calculator")
    if lot_pos != -1:
        print("Around calculator:\n", html[lot_pos-200:lot_pos+200])

except Exception as e:
    print("Error:", e)
