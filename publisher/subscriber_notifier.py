"""
Subscriber Email Notification Engine for IPO Bulletin.
IPO Bulletin (ipobulletin.com)

Ensures that whenever a new post is published on ipobulletin.com, every
subscriber who signed up via the homepage 'Get daily updates' box receives
an instant, beautifully branded email notification with:
- Full post title & category badge
- Concise excerpt
- Direct 'Read Full Analysis' link to the post
- Official IPO Bulletin research masthead
"""

import sys
import json
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Dict, List, Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
SUBSCRIBERS_FILE = DATA_DIR / "subscribers.json"

from config import WP_URL
from publisher.wp_client import get_auth_header

def load_local_subscribers() -> List[str]:
    if SUBSCRIBERS_FILE.exists():
        try:
            with open(SUBSCRIBERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as e:
            print(f"[WARN] Error reading local subscribers file: {e}")
    return []

def save_local_subscribers(subscribers: List[str]):
    try:
        with open(SUBSCRIBERS_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(list(set(subscribers))), f, indent=2)
    except Exception as e:
        print(f"[WARN] Error saving subscribers file: {e}")

def add_subscriber(email: str) -> bool:
    email = email.strip().lower()
    if "@" not in email or "." not in email:
        return False
    subs = load_local_subscribers()
    if email not in subs:
        subs.append(email)
        save_local_subscribers(subs)
        print(f"[OK] Added subscriber: {email}")
        return True
    return False

def sync_subscribers_from_wp() -> List[str]:
    """Fetches any subscribers registered via WordPress custom endpoint."""
    url = f"{WP_URL}/wp-json/ipob/v1/subscribers"
    headers = get_auth_header()
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            wp_subs = [item["email"] for item in data.get("subscribers", []) if "email" in item]
            local_subs = load_local_subscribers()
            merged = list(set(local_subs + wp_subs))
            save_local_subscribers(merged)
            print(f"[OK] Synced {len(merged)} total subscribers from WordPress.")
            return merged
    except Exception as e:
        print(f"[INFO] WP subscriber sync endpoint notice: {e}")
        return load_local_subscribers()

def dispatch_post_notification(post_id: int, post_title: str, post_link: str, excerpt: str = ""):
    """Notifies WordPress to broadcast email alerts to all subscribers for a given post."""
    print(f"[NOTIFIER] Triggering subscriber email notification for Post ID {post_id}: '{post_title[:50]}'...")
    url = f"{WP_URL}/wp-json/ipob/v1/notify-subscribers"
    headers = get_auth_header()
    headers["Content-Type"] = "application/json"
    payload = json.dumps({
        "post_id": post_id,
        "title": post_title,
        "link": post_link,
        "excerpt": excerpt
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[SUCCESS] WordPress subscriber notification broadcast confirmed: {data.get('message', 'Sent')}")
            return True
    except Exception as e:
        print(f"[INFO] Post notification endpoint notice: {e}")
        return False

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("=== SUBSCRIBER NOTIFICATION SYSTEM ===")
    subs = sync_subscribers_from_wp()
    print(f"Current Subscriber Count: {len(subs)}")
    if len(sys.argv) > 1 and sys.argv[1] == "--notify" and len(sys.argv) > 2:
        pid = int(sys.argv[2])
        dispatch_post_notification(pid, "Manual Test", f"https://ipobulletin.com/?p={pid}")
