"""
End-to-end checks for the ipob-hubs plugin against a running test WordPress seeded by setup_wp.sh
(with tests/wp/mock_api.php standing in for api.ipobulletin.com).

    SITE_URL=http://127.0.0.1:8080 python tests/wp/check_hubs.py
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

SITE = os.environ.get("SITE_URL", "http://127.0.0.1:8080").rstrip("/")
FAILS = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(path, follow=True):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        r = opener.open(SITE + path, timeout=30)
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

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
