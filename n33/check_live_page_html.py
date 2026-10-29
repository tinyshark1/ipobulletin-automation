import urllib.request
import re

url = "https://ipobulletin.com/2026/10/johnsoncab-electricals-ipo-issue-size.html"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
try:
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode("utf-8")
    print(f"Fetched {url} (Length: {len(html)} bytes)")
    print("glossary.css loaded:", "glossary.css" in html)
    print("glossary.js loaded:", "glossary.js" in html)
    print("IPOB_GLOSSARY_TERMS in html:", "IPOB_GLOSSARY_TERMS" in html)
    print("ipob-term class in html:", "ipob-term" in html)
    print("ipob-glossary-card in html:", "ipob-glossary-card" in html)
    
    # Find all /glossary/ links in HTML
    glossary_links = re.findall(r'<a[^>]*href=["\'][^"\']*\/glossary\/[^"\']*["\'][^>]*>.*?<\/a>', html, re.DOTALL)
    print(f"Total /glossary/ links: {len(glossary_links)}")
    for l in glossary_links[:5]:
        print("  ", l)
        
    # Check if there are script tags
    scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', html)
    glossary_scripts = [s for s in scripts if "glossary" in s]
    print(f"Glossary script tags found: {glossary_scripts}")

except Exception as e:
    print("Error:", e)
