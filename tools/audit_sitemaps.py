import urllib.request
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="replace")

def main():
    print("--- ROBOTS.TXT ---")
    try:
        txt = fetch("https://ipobulletin.com/robots.txt")
        print(txt)
    except Exception as e:
        print(f"Error fetching robots.txt: {e}")

    print("\n--- SITEMAP INDEX ---")
    try:
        xml = fetch("https://ipobulletin.com/sitemap_index.xml")
        raw_sitemaps = re.findall(r"<loc>(.*?)</loc>", xml)
        sitemaps = [re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s).strip() for s in raw_sitemaps]
        print(f"Found {len(sitemaps)} sitemaps in index:")
        for s in sitemaps:
            print(f"  {s}")
            # Check if any sitemap contains /feed/ or /page/
            if any(k in s for k in ("category", "author", "feed", "page-sitemap")):
                print(f"    [CHECKING] {s}...")
                s_xml = fetch(s)
                raw_urls = re.findall(r"<loc>(.*?)</loc>", s_xml)
                urls = [re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", u).strip() for u in raw_urls]
                bad = [u for u in urls if "/feed" in u or "/page/" in u]
                print(f"    Total URLs in {s}: {len(urls)}, with /feed/ or /page/: {len(bad)}")
                if bad:
                    for b in bad[:5]:
                        print(f"      BAD: {b}")
    except Exception as e:
        print(f"Error fetching sitemap: {e}")

if __name__ == "__main__":
    main()
