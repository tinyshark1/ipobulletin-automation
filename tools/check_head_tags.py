import requests
from bs4 import BeautifulSoup

for path in ["/", "/hd-fire-protect-ipo-gmp-subscription-day-2-review/"]:
    url = f"https://ipobulletin.com{path}"
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(resp.text, 'html.parser')
    head = soup.head
    if not head:
        print(f"No head in {path}")
        continue
    print(f"\n==================== {path} ====================")
    descs = head.find_all('meta', attrs={'name': 'description'})
    print(f"Meta descriptions ({len(descs)}):")
    for d in descs:
        print("  ", d)
    canons = head.find_all('link', attrs={'rel': 'canonical'})
    print(f"Canonicals ({len(canons)}):")
    for c in canons:
        print("  ", c)
    og_titles = head.find_all('meta', attrs={'property': 'og:title'})
    print(f"OG Titles ({len(og_titles)}):")
    for o in og_titles:
        print("  ", o)
