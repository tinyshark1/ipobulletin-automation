"""Fake api.ipobulletin.com / exchange feed / WordPress REST responses for Morning Brief tests and previews."""
import datetime as _dt
import json
from urllib.parse import parse_qs, urlsplit

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
NOW = _dt.datetime(2026, 10, 1, 7, 30, tzinfo=IST)
TODAY = NOW.date().isoformat()
SITE = "https://ipobulletin.com"
IMG = SITE + "/wp-content/uploads/2026/09/"

STORIES = [
    ("Oura IPO: listing pushed to Monday after exchange review", "Oura Technologies has moved its listing to Monday; refunds and allotment are on schedule.", "oura-technologies-ipo", "Oura Technologies IPO"),
    ("Eventions SME IPO subscribed 1.06 times on day 1", "Retail investors led bidding on the first day of the ₹38 crore issue.", "eventions-ipo", "Eventions IPO"),
    ("Sensex, Nifty open flat ahead of RBI policy &amp; auto sales data", "Banks and autos in focus as markets await the central bank's decision.", None, None),
    ("Avanse Financial files updated DRHP with SEBI", "The NBFC plans a fresh issue of ₹1,000 crore plus an offer for sale.", "avanse-financial-services-ipo", "Avanse Financial Services IPO"),
    ("Delta Foods SME IPO: price band, lot size and key dates", "The issue opens today at ₹51–54 a share with a lot of 2,000 shares.", "delta-foods-ipo", "Delta Foods IPO"),
    ("FPIs net buyers for the third straight session", "Foreign investors bought ₹2,140 crore of Indian equities on Tuesday.", None, None),
    ("Acme Smart Rings shares list at 13% premium", "The stock opened at ₹339 on NSE against an issue price of ₹300.", "acme-smart-rings-ipo", "Acme Smart Rings IPO"),
    ("What the September IPO rush tells us about retail demand", "Twelve mainboard issues raised ₹21,000 crore in September.", None, None),
    ("Week ahead: four IPOs, two listings", "A quieter week for the primary market after September's rush.", None, None),
]


def wp_post(i, title, summary, hub_slug, hub_name, hours_ago):
    terms = [[{"taxonomy": "category", "name": "IPO News &amp; Analysis", "link": SITE + "/category/ipo-news-analysis/"}]]
    if hub_slug:
        terms.append([{"taxonomy": "ipob_ipo", "name": hub_name, "link": f"{SITE}/ipo/{hub_slug}/"}])
    return {
        "id": 4000 + i,
        "date": (NOW - _dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S"),
        "link": f"{SITE}/ipo-news-analysis/story-{i}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": f"<p>{summary}</p>\n"},
        "_embedded": {
            "wp:featuredmedia": [{"alt_text": f"Illustration for story {i}", "media_details": {"sizes": {
                "thumbnail": {"source_url": f"{IMG}story-{i}-150x150.jpg", "width": 150, "height": 150}}}}],
            "wp:term": terms,
        },
    }


def make_fetch(n_stories=8, events=True, gmp=True, hubs=True, learn=True):
    posts = [wp_post(i, *s, hours_ago=1 + 2 * i) for i, s in enumerate(STORIES[:n_stories])]

    def fetch(url, headers):
        u = urlsplit(url)
        q = parse_qs(u.query)
        path = u.path
        if path.endswith("/api/v1/ipos/upcoming"):
            if not events:
                return {"data": []}
            return {"data": [
                {"ipo_name": "Delta Foods Ltd", "board": "SME", "open_date": TODAY, "close_date": "2026-10-06"},
                {"ipo_name": "Nimbus Cables Limited", "board": "Mainboard", "open_date": TODAY, "close_date": "2026-10-06"},
                {"ipo_name": "Oura Technologies", "board": "Mainboard", "allotment_date": TODAY},
                {"ipo_name": "Zen Mobility", "board": "Mainboard", "close_date": TODAY, "listing_date": None},
            ]}
        if "ipo-exchange-scrape" in url:
            if not events:
                return {"generatedAt": NOW.isoformat(), "sources": {"nse": {"ok": True}}, "ipos": []}
            return {"generatedAt": NOW.isoformat(), "sources": {"nse": {"ok": True}, "bse": {"ok": False}}, "ipos": [
                {"companyName": "Delta Foods Limited", "exchanges": ["NSE"], "series": "SME", "issueStartDate": TODAY},
                {"companyName": "Kavya Organics Limited", "exchanges": ["NSE"], "series": "SME", "issueStartDate": TODAY},
                {"companyName": "Acme Smart Rings Limited", "exchanges": ["NSE"], "series": "EQ", "listingDate": TODAY},
                {"companyName": "Only On BSE Ltd", "exchanges": ["BSE"], "series": "EQ", "issueStartDate": TODAY},
            ]}
        if path.endswith("/openapi.json"):
            raise OSError("no spec")
        if path.endswith("/api/v1/gmp"):
            if not gmp:
                return {"data": []}
            return {"as_of": (NOW - _dt.timedelta(hours=10)).isoformat(), "data": [
                {"ipo_name": "Delta Foods", "board": "SME", "price_band_high": 54, "gmp": 9, "close_date": "2026-10-06"},
                {"ipo_name": "Nimbus Cables", "board": "Mainboard", "price_band_high": 412, "gmp": 38, "close_date": "2026-10-06"},
                {"ipo_name": "Zen Mobility", "board": "Mainboard", "price_band_high": 1180, "gmp": -12, "close_date": TODAY},
            ]}
        if "IPOFetch" in url or "/api/v1/" in path:
            return {"data": []}
        if path.endswith("/wp-json/wp/v2/categories"):
            return [{"id": 26, "slug": "ipo-guides"}] if learn else []
        if path.endswith("/wp-json/wp/v2/posts"):
            if q.get("categories") == ["26"]:
                return [{"id": 10 + k, "title": {"rendered": t}, "excerpt": {"rendered": f"<p>{d}</p>"},
                         "link": f"{SITE}/ipo-guides/guide-{k}/"} for k, (t, d) in enumerate([
                    ("What is GMP, and why it is not a forecast", "How the grey market works and why its numbers are unofficial."),
                    ("How IPO allotment works for retail investors", "Lots, lottery and what happens to your blocked money."),
                ])]
            return posts
        if path.endswith("/wp-json/wp/v2/ipos"):
            if not hubs:
                raise OSError("404")
            raw = q.get("slug") or []
            slugs = raw[-1].split(",") if raw else []          # like WordPress: last "slug=" wins, comma-separated list
            known = {"delta-foods-ipo", "oura-technologies-ipo", "nimbus-cables-ipo"}
            return [{"slug": s, "link": f"{SITE}/ipo/{s}/", "count": 3} for s in slugs if s in known]
        raise OSError("unexpected " + url)
    return fetch


if __name__ == "__main__":
    print(json.dumps(make_fetch()(SITE + "/wp-json/wp/v2/ipos?slug=delta-foods-ipo", {})))
