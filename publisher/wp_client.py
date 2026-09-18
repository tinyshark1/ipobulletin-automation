"""WordPress REST API Client for publishing articles and media."""

import base64
import json
import threading
import time
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Dict, Any, Optional, List
from config import WP_URL, WP_USER, WP_APP_PASSWORD, PUBLISH_STATUS

# Per-process cache: category name -> WordPress category ID. Every publish_post() call was
# re-resolving the category via a live WordPress search (and potentially a create) even when
# the same category (e.g. "Market Analysis") was just resolved for the previous post in this
# same run -- pure wasted round-trips on the hot path to hitting 3 posts/30min.
_CATEGORY_ID_CACHE: Dict[str, int] = {}

# Background SEO-ping threads spawned by publish_post() (see below). Daemon threads are
# killed abruptly when the process exits, so if the run finishes and exits right after the
# last publish_post() call, a still-in-flight ping could be cut off before it completes.
# wait_for_pending_notifications() gives them one bounded grace period at the very end of a
# run to finish, without blocking anything on the per-post critical path.
_PENDING_NOTIFICATION_THREADS: List[threading.Thread] = []

def wait_for_pending_notifications(timeout: float = 20.0) -> None:
    """Waits up to `timeout` seconds total for any background SEO-ping threads to finish.

    Call this once, after all posts in a run have been published, right before the process
    would otherwise exit -- not between posts (that would defeat the point of backgrounding
    them). Never raises; a ping that doesn't finish in time is simply left to be killed with
    the process, same as before this existed, just far less often.
    """
    deadline = time.monotonic() + max(0.0, timeout)
    for t in list(_PENDING_NOTIFICATION_THREADS):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        t.join(timeout=remaining)

def get_auth_header() -> Dict[str, str]:
    """Generates the HTTP Basic Authentication header."""
    clean_pass = WP_APP_PASSWORD.replace(" ", "")
    token = f"{WP_USER}:{clean_pass}"
    encoded = base64.b64encode(token.encode("utf-8")).decode("utf-8")
    return {
        "Authorization": f"Basic {encoded}",
        "User-Agent": "IPOBulletin-Automation/1.0",
    }

def test_connection() -> Dict[str, Any]:
    """Tests connection to the WordPress REST API."""
    url = f"{WP_URL}/wp-json/wp/v2/users/me"
    headers = get_auth_header()
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
            return {"success": True, "user": data.get("name"), "id": data.get("id")}
    except Exception as e:
        return {"success": False, "error": str(e)}

def upload_media_asset(image_path: Path, alt_text: str = "") -> Optional[Dict[str, Any]]:
    """Uploads an image (PNG or JPG) to WordPress Media Library and returns metadata with source URL."""
    if not image_path or not image_path.exists():
        return None

    filename = image_path.name
    url = f"{WP_URL}/wp-json/wp/v2/media"
    content_type = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
    headers = get_auth_header()
    headers.update({
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": content_type,
    })

    try:
        with open(image_path, "rb") as f:
            image_data = f.read()

        req = urllib.request.Request(url, data=image_data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as response:
            media_obj = json.loads(response.read().decode("utf-8"))
            return {
                "id": media_obj.get("id"),
                "url": media_obj.get("source_url"),
                "title": media_obj.get("title", {}).get("rendered", "")
            }
    except Exception as e:
        print(f"[WARN] Failed to upload media asset ({filename}): {e}")
        return None

def upload_featured_image(image_path: Path, alt_text: str = "") -> Optional[int]:
    """Uploads an image to the WordPress Media Library and returns the attachment ID."""
    res = upload_media_asset(image_path, alt_text=alt_text)
    return res.get("id") if res else None

import html

def get_or_create_category(name: str) -> Optional[int]:
    """Finds an existing category or creates a new one in WordPress.

    Cached per-process for the run's lifetime -- see _CATEGORY_ID_CACHE above.
    """
    cache_key = name.strip().lower()
    if cache_key in _CATEGORY_ID_CACHE:
        return _CATEGORY_ID_CACHE[cache_key]

    headers = get_auth_header()
    # Search existing
    encoded_name = urllib.parse.quote(name)
    search_url = f"{WP_URL}/wp-json/wp/v2/categories?search={encoded_name}"
    try:
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as response:
            cats = json.loads(response.read().decode("utf-8"))
            for cat in cats:
                cat_name = html.unescape(cat.get("name", "")).strip().lower()
                if cat_name == name.strip().lower():
                    cat_id = cat.get("id")
                    if cat_id:
                        _CATEGORY_ID_CACHE[cache_key] = cat_id
                    return cat_id

        # Create if not found
        create_url = f"{WP_URL}/wp-json/wp/v2/categories"
        payload = json.dumps({"name": name}).encode("utf-8")
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(create_url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                new_cat = json.loads(response.read().decode("utf-8"))
                cat_id = new_cat.get("id")
                if cat_id:
                    _CATEGORY_ID_CACHE[cache_key] = cat_id
                return cat_id
        except urllib.error.HTTPError as he:
            err_data = json.loads(he.read().decode("utf-8"))
            if err_data.get("code") == "term_exists":
                cat_id = err_data.get("data", {}).get("term_id")
                if cat_id:
                    _CATEGORY_ID_CACHE[cache_key] = cat_id
                return cat_id
            raise he
    except Exception as e:
        print(f"[WARN] Error in get_or_create_category for '{name}': {e}")
        return None

def publish_post(
    title: str,
    content_html: str,
    category_name: str,
    tags: List[str],
    excerpt: str = "",
    featured_media_id: Optional[int] = None,
    status: str = PUBLISH_STATUS,
) -> Optional[Dict[str, Any]]:
    """Creates a new post on ipobulletin.com via WordPress REST API."""
    url = f"{WP_URL}/wp-json/wp/v2/posts"
    headers = get_auth_header()
    headers["Content-Type"] = "application/json"

    # Category ID
    category_id = get_or_create_category(category_name)
    categories = [category_id] if category_id else []

    payload: Dict[str, Any] = {
        "title": title,
        "content": content_html,
        "status": status,
        "excerpt": excerpt,
    }

    if categories:
        payload["categories"] = categories

    if featured_media_id:
        payload["featured_media"] = featured_media_id

    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
            post_link = result.get("link")
            post_id = result.get("id")

            # Instant Search Engine Notification (Google, IndexNow & WebSub)
            #
            # These three pings can take up to ~70-90s combined in the worst case (2 IndexNow
            # endpoints + 2 WebSub hubs + Google Indexing OAuth, each with its own timeout),
            # and none of them affect whether the post is actually live on WordPress -- they
            # only affect how fast search engines find out. Blocking publish_post()'s return
            # on them was spending part of the 3-posts/30-min budget on a pure side effect.
            # Fire them in a background daemon thread instead: the post is already live by
            # the time this function returns, and a slow or failing ping here no longer
            # delays or risks the next post in the run.
            if post_link and status == "publish":
                def _notify_search_engines(url: str):
                    try:
                        from seo.google_indexing import submit_url_to_google
                        submit_url_to_google(url)
                    except Exception as g_err:
                        print(f"[WARN] Google Indexing API note: {g_err}")
                    try:
                        from seo.indexnow_client import submit_post_url
                        submit_post_url(url)
                    except Exception as in_err:
                        print(f"[WARN] Failed IndexNow submission for {url}: {in_err}")
                    try:
                        from seo.search_engine_pinger import ping_websub_hubs
                        ping_websub_hubs()
                    except Exception as ws_err:
                        print(f"[WARN] Failed WebSub hub ping: {ws_err}")

                _t = threading.Thread(
                    target=_notify_search_engines, args=(post_link,),
                    daemon=True, name=f"seo-ping-{post_id}"
                )
                _t.start()
                _PENDING_NOTIFICATION_THREADS.append(_t)

            return {
                "id": post_id,
                "link": post_link,
                "status": result.get("status"),
                "title": result.get("title", {}).get("rendered"),
            }
    except Exception as e:
        print(f"[ERROR] Failed to publish post: {e}")
        return None

