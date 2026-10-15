"""Revert the three misleading 'Share Price' titles on WordPress and in data/published.db."""
import os
import sqlite3
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

REVERSIONS = {
    5488: "SBI Research: LTCG Tax Removal Proposed to Attract Foreign Equity",
    5456: "Warren Buffett: Millionaire at 32 – His Youth Wealth-Building Advice",
    5435: "MOFSL's Telecom Outlook: What Jio's Offering Means for RIL, Airtel"
}

def revert_wp():
    for pid, new_title in REVERSIONS.items():
        url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
        payload = {"title": new_title}
        resp = requests.post(url, json=payload, auth=auth)
        if resp.status_code == 200:
            data = resp.json()
            print(f"[WP SUCCESS] Post {pid} title updated to: {data.get('title', {}).get('raw') or data.get('title', {}).get('rendered')}")
        else:
            print(f"[WP ERROR] Post {pid} failed: {resp.status_code} - {resp.text[:100]}")

def revert_db():
    db_path = "data/published.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        for pid, new_title in REVERSIONS.items():
            conn.execute("UPDATE published_articles SET title = ? WHERE wp_post_id = ?", (new_title, pid))
            print(f"[DB SUCCESS] Updated wp_post_id {pid} in published_articles")
        conn.commit()
        conn.close()

if __name__ == "__main__":
    revert_wp()
    revert_db()
