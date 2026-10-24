import requests

for status in ['open', 'upcoming', 'listed', 'all']:
    try:
        url = f"https://api.ipoalerts.in/ipos?status={status}"
        resp = requests.get(url, timeout=10)
        print(f"Status '{status}': HTTP {resp.status_code}")
        data = resp.json()
        ipos = data.get('ipos', [])
        print(f"  Count: {len(ipos)}")
        if ipos:
            print(f"  Sample: {ipos[0].get('name') or ipos[0].get('companyName')} | status: {ipos[0].get('status')}")
    except Exception as e:
        print(f"Status '{status}': Error {e}")
