"""Robust RSS feed fetcher for Indian financial publications and IPO trackers."""

import re
from typing import List, Dict
from config import RSS_SOURCES

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False
    import xml.etree.ElementTree as ET
    import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def clean_html(raw_html: str) -> str:
    """Removes HTML tags and cleans up whitespace."""
    if not raw_html:
        return ""
    cleanr = re.compile("<.*?>")
    cleantext = re.sub(cleanr, "", raw_html)
    return " ".join(cleantext.split())

def fetch_rss_feed(source: Dict[str, str]) -> List[Dict[str, str]]:
    """Fetches and parses an RSS feed using feedparser (or ElementTree fallback)."""
    articles = []
    url = source["url"]
    name = source["name"]
    category_hint = source.get("category_hint", "ipo_news")

    try:
        if HAS_FEEDPARSER:
            feed = feedparser.parse(url, request_headers=HEADERS)
            for entry in feed.entries[:15]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                pub_date = entry.get("published", "")
                summary = clean_html(entry.get("summary", entry.get("description", "")))
                # Filter out stale items older than 5 days
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    import time
                    entry_time = time.mktime(entry.published_parsed)
                    if (time.time() - entry_time) > (5 * 86400):
                        continue

                # Skip generic website landing pages or slogan banners
                t_lower = title.lower()
                if any(bad in t_lower for bad in ["upcoming ipo platform", "trusted upcoming ipo", "allotment status online - check", "check ipo bid"]):
                    continue

                if title and link:
                    articles.append({
                        "source": name,
                        "title": title,
                        "url": link,
                        "summary": summary,
                        "pub_date": pub_date,
                        "category_hint": category_hint,
                    })
        else:
            import xml.etree.ElementTree as ET
            import urllib.request
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as response:
                xml_data = response.read()

            root = ET.fromstring(xml_data)
            items = root.findall(".//item")
            for item in items[:15]:
                title = item.findtext("title", "").strip()
                link = item.findtext("link", "").strip()
                description = clean_html(item.findtext("description", ""))
                pub_date = item.findtext("pubDate", "").strip()

                if title and link:
                    articles.append({
                        "source": name,
                        "title": title,
                        "url": link,
                        "summary": description,
                        "pub_date": pub_date,
                        "category_hint": category_hint,
                    })
    except Exception as e:
        print(f"[INFO] Skipping feed from {name}: {e}")

    return articles

def get_all_rss_articles() -> List[Dict[str, str]]:
    """Fetches articles from all configured RSS sources."""
    all_articles = []
    for source in RSS_SOURCES:
        items = fetch_rss_feed(source)
        all_articles.extend(items)
    return all_articles
