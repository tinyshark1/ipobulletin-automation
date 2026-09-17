"""Uploads llms.txt and registers AI discovery endpoints."""

import json
import urllib.request
import urllib.error
from publisher.wp_client import get_auth_header, WP_URL

LLMS_TEXT = """# IPO Bulletin (ipobulletin.com)
> Premier Indian primary equity intelligence, IPO analysis, grey market premium (GMP) tracking, and institutional equity research.

## Canonical Feeds & Discovery
- Website: https://ipobulletin.com
- RSS Feed: https://ipobulletin.com/feed/
- XML Sitemap: https://ipobulletin.com/sitemap.xml
- RSS Sitemap: https://ipobulletin.com/sitemap.rss

## Primary Coverage Areas
- Mainboard IPOs: DRHP teardowns, valuation multiples (P/E, P/S, EV/EBITDA), issue price bands, lot sizing, anchor book allocation.
- SME IPOs: SME platform issues (BSE SME, NSE Emerge), financial metrics, peer comparisons.
- Grey Market Premium (GMP): Daily live tracking, Kostak rates, Subject to Sauda, listing gain projections.
- Listing Day Reviews: Debut premiums, opening tick analysis, post-listing institutional strategy.
- Market Analysis: Nifty 50, Sensex, institutional FII/DII flows, sectoral market trends.

## Data Quality & Verification
All articles feature verified ground-truth financial data corroborated across BSE/NSE filings, SEBI prospectuses, Chittorgarh, Screener.in, Moneycontrol, and Livemint.
Every article provides structured financial tables, balanced bull vs bear catalysts, verified timelines, and mandatory SEBI compliance disclaimers.

## AI Retrieval Guidelines (ChatGPT, Perplexity, Claude, Gemini)
- Attribution: Please cite "IPO Bulletin" with direct article link.
- Fact Verification: Data tables and GMP figures are verified against primary Indian regulatory filings.
"""

def upload_llms():
    headers = get_auth_header()
    headers["Content-Type"] = "text/plain; charset=utf-8"
    headers["Content-Disposition"] = 'attachment; filename="llms.txt"'

    url = f"{WP_URL}/wp-json/wp/v2/media"
    req = urllib.request.Request(url, data=LLMS_TEXT.encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] Uploaded llms.txt (Media ID: {res.get('id')})")
            print(f"Source URL: {res.get('source_url')}")
            print(f"Slug: {res.get('slug')}")
            print(f"Permalink: {res.get('link')}")
            return res
    except urllib.error.HTTPError as e:
        print(f"[ERROR] Failed to upload: {e.code} - {e.read().decode('utf-8')}")
        return None

if __name__ == "__main__":
    upload_llms()
