import urllib.request
import json

def check(name):
    url = f"https://ipobulletin.com/wp-json/wp/v2/ipos?search={name}"
    req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            terms = json.loads(resp.read().decode())
            print(f"=== Search: {name} ===")
            for t in terms:
                print(f"ID: {t['id']}, Slug: {t['slug']}, Name: {t['name']}, Link: {t['link']}")
    except Exception as e:
        print(f"Error {name}: {e}")

if __name__ == "__main__":
    check("tata")
    check("ather")
