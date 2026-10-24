import json
import urllib.request
import sys
import bs4

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def get_post(pid):
    url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{pid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    for pid in [5136, 5101, 5083]:
        p = get_post(pid)
        title = p.get("title", {}).get("rendered", "")
        content = p.get("content", {}).get("rendered", "")
        soup = bs4.BeautifulSoup(content, "html.parser")
        print(f"\n==================== Post #{pid}: {title} ====================")
        print(f"URL: {p.get('link')}")
        print(f"Date: {p.get('date')}")
        for p_tag in soup.find_all(["p", "h2", "h3", "li"]):
            txt = p_tag.get_text().strip()
            if txt:
                print(f"[{p_tag.name}] {txt}")

if __name__ == "__main__":
    main()
