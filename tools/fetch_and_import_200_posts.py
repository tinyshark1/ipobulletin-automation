import sqlite3
import json
import sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import WP_URL
from publisher.wp_client import get_auth_header

db_path = ROOT / "scratch" / "wordpress" / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

def fetch_posts():
    headers = get_auth_header()
    all_posts = []
    for page in [1, 2]:
        print(f"Fetching page {page} (100 posts) from {WP_URL}...")
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}&context=edit"
        resp = requests.get(url, headers=headers, timeout=30)
        if resp.status_code != 200:
            # Fallback to public context if edit fails
            print(f"Edit context returned {resp.status_code}, falling back to view context...")
            url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}"
            resp = requests.get(url, headers=headers, timeout=30)
            resp.raise_for_status()
        data = resp.json()
        all_posts.extend(data)
        print(f"Fetched {len(data)} posts from page {page}.")
    return all_posts

def import_to_sqlite(posts):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Save a JSON cache for comparison
    cache_file = ROOT / "tools" / "live_200_posts_cache.json"
    simplified_posts = []
    for p in posts:
        pid = p.get("id")
        title = p.get("title", {}).get("rendered", "") if isinstance(p.get("title"), dict) else str(p.get("title"))
        content_raw = p.get("content", {}).get("raw", "") if isinstance(p.get("content"), dict) else ""
        content_rendered = p.get("content", {}).get("rendered", "") if isinstance(p.get("content"), dict) else str(p.get("content"))
        body_content = content_raw if content_raw else content_rendered
        slug = p.get("slug", f"post-{pid}")
        date_str = p.get("date", "2026-10-18 12:00:00")
        date_gmt = p.get("date_gmt", date_str)
        
        simplified_posts.append({
            "id": pid,
            "title": title,
            "content_rendered": content_rendered,
            "slug": slug,
        })
        
        # Upsert into wp_posts
        c.execute("""
            INSERT INTO wp_posts (
                ID, post_author, post_date, post_date_gmt, post_content, post_title,
                post_excerpt, post_status, comment_status, ping_status, post_password,
                post_name, to_ping, pinged, post_modified, post_modified_gmt,
                post_content_filtered, post_parent, guid, menu_order, post_type, post_mime_type, comment_count
            ) VALUES (?, 1, ?, ?, ?, ?, '', 'publish', 'open', 'open', '', ?, '', '', ?, ?, '', 0, ?, 0, 'post', '', 0)
            ON CONFLICT(ID) DO UPDATE SET
                post_content = excluded.post_content,
                post_title = excluded.post_title,
                post_name = excluded.post_name,
                post_status = 'publish',
                post_type = 'post',
                post_mime_type = ''
        """, (
            pid, date_str, date_gmt, body_content, title, slug, date_str, date_gmt, f"{WP_URL}/?p={pid}"
        ))
        
    conn.commit()
    conn.close()
    
    cache_file.write_text(json.dumps(simplified_posts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Successfully imported {len(posts)} posts into local SQLite and saved cache to {cache_file}.")

if __name__ == "__main__":
    posts = fetch_posts()
    import_to_sqlite(posts)
