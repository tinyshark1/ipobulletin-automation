import urllib.request
import re

def check_live_assets():
    req = urllib.request.Request('https://ipobulletin.com/', headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode('utf-8', errors='replace')
            matches = set(re.findall(r'ipob-[a-z0-9/._\-]+', html))
            for m in sorted(matches):
                if 'accounts' in m or 'publisher' in m or 'hubs' in m or 'theme' in m or 'v4' in m:
                    print(m)
    except Exception as e:
        print('Error:', e)

if __name__ == '__main__':
    check_live_assets()




