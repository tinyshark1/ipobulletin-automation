import urllib.request
import re

url = "https://ipobulletin.com/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode("utf-8", "replace")
        
        # Check active theme
        themes = re.findall(r'themes/([^/]+)/style\.css\?ver=([^"\'&]+)', html)
        print("Active Theme on Live:", themes)
        
        # Check accounts plugin
        accounts = re.findall(r'ipob-accounts[^\"]*ver=([^\"\'&]+)', html)
        print("Accounts plugin on Live:", accounts)
        
        # Check hubs plugin
        hubs = re.findall(r'ipob-hubs[^\"]*ver=([^\"\'&]+)', html)
        print("Hubs plugin on Live:", hubs)
        
        # Check localized settings
        acc_settings = re.findall(r'ipobAccountsSettings\s*=\s*(\{.*?\});', html)
        print("ipobAccountsSettings:", acc_settings[:1])

        # Check ticker clock
        clock = re.findall(r'id="ipob-ticker-clock"[^>]*>(.*?)</span>', html, re.DOTALL)
        print("Ticker clock element on Live:", clock[:1])
except Exception as e:
    print("Error:", e)
