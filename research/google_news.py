"""Google News RSS fetcher for trending IPO topics and market updates."""

import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import re
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import List, Dict
from config import GOOGLE_NEWS_QUERIES

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    cleanr = re.compile("<.*?>")
    cleantext = re.sub(cleanr, "", raw_html)
    return " ".join(cleantext.split())

def search_google_news(query: str, max_results: int = 10) -> List[Dict[str, str]]:
    """Searches Google News via its public RSS feed."""
    articles = []
    encoded_query = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as response:
            xml_data = response.read()

        root = ET.fromstring(xml_data)
        items = root.findall(".//item")
        
        current_year = datetime.now().year
        current_time = time.time()

        for item in items:
            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            description = clean_html(item.findtext("description", ""))
            pub_date = item.findtext("pubDate", "").strip()
            source_el = item.find("source")
            source_name = source_el.text if source_el is not None and source_el.text else "Google News"

            # Parse publisher out of title if present (Format: 'Title - Publisher')
            clean_title = title
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                clean_title = parts[0].strip()
                if source_name == "Google News":
                    source_name = parts[1].strip()

            # 1. Reject anachronistic & retrospective past-year topics (e.g. Year-Ender 2025 in 2026)
            combined_text = f"{clean_title} {description}".lower()
            if any(k in combined_text for k in ["year-ender", "year ender", "flashback 202", "roundup 202", "in 2025", "year 2025 in review"]):
                if "2025" in combined_text and current_year >= 2026:
                    continue

            # 2. Enforce strict 48-hour recency on Google News publication date
            if pub_date:
                try:
                    dt = parsedate_to_datetime(pub_date)
                    if (current_time - dt.timestamp()) > (48 * 3600):
                        continue
                except Exception:
                    pass

            # 3. Guard against stale 'market holiday / closed today' reports
            if "closed today" in combined_text or "holiday today" in combined_text:
                if pub_date:
                    try:
                        dt = parsedate_to_datetime(pub_date)
                        if dt.date() != datetime.now().date():
                            continue
                    except Exception:
                        continue

            articles.append({
                "source": source_name,
                "title": clean_title,
                "url": link,
                "summary": description,
                "pub_date": pub_date,
                "query": query,
            })
            if len(articles) >= max_results:
                break
    except Exception as e:
        print(f"[WARN] Failed fetching Google News for query '{query}': {e}")

    return articles

def get_all_google_news_topics() -> List[Dict[str, str]]:
    """Scans all configured Google News queries."""
    all_results = []
    for query in GOOGLE_NEWS_QUERIES:
        results = search_google_news(query, max_results=5)
        all_results.extend(results)
    return all_results
