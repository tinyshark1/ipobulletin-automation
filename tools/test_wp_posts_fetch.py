import json
import time
import urllib.request
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from publisher.wp_client import get_auth_header

def test_fetch():
    url = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=10&page=1&status=publish&_fields=id,title,link,content,date"
    req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot", **get_auth_header()})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        elapsed = time.time() - t0
        print(f"[OK] Fetched {len(data)} posts in {elapsed:.2f}s")
        if data:
            p = data[0]
            print(f"Sample: #{p['id']} - {p['title']['rendered']}")
            print(f"Content length: {len(p['content']['rendered'])} chars")

if __name__ == "__main__":
    test_fetch()
