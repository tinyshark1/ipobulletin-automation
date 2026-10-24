import json
import urllib.request
import sys
import bs4

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def get_post(pid):
    url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{pid}?_fields=id,title,link,content,date"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    for pid in [5136, 5101, 5083]:
        p = get_post(pid)
        title = p.get("title", {}).get("rendered", "")
        content = p.get("content", {}).get("rendered", "")
        soup = bs4.BeautifulSoup(content, "html.parser")
        text = soup.get_text()
        print(f"\n==================== Post #{pid}: {title} ====================")
        print(f"URL: {p.get('link')}")
        print(f"Date: {p.get('date')}")
        print(f"Snippet:\n{text[:600]}")

if __name__ == "__main__":
    main()
