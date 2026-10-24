import urllib.request
from bs4 import BeautifulSoup

req = urllib.request.Request('https://ipobulletin.com/', headers={'User-Agent': 'Mozilla/5.0'})
resp = urllib.request.urlopen(req)
html = resp.read().decode('utf-8-sig')

soup = BeautifulSoup(html, 'html.parser')
cards = soup.find_all('article')
print(f'Total article elements: {len(cards)}')

for idx, c in enumerate(cards):
    classes = c.get('class', [])
    cid = c.get('id', '')
    title_el = c.find(['h1', 'h2', 'h3', 'h4'])
    title = title_el.text.strip().encode('ascii', errors='backslashreplace').decode('ascii') if title_el else 'NO_TITLE'
    img = c.find('img')
    img_src = img.get('src') if img else 'NONE'
    bg = c.find(class_=lambda x: x and 'thumb' in x)
    bg_style = bg.get('style') if bg else ''
    print(f"[{idx+1}] ID: {cid:12} Class: {' '.join(classes[:3]):25} | Title: {title[:40]:40} | Img: {img_src} | BG: {bg_style}")
