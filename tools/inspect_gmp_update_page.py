import urllib.request
import bs4
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request("https://ipobulletin.com/gmp-update/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=15) as resp:
    html = resp.read().decode("utf-8", errors="replace")
    soup = bs4.BeautifulSoup(html, "html.parser")
    print("Status:", resp.status)
    print("Title:", soup.title.string if soup.title else "No title")
    h1 = soup.find("h1")
    print("H1:", h1.get_text(strip=True) if h1 else "No H1")
    canon = soup.find("link", rel="canonical")
    print("Canonical:", canon["href"] if canon else "No canonical")
    body_classes = soup.body.get("class", []) if soup.body else []
    print("Body classes:", " ".join(body_classes[:10]))
