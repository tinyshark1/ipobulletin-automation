import requests
import sys
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf-8')

resp = requests.get("https://ipobulletin.com/", headers={"User-Agent": "Mozilla/5.0"})
soup = BeautifulSoup(resp.text, 'html.parser')

panels = soup.find_all(class_='ipo-tab-panel') or [p for p in soup.find_all('div') if p.get('id', '').startswith('ipo-tab-panel')]
print("Panels count:", len(panels))
for p in panels:
    pid = p.get('id', '')
    rows = p.find_all('tr')
    print(f"\n--- Panel: {pid} (rows: {len(rows)}) ---")
    for r in rows[:6]:
        print("  ", [c.get_text(strip=True) for c in r.find_all(['th', 'td'])])
    if not rows:
        print("  Content snippet:", p.get_text(strip=True)[:200])
