"""tools/find_duplicate_posts.py + content/fact_signals.py: read-only duplicate-merge proposals."""
from content import fact_signals as fs
from tools import find_duplicate_posts as D

BODY = ("<p>Acme Steel IPO opens on 3 October with a price band of ₹210 to ₹222. The company makes flat steel "
        "products for auto and construction customers across India and plans to use the proceeds to repay debt "
        "and fund a new rolling mill in Odisha. The issue is a mix of fresh shares and an offer for sale.</p>")


def post(i, title, body, date, ipos=(7,)):
    return {"id": i, "title": {"rendered": title}, "content": {"rendered": body}, "date": date,
            "link": f"https://ipobulletin.com/p{i}/", "ipos": list(ipos)}


def test_fact_signals():
    f = fs.facts("<p>GMP is ₹45. Subscribed 12.5 times. Price band ₹210 to ₹222. Opens on 3 October. "
                 "Allotment status is out. Shares listed at a premium of 13.3%.</p>")
    assert set(f) == {"gmp", "subscription", "price_band", "dates", "allotment", "listing"}
    assert fs.facts("Price band Rs 1,180 - 1,200")["price_band"] == fs.facts("price band ₹1180 to ₹1200")["price_band"]
    assert fs.new_facts(fs.facts("GMP is ₹50"), fs.facts("GMP is ₹45")) == {"gmp": {"0:50"}}
    assert fs.new_facts(fs.facts("GMP is ₹45"), fs.facts("The GMP stood at ₹45 on Monday")) == {}
    assert fs.facts("<style>.gmp{width:45%}</style><p>No numbers.</p>") == {}


def test_rewrites_grouped_updates_kept_apart():
    posts = [
        post(1, "Acme Steel IPO: Price Band, Dates and Details", BODY, "2026-09-28T09:00:00"),
        post(2, "Acme Steel IPO Opens 3 October: Price Band ₹210-222", BODY + "<p>Read our guide.</p>", "2026-09-29T09:00:00"),
        post(3, "Acme Steel IPO GMP Rises to ₹40", BODY + "<p>The GMP is ₹40 today.</p>", "2026-09-30T09:00:00"),
        post(4, "Acme Steel IPO Allotment Status Out", BODY + "<p>Allotment status is out.</p>", "2026-10-06T09:00:00"),
        post(5, "Other Co IPO: Price Band, Dates and Details", BODY.replace("Acme", "Other"), "2026-09-28T09:00:00", (8,)),
    ]
    groups = D.find_groups(posts)
    assert len(groups) == 1
    g = groups[0]
    assert g["keep"]["id"] == 2 and [r["id"] for r in g["redirect"]] == [1]     # more complete text wins
    assert "no new facts" in g["why"][2] or "no new facts" in next(iter(g["why"].values()))
    text = D.report(groups, len(posts))
    assert "dry run, nothing changed" in text and "#2 Acme Steel IPO Opens" in text and "https://ipobulletin.com/p1/" in text


def test_company_from_headline_without_hub_term():
    a = post(1, "IPO Preview: Shah Investor's Home IPO: Retail Outlook", BODY, "2026-09-28T09:00:00", ())
    b = post(2, "Shah Investor's Home IPO: Retail Outlook and Dates", BODY, "2026-09-29T09:00:00", ())
    assert D.company_key(a) == D.company_key(b) == "name:shah investors home"
    assert D.company_key(post(3, "Nifty ends higher", BODY, "2026-09-29T09:00:00", ())) is None


def test_fetch_is_read_only_and_paged():
    urls = []

    def get(url):
        urls.append(url)
        return [{"id": i} for i in range(100)] if len(urls) == 1 else [{"id": 999}]
    assert len(D.fetch_posts(30, get, "https://x")) == 101
    assert all("/wp-json/wp/v2/posts?" in u and "status=publish" in u for u in urls)
