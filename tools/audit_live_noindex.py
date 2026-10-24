import urllib.request
import re

urls = [
    'https://ipobulletin.com/',
    'https://ipobulletin.com/upcoming-ipos/',
    'https://ipobulletin.com/open-ipos/',
    'https://ipobulletin.com/listed-ipos/',
    'https://ipobulletin.com/gmp-updates/',
    'https://ipobulletin.com/check-allotment/',
    'https://ipobulletin.com/about-us/',
    'https://ipobulletin.com/category/ipo-news-analysis/',
    'https://ipobulletin.com/category/market-analysis/',
    'https://ipobulletin.com/category/gmp-updates/',
    'https://ipobulletin.com/author/raj-verma/',
    'https://ipobulletin.com/tag/ipo-gmp/',
]

for u in urls:
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode('utf-8', errors='replace')
            robots = re.findall(r'<meta[^>]+name=[\"\']robots[\"\'][^>]*>', html, re.I)
            x_robots = r.headers.get('X-Robots-Tag', '')
            print(f'URL: {u}')
            print('  Robots meta:', robots)
            if x_robots:
                print('  X-Robots-Tag:', x_robots)
    except urllib.error.HTTPError as e:
        print(f'URL: {u} HTTP {e.code}')
    except Exception as e:
        print(f'URL: {u} Error: {e}')
