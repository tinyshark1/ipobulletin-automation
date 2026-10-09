"""Robust RSS feed fetcher for Indian financial publications and IPO trackers."""

import os
import re
import time
import urllib.request
from datetime import datetime
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import RSS_SOURCES

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False
    import xml.etree.ElementTree as ET

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# feedparser.parse(url) does its own network fetch with NO explicit timeout when given a
# bare URL, which can hang far longer than any of our other network calls if a single feed
# is slow or unresponsive -- and since every feed was fetched sequentially, one slow feed
# could stall the entire research phase. Fetch bytes ourselves with a hard timeout, then
# hand feedparser the bytes (pure parsing, no network) instead of letting it fetch.
FETCH_TIMEOUT = 12
MAX_WORKERS = 6


def _per_feed() -> int:
    """Items read per feed (20; recovery mode in run_pipeline.py raises it via RSS_ITEMS_PER_FEED)."""
    try:
        return max(1, int(os.getenv("RSS_ITEMS_PER_FEED") or 20))
    except ValueError:
        return 20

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
        current_time = time.time()
        current_year = datetime.now().year

        if HAS_FEEDPARSER:
            # Fetch with an explicit hard timeout ourselves (see FETCH_TIMEOUT note above),
            # then hand feedparser the raw bytes so it only ever does local parsing.
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
                raw_bytes = resp.read()
            feed = feedparser.parse(raw_bytes)
            for entry in feed.entries[:_per_feed()]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                pub_date = entry.get("published", "")
                summary = clean_html(entry.get("summary", entry.get("description", "")))

                # 1. Filter out stale items older than 48 hours (2 days)
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    entry_time = time.mktime(entry.published_parsed)
                    if (current_time - entry_time) > (48 * 3600):
                        continue

                # 2. Skip generic website landing pages or slogan banners
                t_lower = title.lower()
                if any(bad in t_lower for bad in ["upcoming ipo platform", "trusted upcoming ipo", "allotment status online - check", "check ipo bid"]):
                    continue

                # 3. Reject anachronistic past-year retrospectives (e.g. Year-Ender 2025 in 2026)
                combined_text = f"{title} {summary}".lower()
                if any(k in combined_text for k in ["year-ender", "year ender", "flashback 202", "roundup 202", "in 2025", "year 2025 in review"]):
                    if "2025" in combined_text and current_year >= 2026:
                        continue

                # 4. Guard against stale 'market holiday / closed today' reports
                if "closed today" in combined_text or "holiday today" in combined_text:
                    if hasattr(entry, "published_parsed") and entry.published_parsed:
                        entry_date = datetime.fromtimestamp(time.mktime(entry.published_parsed)).date()
                        if entry_date != datetime.now().date():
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
            from email.utils import parsedate_to_datetime
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as response:
                xml_data = response.read()

            root = ET.fromstring(xml_data)
            items = root.findall(".//item")
            for item in items[:_per_feed()]:
                title = item.findtext("title", "").strip()
                link = item.findtext("link", "").strip()
                description = clean_html(item.findtext("description", ""))
                pub_date = item.findtext("pubDate", "").strip()

                if pub_date:
                    try:
                        dt = parsedate_to_datetime(pub_date)
                        if (current_time - dt.timestamp()) > (48 * 3600):
                            continue
                    except Exception:
                        pass

                combined_text = f"{title} {description}".lower()
                if any(k in combined_text for k in ["year-ender", "year ender", "flashback 202", "roundup 202", "in 2025"]):
                    if "2025" in combined_text and current_year >= 2026:
                        continue

                if "closed today" in combined_text or "holiday today" in combined_text:
                    if pub_date:
                        try:
                            dt = parsedate_to_datetime(pub_date)
                            if dt.date() != datetime.now().date():
                                continue
                        except Exception:
                            continue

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
    """Fetches articles from all configured RSS sources concurrently.

    These 8 feeds are independent HTTP fetches to 8 different hosts -- there is no reason
    to wait for one to finish before starting the next. Running them concurrently (each
    still individually bounded by FETCH_TIMEOUT) turns a worst case of 8 x FETCH_TIMEOUT
    seconds run sequentially into roughly 1 x FETCH_TIMEOUT seconds total.
    """
    all_articles = []
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(RSS_SOURCES) or 1)) as pool:
        futures = {pool.submit(fetch_rss_feed, source): source for source in RSS_SOURCES}
        for future in as_completed(futures):
            source = futures[future]
            try:
                all_articles.extend(future.result())
            except Exception as e:
                print(f"[INFO] Skipping feed from {source.get('name', '?')}: {e}")
    return all_articles
