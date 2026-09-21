"""IndexNow Protocol Client for instant multi-engine indexing.

Supported engines via api.indexnow.org:
- Microsoft Bing
- Yahoo
- DuckDuckGo
- Ecosia
- Qwant
- Seznam.cz
- Naver
- Yandex (via IndexNow network sharing)
"""

import json
import logging
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from config import WP_URL

# Default IndexNow verification credentials for ipobulletin.com
DEFAULT_INDEXNOW_KEY = "8b214e03477da894176ae9ff4afc0556"
DEFAULT_KEY_LOCATION = "https://ipobulletin.com/8b214e03477da894176ae9ff4afc0556"
DEFAULT_HOST = "ipobulletin.com"

# Primary IndexNow distribution gateways across search networks
INDEXNOW_ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
    "https://search.seznam.cz/indexnow",
]

logger = logging.getLogger("IndexNowClient")

def submit_to_indexnow(
    urls: List[str],
    host: str = DEFAULT_HOST,
    key: str = DEFAULT_INDEXNOW_KEY,
    key_location: str = DEFAULT_KEY_LOCATION,
    batch_size: int = 200,
) -> Dict[str, Any]:
    """
    Submits a list of URLs to the IndexNow network.
    Automatically batches requests into chunks of up to batch_size URLs.
    
    Returns a dictionary summarizing submission success, HTTP response codes, and endpoints.
    """
    clean_urls = [u.strip() for u in urls if u and u.strip().startswith("http")]
    if not clean_urls:
        return {"success": False, "submitted_count": 0, "error": "No valid URLs provided"}

    results = {
        "success": True,
        "submitted_count": len(clean_urls),
        "batches": [],
        "errors": []
    }

    for i in range(0, len(clean_urls), batch_size):
        chunk = clean_urls[i : i + batch_size]
        payload = {
            "host": host,
            "key": key,
            "keyLocation": key_location,
            "urlList": chunk,
        }
        json_data = json.dumps(payload).encode("utf-8")

        chunk_status = {"chunk_index": i // batch_size + 1, "count": len(chunk), "endpoints": {}}

        for endpoint in INDEXNOW_ENDPOINTS:
            req = urllib.request.Request(
                endpoint,
                data=json_data,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    code = resp.status
                    chunk_status["endpoints"][endpoint] = {"status": code, "ok": code in (200, 202)}
                    logger.info(f"[IndexNow] {endpoint} returned HTTP {code} for {len(chunk)} URLs")
            except urllib.error.HTTPError as e:
                err_msg = e.read().decode("utf-8", errors="ignore")
                chunk_status["endpoints"][endpoint] = {"status": e.code, "error": err_msg, "ok": False}
                results["errors"].append(f"{endpoint} error {e.code}: {err_msg}")
                logger.warning(f"[IndexNow] {endpoint} failed: {e.code} - {err_msg}")
            except Exception as ex:
                chunk_status["endpoints"][endpoint] = {"status": 0, "error": str(ex), "ok": False}
                results["errors"].append(f"{endpoint} connection error: {str(ex)}")
                logger.warning(f"[IndexNow] {endpoint} connection error: {ex}")

        results["batches"].append(chunk_status)

    # Success if at least one endpoint accepted the batches
    any_success = any(
        ep_res.get("ok")
        for b in results["batches"]
        for ep_res in b.get("endpoints", {}).values()
    )
    results["success"] = any_success
    return results

def submit_post_url(post_url: str) -> Dict[str, Any]:
    """Instantly submits a single newly published post URL to IndexNow."""
    if not post_url:
        return {"success": False, "error": "Empty URL"}
    print(f"[IndexNow] Pinging search engine network for URL: {post_url}")
    return submit_to_indexnow([post_url])

if __name__ == "__main__":
    import sys
    test_url = sys.argv[1] if len(sys.argv) > 1 else "https://ipobulletin.com/"
    print(f"Testing IndexNow submission for: {test_url}")
    res = submit_post_url(test_url)
    print("Result:", json.dumps(res, indent=2))
