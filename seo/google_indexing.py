"""Google Indexing API Client for instant Googlebot crawling.

Uses the official Google Indexing API (v3) to notify Google whenever an article
is published or updated on ipobulletin.com, prompting Googlebot to crawl within minutes.

Reference: https://developers.google.com/search/apis/indexing-api/v3/quickstart
"""

import os
import json
import logging
import urllib.request
import urllib.error
from pathlib import Path
from typing import List, Dict, Any, Optional
from config import BASE_DIR, DATA_DIR

logger = logging.getLogger("GoogleIndexing")

INDEXING_ENDPOINT = "https://indexing.googleapis.com/v3/urlNotifications:publish"
SCOPES = ["https://www.googleapis.com/auth/indexing"]

def get_service_account_path() -> Optional[Path]:
    """Finds the Google Cloud Service Account JSON credentials file."""
    # 1. Check environment variable
    env_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if env_path and Path(env_path).is_file():
        return Path(env_path)

    # 2. Check standard project locations
    candidates = [
        DATA_DIR / "google_service_account.json",
        BASE_DIR / "google_service_account.json",
        BASE_DIR / "service_account.json",
        DATA_DIR / "service_account.json",
    ]
    for c in candidates:
        if c.is_file():
            return c

    return None

def get_access_token(service_account_file: Path) -> Optional[str]:
    """Generates an OAuth2 bearer token from the service account JSON."""
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request

        credentials = service_account.Credentials.from_service_account_file(
            str(service_account_file),
            scopes=SCOPES
        )
        credentials.refresh(Request())
        return credentials.token
    except Exception as e:
        logger.error(f"[Google Indexing] Failed to acquire OAuth2 token: {e}")
        return None

def submit_url_to_google(url: str, action_type: str = "URL_UPDATED") -> Dict[str, Any]:
    """
    Submits a single URL to Google Indexing API.
    Action type must be 'URL_UPDATED' or 'URL_DELETED'.
    """
    sa_path = get_service_account_path()
    if not sa_path:
        msg = "Google Service Account JSON not found (set GOOGLE_APPLICATION_CREDENTIALS or place in data/google_service_account.json)"
        print(f"[Google Indexing] [INFO] {msg}")
        return {"success": False, "configured": False, "error": msg}

    token = get_access_token(sa_path)
    if not token:
        return {"success": False, "configured": True, "error": "Could not authenticate with Google OAuth2"}

    payload = {
        "url": url,
        "type": action_type
    }
    json_data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        INDEXING_ENDPOINT,
        data=json_data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {token}",
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[Google Indexing] Successfully submitted URL to Googlebot: {url} (HTTP {resp.status})")
            return {"success": True, "status": resp.status, "response": data}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        print(f"[Google Indexing] [WARN] HTTP {e.code}: {err_body}")
        return {"success": False, "status": e.code, "error": err_body}
    except Exception as e:
        print(f"[Google Indexing] [ERROR] {e}")
        return {"success": False, "error": str(e)}

def submit_urls_to_google(urls: List[str]) -> Dict[str, Any]:
    """Batch submits multiple URLs to the Google Indexing API."""
    results = {"total": len(urls), "successful": 0, "failed": 0, "details": []}
    for u in urls:
        res = submit_url_to_google(u)
        if res.get("success"):
            results["successful"] += 1
        else:
            results["failed"] += 1
        results["details"].append({"url": u, "result": res})
    return results

if __name__ == "__main__":
    import sys
    test_url = sys.argv[1] if len(sys.argv) > 1 else "https://ipobulletin.com/"
    print(f"Testing Google Indexing API for: {test_url}")
    out = submit_url_to_google(test_url)
    print("Result:", json.dumps(out, indent=2))
