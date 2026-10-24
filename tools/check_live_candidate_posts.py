import json
import urllib.request
import urllib.error
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

post_ids = [752, 4753, 4862, 363, 884, 3232, 4758, 554, 1410, 3756]

print("=== Checking Post IDs on Live WordPress ===")
for pid in post_ids:
    url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{pid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            link = data.get("link", "")
            status = data.get("status", "")
            title = data.get("title", {}).get("rendered", "")
            
            # Now verify link with HEAD request
            hreq = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
            try:
                with urllib.request.urlopen(hreq, timeout=10) as hresp:
                    print(f"ID {pid} ({status}): {link} -> HTTP {hresp.status}")
            except urllib.error.HTTPError as he:
                print(f"ID {pid} ({status}): {link} -> HTTP {he.code}")
    except urllib.error.HTTPError as e:
        print(f"ID {pid}: REST API HTTP {e.code}")
    except Exception as ex:
        print(f"ID {pid}: {ex}")
