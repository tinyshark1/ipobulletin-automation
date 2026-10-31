"""
End-to-end checks for the ipob-hubs plugin against a running test WordPress seeded by setup_wp.sh
(with tests/wp/mock_api.php standing in for api.ipobulletin.com).

    SITE_URL=http://127.0.0.1:8080 python tests/wp/check_hubs.py
"""
import html as htmllib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = os.environ.get("SITE_URL", "http://127.0.0.1:8080").rstrip("/")
FAILS = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(path, follow=True, cookie=None):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(SITE + path, headers={"Cookie": cookie} if cookie else {})
    try:
        r = opener.open(req, timeout=30)
        return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def main_html(html):
    m = re.search(r'<main class="ipob-hub-main".*?</main>', html, re.S)
    return m.group(0) if m else ""


def robots(html):
    m = re.search(r'<meta name=[\'"]robots[\'"] content=[\'"]([^\'"]*)', html)
    return m.group(1) if m else ""


def jsonld(html):
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        d = json.loads(m.group(1))
        if any(n.get("@type") == "CollectionPage" for n in d.get("@graph", [])):
            return d
    return None


# ---- IPO hub with full data -----------------------------------------------------------------
s, _, html = get("/ipo/acme-smart-rings-ipo/")
body = main_html(html)
check(s == 200 and "<h1>Acme Smart Rings IPO</h1>" in body, "IPO hub renders")
check("Mainboard" in body and "Listed" in body, "board badge and status")
check("₹210–₹222" in body and "67" in body, "price band and lot size from API")
check("Grey market premium (unofficial)" in body and body.count("GMP (unofficial)") == 1, "GMP block marked unofficial")
check(len(re.findall(r"<tr><td>\d+ \w+ 2026</td><td>₹", body)) == 3, "GMP trend has 3 rows")
check(body.count("Day 1") == 1 and "Day 3" in body and "Day 4" not in body, "subscription: incomplete day dropped")
check("48.30x" in body and "38.90x" in body, "subscription QIB/total figures")
check("+13.3%" in body and "1 in 9 applications" in body, "allotment and listing block")
check(body.count("Data as of 1 Oct 2026, 9:30 AM IST · Source: IPO Bulletin API") == 4, "every data block has as-of + source")
check('href="' + SITE + '/stock/acmerings/"' in body, "listed IPO links to stock hub")
titles = re.findall(r'<time datetime="[^"]+">[^<]+</time> <a href="[^"]+">([^<]+)</a>', body)
check(titles[:1] == ["Acme Smart Rings IPO: DRHP filed with SEBI"] and len(titles) == 3, "story so far, oldest first")
check("data-ipob-toggle" in body and "Newest first" in body, "newest-first toggle present")
check("noindex" not in robots(html), "hub with >=2 posts is indexable")
ld = jsonld(html) or {}
types = {n.get("@type") for n in ld.get("@graph", [])}
page = next((n for n in ld.get("@graph", []) if n.get("@type") == "CollectionPage"), {})
check({"CollectionPage", "BreadcrumbList"} <= types, "JSON-LD CollectionPage + BreadcrumbList")
check(page.get("mainEntity", {}).get("@type") == "ItemList" and page["mainEntity"]["numberOfItems"] == 3, "ItemList of posts")
check(page.get("publisher", {}).get("name") == "Team IPO Bulletin", "publisher Organization Team IPO Bulletin")
check("Dates, Price Band" in re.search(r"<title>(.*?)</title>", html, re.S).group(1), "document title")

FORBIDDEN = r"\b(buy|apply|avoid|subscribe to the issue|recommend\w*|rating|stars?)\b|N/A|\bTBA\b|placeholder"
for path in ("/ipo/acme-smart-rings-ipo/", "/ipo/delta-foods-ipo/", "/ipo/zeta-labs-ipo/", "/ipo/", "/stock/acmerings/"):
    b = main_html(get(path)[2])
    hit = re.search(FORBIDDEN, re.sub(r"<[^>]+>", " ", b), re.I)
    check(b and not hit, f"no advice words / placeholders on {path}" + (f" (found {hit.group(0)!r})" if hit else ""))

# ---- thin-page guard ------------------------------------------------------------------------------
_, _, html = get("/ipo/zeta-labs-ipo/")
check("noindex" in robots(html) and "follow" in robots(html), "1 post + no API dates -> noindex,follow")
check("ipob-hub-block" not in main_html(html) and "ipob-hub-intro" not in main_html(html), "no data blocks or intro without data")
_, _, html = get("/ipo/delta-foods-ipo/")
check("noindex" not in robots(html), "1 post but confirmed API dates -> indexable")
check("SME" in main_html(html) and "is an SME IPO that" in main_html(html), "SME badge and factual intro")

# ---- archives -----------------------------------------------------------------------------------------
_, _, html = get("/ipo/")
b = main_html(html)
check(all(n in b for n in ("Acme Smart Rings IPO", "Delta Foods IPO", "Zeta Labs IPO")), "/ipo/ lists all hubs")
b = main_html(get("/ipo/sme/")[2])
check("Delta Foods IPO" in b and "Acme Smart Rings IPO" not in b and "<h1>SME IPOs</h1>" in b, "/ipo/sme/ filter")
b = main_html(get("/ipo/mainboard/")[2])
check("Acme Smart Rings IPO" in b and "Delta Foods IPO" not in b, "/ipo/mainboard/ filter")
s, _, html = get("/ipo/2026/")
check(s == 200 and "IPOs in 2026" in html, "/ipo/2026/ year view")
b = main_html(get("/ipo/?status=listed")[2])
check("Acme Smart Rings IPO" in b and "Zeta Labs IPO" not in b, "?status= filter")


def head_tags(html):
    """(title, meta description, canonical) of a page; the title with WordPress' en dash normalised."""
    t = re.search(r"<title>(.*?)</title>", html, re.S)
    d = re.findall(r'<meta name="description" content="([^"]*)"', html)
    c = re.findall(r'<link rel=[\'"]canonical[\'"] href=[\'"]([^\'"]+)', html)
    title = t.group(1).replace("&#8211;", "-").replace("&#8212;", "-").strip() if t else ""
    return title, [htmllib.unescape(x) for x in d], [htmllib.unescape(x) for x in c]


# Archive views run on index.php: without the fix they get the site's home title (and, with AIOSEO, its home
# description and canonical). Checked without an SEO plugin and with the fake AIOSEO (tests/wp/mu/fake-aioseo.php).
ARCHIVES = {
    "/ipo/2026/": ("IPOs in 2026", "/ipo/2026/"),
    "/ipo/sme/": ("SME IPOs", "/ipo/sme/"),
    "/ipo/mainboard/": ("Mainboard IPOs", "/ipo/mainboard/"),
    "/ipo/": ("IPOs", "/ipo/"),
    "/ipo/?board=sme&year=2026": ("SME IPOs in 2026", "/ipo/?board=sme&year=2026"),
}
for cookie, label in ((None, "no SEO plugin"), ("fake_aioseo=1", "AIOSEO")):
    for path, (name, canon) in ARCHIVES.items():
        s, _, html = get(path, cookie=cookie)
        title, desc, can = head_tags(html)
        check(s == 200 and title == f"{name} - IPO Bulletin (test)", f"{label}: {path} <title> is '{name} - IPO Bulletin (test)' (got '{title}')")
        check(len(desc) == 1 and desc[0].startswith(name + ":") and "tracked by IPO Bulletin" in desc[0],
              f"{label}: {path} has one archive meta description")
        check(can == [SITE + canon], f"{label}: {path} canonical is {canon} (got {can})")
        if cookie:
            raw = htmllib.unescape(html)
            check("<!-- fake-aioseo -->" in raw and f'property="og:url" content="{SITE + canon}"' in raw
                  and f'property="og:title" content="{name} - IPO Bulletin (test)"' in raw,
                  f"{label}: {path} Open Graph title and url")
s, _, html = get("/", cookie="fake_aioseo=1")
check("IPO News, Updates" in head_tags(html)[0] and head_tags(html)[2] == [SITE + "/"], "AIOSEO: home page title and canonical untouched")
s, _, html = get("/ipo/acme-smart-rings-ipo/")
desc = head_tags(html)[1]
check(len(desc) == 1 and not any("tracked by IPO Bulletin" in d for d in desc), "hub pages: no extra meta description from the archive code")
check(len(desc) == 1 and desc[0].startswith("Track Acme Smart Rings IPO"), "non-archive hub view keeps meta description without SEO plugin")
s, h, _ = get("/ipo/?year=2026", follow=False)
check(s == 200, f"/ipo/?year=2026 stays on the IPO archive (WordPress date-archive redirect avoided; got {s} {h.get('Location', '')})")
ld = jsonld(get("/ipo/2026/")[2])
check(ld and ld["@graph"][0]["url"] == SITE + "/ipo/2026/", "archive JSON-LD url is the canonical")

# ---- stock / index hubs, redirects, REST --------------------------------------------------------------
s, h, _ = get("/stock/acmering/", follow=False)
check(s == 301 and h.get("Location", "").endswith("/stock/acmerings/"), "old stock slug 301s to new slug")
b = main_html(get("/stock/acmerings/")[2])
check('href="' + SITE + '/ipo/acme-smart-rings-ipo/"' in b and "NSE: ACMERINGS" in b, "stock hub back-links to IPO hub")
s, _, html = get("/index/nifty-50/")
check(s == 200 and "<h1>Nifty 50</h1>" in html, "index hub renders")
s, _, txt = get("/wp-json/ipob/v1/lookup?taxonomy=ipob_ipo&isin=INE000A01011")
check(s == 200 and json.loads(txt).get("slug") == "acme-smart-rings-ipo", "REST lookup by ISIN")
s, _, txt = get("/wp-json/ipob/v1/lookup?taxonomy=ipob_stock&slug=acmering")
check(s == 200 and json.loads(txt).get("by") == "old_slug", "REST lookup follows old slug")
s, _, txt = get("/wp-json/wp/v2/ipos?slug=acme-smart-rings-ipo")
check(s == 200 and json.loads(txt)[0]["meta"]["isin"] == "INE000A01011", "taxonomy + term meta exposed in REST")

# ---- Phase 2: hub previews (ticker), constituents ------------------------------------------------------
def preview(q):
    st, hd, tx = get("/wp-json/ipob/v1/hub-preview?" + q)
    try:
        return st, hd, json.loads(tx)
    except ValueError:
        return st, hd, {}

s, h, d = preview("term=index:nifty-50")
check(s == 200 and d.get("name") == "Nifty 50" and d.get("url", "").endswith("/index/nifty-50/")
      and [p["title"] for p in d.get("posts", [])] == ["Nifty 50 weekly wrap", "Nifty 50 ends higher on bank gains"],
      "hub-preview by term: name, hub URL, newest posts first")
check("max-age=300" in (h.get("Cache-Control") or ""), "hub-preview is cacheable for 5 minutes")
s, _, d = preview("term=ipob_ipo:acme-smart-rings-ipo")
check(s == 200 and 1 <= len(d.get("posts", [])) <= 5 and d.get("kind") == "IPO", "hub-preview by taxonomy key, at most 5 posts")
s, _, d = preview("term=stock:acmering")
check(s == 200 and d.get("term") == "ipob_stock:acmerings", "hub-preview follows an old stock slug")
s, _, d = preview("name=" + urllib.parse.quote("NIFTY 50 25,114.30 ▲ 0.42%"))
check(s == 200 and d.get("term") == "ipob_index:nifty-50", "hub-preview by ticker label (price stripped)")
s, _, d = preview("name=" + urllib.parse.quote("Delta Foods IPO"))
check(s == 200 and d.get("term") == "ipob_ipo:delta-foods-ipo", "hub-preview by IPO name")
s, _, d = preview("name=ACMERINGS")
check(s == 200 and d.get("term") == "ipob_stock:acmerings", "hub-preview by NSE symbol")
check(preview("name=UNKNOWNCO%201%2C234.00")[0] == 404, "unknown label -> 404 (no popover)")
s, _, d = preview("name=" + urllib.parse.quote("NIFTY BANK 54,210.50 ▼ 0.21%"))
check(s == 200 and d.get("term") == "ipob_index:bank-nifty", "ticker alias NIFTY BANK -> Bank Nifty hub")
s, _, d = preview("name=" + urllib.parse.quote("S&P BSE SENSEX"))
check(s == 200 and d.get("term") == "ipob_index:sensex" and d.get("posts") == [], "alias S&P BSE SENSEX -> Sensex hub (no posts yet)")
check(preview("term=bogus")[0] == 400 and preview("")[0] == 400, "bad or missing parameter -> 400")

s, _, html = get("/index/nifty-50/")
b = main_html(html)
check("Nifty 50 constituents (2)" in b and 'href="' + SITE + '/stock/acmerings/"' in b, "index hub lists constituents, linked to stock hubs")
check(re.search(r"<span>RELIANCE</span>", b) is not None and "List as of 30 Sep 2026" in b and "NSE Indices" in b,
      "constituent without a hub is plain text; list date and source shown")
s, _, html = get("/stock/acmerings/")
b = main_html(html)
check("Consumer Durables" in b and re.search(r'Part of:\s*<a href="' + re.escape(SITE) + r'/index/nifty-50/">Nifty 50</a>', b),
      "stock hub shows sector and its index")
s, _, html = get("/")
check("assets/ticker.js" in html and "window.ipobHubsTicker=" in html and "hub-preview" in html,
      "ticker script + config on front-end pages")

# ---- hub linking (1.2.0) ----------------------------------------------------------------------------
s, _, html = get("/ipo/acme-smart-rings-ipo/")
b = main_html(html)
latest = re.search(r'<section class="ipob-hub-latest".*?</section>', b, re.S)
lt = re.findall(r'<li><a href="[^"]+">([^<]+)</a>', latest.group(0)) if latest else []
check(lt[:1] == ["Acme Smart Rings shares list at 13% premium"] and len(lt) == 3, "IPO hub: latest posts, newest first (max 5)")
s, _, html = get("/omega-steel-ipo-opens-today/")
art = re.search(r"<article.*?</article>|<main.*?</main>|<body.*", html, re.S).group(0)
check(s == 200 and 'href="' + SITE + '/ipo/omega-steel-ipo/">Full IPO details: Omega Steel IPO</a>' in art,
      "IPO post ends with a Full IPO details link to its hub")
mentions = re.findall(r'<a class="ipob-hub-mention" href="([^"]+)">([^<]+)</a>', art)
check((SITE + "/index/nifty-50/", "Nifty 50") in mentions and (SITE + "/index/bank-nifty/", "Bank Nifty") in mentions
      and (SITE + "/stock/acmerings/", "Acme Smart Rings") in mentions, "first stock / index mentions link to their hubs")
check(len(mentions) == 3 and "<h2>Nifty 50 outlook</h2>" in art and "<code>Bank Nifty</code>" in art,
      "each hub linked once; headings, code and existing links untouched")
check(">Sensex</a>" not in art, "no link to a hub without posts")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
