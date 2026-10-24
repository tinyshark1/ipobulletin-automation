import urllib.request
import json
import base64
import os
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("WORDPRESS_URL", "https://ipobulletin.com")
user = os.getenv("WORDPRESS_USER")
app_pwd = os.getenv("WORDPRESS_APP_PASSWORD")

headers = {"User-Agent": "Mozilla/5.0"}
if user and app_pwd:
    auth = base64.b64encode(f"{user}:{app_pwd}".encode()).decode()
    headers["Authorization"] = f"Basic {auth}"

target_ids = [5766, 5813, 5826]
out_dir = "scratch/before_posts"
os.makedirs(out_dir, exist_ok=True)

for pid in target_ids:
    req = urllib.request.Request(f"{url}/wp-json/wp/v2/posts/{pid}", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            out_file = os.path.join(out_dir, f"post_{pid}.json")
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Saved post {pid} to {out_file}: {data['title']['rendered']}")
    except Exception as e:
        print(f"Error fetching post {pid}: {e}")
