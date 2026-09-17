"""Search Engine & WebSub Syndication Pinger.

Notifies Google WebSub hubs, RSS syndicators, and ping endpoints when new
articles or sitemap changes occur on ipobulletin.com.
"""

import urllib.request
import urllib.parse
import urllib.error
import logging
from typing import Dict, Any, List

logger = logging.getLogger("SearchEnginePinger")

# WebSub / PubSubHubbub hubs for instant RSS feed distribution (Google & Feedly)
WEBSUB_HUBS = [
    "https://pubsubhubbub.appspot.com/",
    "https://pubsubhubbub.superfeedr.com/",
]

# Primary feeds and sitemaps
RSS_FEED_URL = "https://ipobulletin.com/feed/"
SITEMAP_URL = "https://ipobulletin.com/sitemap.xml"

def ping_websub_hubs(feed_url: str = RSS_FEED_URL) -> Dict[str, Any]:
    """
    Pings WebSub (PubSubHubbub) hubs to notify Google and RSS aggregators
    of fresh content in the feed immediately upon publishing.
    """
    results = {}
    data = urllib.parse.urlencode({
        "hub.mode": "publish",
        "hub.url": feed_url,
    }).encode("utf-8")

    for hub in WEBSUB_HUBS:
        req = urllib.request.Request(
            hub,
            data=data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "IPOBulletin-WebSub-Publisher/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = resp.status
                results[hub] = {"status": code, "ok": code in (200, 204)}
                print(f"[WebSub] Pinged {hub} -> HTTP {code}")
        except urllib.error.HTTPError as e:
            results[hub] = {"status": e.code, "ok": False, "error": str(e)}
            print(f"[WebSub] Failed {hub} -> HTTP {e.code}")
        except Exception as e:
            results[hub] = {"status": 0, "ok": False, "error": str(e)}
            print(f"[WebSub] Error {hub} -> {e}")

    return results

def ping_search_engines(sitemap_url: str = SITEMAP_URL, feed_url: str = RSS_FEED_URL) -> Dict[str, Any]:
    """
    Coordinates multi-channel pings across WebSub and aggregator endpoints.
    """
    websub_res = ping_websub_hubs(feed_url)
    return {
        "websub": websub_res,
        "sitemap_url": sitemap_url,
        "feed_url": feed_url,
    }

if __name__ == "__main__":
    print("Testing Search Engine & WebSub Pinger...")
    res = ping_search_engines()
    print("Results:", res)
