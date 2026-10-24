import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import urllib.request
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {"Accept": "application/json", **get_auth_header()}

def get_terms(tax_rest):
    out = []
    page = 1
    while True:
        url = f"{base}/wp-json/wp/v2/{tax_rest}?per_page=100&page={page}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                batch = json.loads(r.read().decode("utf-8"))
                if not batch:
                    break
                out.extend(batch)
                page += 1
        except Exception:
            break
    return out

ipos = get_terms("ipos")
stocks = get_terms("stocks")
indices = get_terms("indices")

print(f"Total ipos terms in WP: {len(ipos)}")
print(f"Total stocks terms in WP: {len(stocks)}")
print(f"Total indices terms in WP: {len(indices)}")

# Check terms with count > 0
ipos_with_posts = [t for t in ipos if t["count"] > 0]
stocks_with_posts = [t for t in stocks if t["count"] > 0]
indices_with_posts = [t for t in indices if t["count"] > 0]

print(f"\nIPOs with count > 0: {len(ipos_with_posts)}")
for t in sorted(ipos_with_posts, key=lambda x: -x["count"])[:15]:
    print(f"  #{t['id']} {t['name']} (/{t['slug']}/): {t['count']} posts")

print(f"\nStocks with count > 0: {len(stocks_with_posts)}")
for t in sorted(stocks_with_posts, key=lambda x: -x["count"])[:10]:
    print(f"  #{t['id']} {t['name']} (/{t['slug']}/): {t['count']} posts")

print(f"\nIndices with count > 0: {len(indices_with_posts)}")
for t in sorted(indices_with_posts, key=lambda x: -x["count"])[:10]:
    print(f"  #{t['id']} {t['name']} (/{t['slug']}/): {t['count']} posts")
