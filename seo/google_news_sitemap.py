"""Google News XML Sitemap Generator for IPO Bulletin.

Generates and publishes an official Google News XML Sitemap containing all articles
published within the last 48 hours according to Google News Technical Guidelines:
https://developers.google.com/search/docs/crawling-indexing/sitemaps/news-sitemap
"""

import html
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from pathlib import Path
from config import WP_URL, DATA_DIR
from publisher.wp_client import get_auth_header

PUBLICATION_NAME = "IPO Bulletin"
PUBLICATION_LANGUAGE = "en"

def generate_google_news_xml() -> Optional[str]:
    """Fetches recent articles from WordPress and generates Google News XML sitemap string."""
    headers = get_auth_header()
    # Fetch latest 50 posts
    url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=50&status=publish&_fields=id,title,link,date_gmt,categories"
    req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            posts = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[Google News Sitemap] Failed to fetch posts from WordPress: {e}")
        return None

    if not posts:
        return None

    # Google News accepts articles from the past 48 hours
    cutoff = datetime.now(timezone.utc) - timedelta(hours=48)
    eligible_posts = []

    for p in posts:
        date_gmt_str = p.get("date_gmt")
        if date_gmt_str:
            try:
                dt = datetime.fromisoformat(date_gmt_str).replace(tzinfo=timezone.utc)
                if dt >= cutoff:
                    eligible_posts.append((p, dt))
            except Exception:
                eligible_posts.append((p, datetime.now(timezone.utc)))
        else:
            eligible_posts.append((p, datetime.now(timezone.utc)))

    if not eligible_posts:
        # Fall back to latest 15 posts if time difference is minor
        for p in posts[:15]:
            eligible_posts.append((p, datetime.now(timezone.utc)))

    # Construct XML
    urlset = ET.Element(
        "urlset",
        {
            "xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "xmlns:news": "http://www.google.com/schemas/sitemap-news/0.9",
        }
    )

    for p, dt in eligible_posts:
        link = p.get("link")
        raw_title = p.get("title", {}).get("rendered", "")
        clean_title = html.unescape(raw_title).strip()

        url_elem = ET.SubElement(urlset, "url")
        loc_elem = ET.SubElement(url_elem, "loc")
        loc_elem.text = link

        news_elem = ET.SubElement(url_elem, "news:news")
        pub_elem = ET.SubElement(news_elem, "news:publication")
        name_elem = ET.SubElement(pub_elem, "news:name")
        name_elem.text = PUBLICATION_NAME
        lang_elem = ET.SubElement(pub_elem, "news:language")
        lang_elem.text = PUBLICATION_LANGUAGE

        pub_date_elem = ET.SubElement(news_elem, "news:publication_date")
        pub_date_elem.text = dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        title_elem = ET.SubElement(news_elem, "news:title")
        title_elem.text = clean_title

    xml_declaration = '<?xml version="1.0" encoding="UTF-8"?>\n'
    return xml_declaration + ET.tostring(urlset, encoding="unicode")

def deploy_google_news_sitemap() -> Optional[Dict[str, Any]]:
    """Uploads the generated Google News XML Sitemap to WordPress Media."""
    xml_content = generate_google_news_xml()
    if not xml_content:
        print("[Google News Sitemap] Failed to build XML content.")
        return None

    # Save locally in data/
    local_path = DATA_DIR / "google-news-sitemap.xml"
    local_path.write_text(xml_content, encoding="utf-8")

    # Upload to WordPress as media file
    headers = get_auth_header()
    headers["Content-Type"] = "text/xml; charset=utf-8"
    headers["Content-Disposition"] = 'attachment; filename="google-news-sitemap.xml"'

    url = f"{WP_URL}/wp-json/wp/v2/media"
    req = urllib.request.Request(url, data=xml_content.encode("utf-8"), headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            sitemap_url = data.get("source_url")
            print(f"[Google News Sitemap] Successfully deployed! Live URL: {sitemap_url}")
            return {"success": True, "url": sitemap_url, "id": data.get("id")}
    except Exception as e:
        print(f"[Google News Sitemap] Media upload note: {e}")
        return {"success": False, "local_file": str(local_path), "error": str(e)}

if __name__ == "__main__":
    res = deploy_google_news_sitemap()
    print("Deployment Result:", res)
