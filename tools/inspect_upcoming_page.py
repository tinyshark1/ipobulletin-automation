import requests
from bs4 import BeautifulSoup
import re

url = "https://ipobulletin.com/upcoming-ipos/"
resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
print(f"Status: {resp.status_code}")
soup = BeautifulSoup(resp.text, 'html.parser')

print("Title:", soup.title.string if soup.title else None)

# Check classes and content
watch_empty = soup.find_all(class_=re.compile("watch-empty"))
print("watch-empty elements found:", len(watch_empty))
for elem in watch_empty:
    print("watch-empty text:", elem.get_text(strip=True), "parent class:", elem.parent.get('class'))

# Check main content area
main = soup.find('main') or soup.find(id='content') or soup.find('article')
if main:
    print("\nMain snippet:")
    print(main.prettify()[:1500])
else:
    print("No main/content/article found, body snippet:")
    print(soup.body.prettify()[:1500] if soup.body else "No body")
