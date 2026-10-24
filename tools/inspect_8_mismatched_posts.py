import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

post_ids = [5956, 5954, 5950, 5851, 5826, 5714, 5670, 5669]

print("Inspecting 8 live posts with wrong images:\n")
for pid in post_ids:
    url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{pid}?_embed=1"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8-sig"))
            title = data.get("title", {}).get("rendered", "")
            categories = data.get("categories", [])
            media = data.get("_embedded", {}).get("wp:featuredmedia", [])
            media_src = media[0].get("source_url", "NONE") if media else "NONE"
            media_id = data.get("featured_media", 0)
            slug = data.get("slug", "")
            print(f"ID {pid}: {title}")
            print(f"   Slug: {slug}")
            print(f"   Featured Media ID: {media_id} -> {media_src}")
            print(f"   Category IDs: {categories}\n")
    except Exception as e:
        print(f"ID {pid} Error: {e}\n")
