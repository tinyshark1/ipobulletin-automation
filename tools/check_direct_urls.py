import urllib.request
import urllib.error

urls = [
    "https://ipobulletin.com/?p=752",
    "https://ipobulletin.com/?p=4753",
    "https://ipobulletin.com/?p=4862",
    "https://ipobulletin.com/?p=363",
    "https://ipobulletin.com/?p=884",
    "https://ipobulletin.com/?p=4758",
    "https://ipobulletin.com/upcoming-ipos/",
    "https://ipobulletin.com/listed-ipos/",
    "https://ipobulletin.com/ipo/",
    "https://ipobulletin.com/ipo-news-analysis/tata-sons-ipo-preview-valuation-metrics-what-grey-market-signals/",
    "https://ipobulletin.com/market-analysis/why-its-getting-harder-for-tata-sons-to-resist-an-ipo/",
    "https://ipobulletin.com/market-analysis/tata-leadership-transition-potential-ipo-sp-global-assesses-credit-impact/",
]

for u in urls:
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"{u} -> HTTP {resp.status} (Final: {resp.url})")
    except urllib.error.HTTPError as e:
        print(f"{u} -> HTTP {e.code}")
    except Exception as ex:
        print(f"{u} -> Error: {ex}")
