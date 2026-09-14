"""Google Trends & Social Buzz Scraper for Indian Financial Markets."""

import urllib.request
import xml.etree.ElementTree as ET
from typing import List, Dict, Any
from config import GOOGLE_TRENDS_RSS_URL

MARKET_KEYWORDS = {
    "ipo", "share", "stock", "nifty", "sensex", "bse", "nse", "gmp",
    "allotment", "market", "mutual fund", "tata", "reliance", "adani",
    "hdfc", "sbi", "rbi", "sebi", "dividend", "bonus", "earnings", "bank",
    "gold", "silver", "crude", "invest", "finance", "yield", "broker"
}

def get_google_trends_topics() -> List[Dict[str, Any]]:
    """Fetches real-time trending search topics in India filtered for market relevance."""
    trending_items = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    }

    try:
        req = urllib.request.Request(GOOGLE_TRENDS_RSS_URL, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_data = resp.read()
            root = ET.fromstring(xml_data)

            for item in root.findall(".//item"):
                title = item.findtext("title", "").strip()
                description = item.findtext("description", "").strip()
                link = item.findtext("link", "").strip()
                pub_date = item.findtext("pubDate", "").strip()

                # Check if title or description touches Indian stock market or business
                text_to_check = f"{title} {description}".lower()
                is_finance = any(kw in text_to_check for kw in MARKET_KEYWORDS)

                if is_finance and title:
                    trending_items.append({
                        "source": "Google Trends (India Buzz)",
                        "title": f"Trending on Dalal Street: {title}",
                        "url": link or f"https://trends.google.com/?q={title}",
                        "summary": description or f"Currently trending on Google Trends and Indian financial social media: {title}.",
                        "pub_date": pub_date,
                        "category_hint": "market_analysis" if "ipo" not in text_to_check else "ipo_news",
                        "is_trending": True,
                    })
    except Exception as e:
        print(f"[INFO] Google Trends RSS lookup skipped: {e}")

    return trending_items
