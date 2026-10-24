import urllib.request
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

url = "https://ipobulletin.com/upcoming-ipos/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req).read().decode("utf-8")

matches = re.findall(r'<meta[^>]+description[^>]+>', html, re.I)
for m in matches:
    print(m)
