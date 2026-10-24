import requests
from bs4 import BeautifulSoup

resp = requests.get("https://ipobulletin.com/", headers={"User-Agent": "Mozilla/5.0"})
soup = BeautifulSoup(resp.text, 'html.parser')
for i, tag in enumerate(soup.head.find_all(['meta', 'title', 'link', 'script'])):
    s = str(tag)
    if 'description' in s.lower() or 'og:' in s.lower() or 'canonical' in s.lower() or 'title' in s.lower():
        print(f"[{i}] {s[:120]}")
