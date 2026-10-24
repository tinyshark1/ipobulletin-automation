import subprocess
import urllib.request
import json

p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n', capture_output=True, text=True)
token = next((line.split('=', 1)[1] for line in p.stdout.splitlines() if line.startswith('password=')), '')

for pr in [90, 91, 92]:
    url = f'https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls/{pr}'
    req = urllib.request.Request(url, headers={'User-Agent': 'IPOBulletin-Bot', 'Authorization': f'Bearer {token}'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            d = json.loads(resp.read().decode())
            print(f"PR #{pr} ({d['head']['ref']}): state={d['state']} | merged={d.get('merged')}")
    except Exception as e:
        print(f"PR #{pr} error: {e}")
