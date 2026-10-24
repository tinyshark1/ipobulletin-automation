import json
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    # Load ipo_data.json if available
    ipo_data_file = Path("data/ipo_data.json")
    if ipo_data_file.exists():
        with open(ipo_data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            print(f"Loaded ipo_data with {len(data)} items")
            for item in data[:10]:
                print("Sample:", item.get("slug"), item.get("name") or item.get("ipo_name"))

    # Check existing hub taxonomy terms via public REST API
    base_url = "https://ipobulletin.com/wp-json/wp/v2/ipos?per_page=100"
    try:
        req = urllib.request.Request(base_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            terms = json.loads(resp.read().decode("utf-8"))
            print(f"\nLive WP ipos terms count: {len(terms)}")
            for t in terms[:30]:
                print(f"  {t.get('id')}: {t.get('slug')} ({t.get('name')}) -> {t.get('link')}")
    except Exception as e:
        print(f"Error fetching live ipos terms: {e}")

if __name__ == "__main__":
    main()
