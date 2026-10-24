import sys
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header

TITLE_FIXES = {
    5549: "Paras Healthcare IPO: ₹1,450 Cr Issue Size, Dates & DRHP Details",
    5590: "ASBA Process: How Banks Block IPO Funds & Application Guide",
    5578: "Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics",
    5633: "Adani Power & Bajaj Holdings: Technical Momentum Drives Analyst Focus",
}

def main():
    headers = {
        **get_auth_header(),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    base = WP_URL.rstrip("/")
    for post_id, new_title in TITLE_FIXES.items():
        url = f"{base}/wp-json/wp/v2/posts/{post_id}"
        payload = json.dumps({"title": new_title}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                res = json.loads(r.read().decode())
                rendered = res.get("title", {}).get("rendered")
                print(f"[OK] Post {post_id} updated: {rendered}")
        except Exception as e:
            print(f"[ERROR] Updating post {post_id}: {e}")

if __name__ == "__main__":
    main()
