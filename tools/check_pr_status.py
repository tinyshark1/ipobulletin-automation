import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def check_pr(number, token):
    headers = {"User-Agent": "IPOBulletin-Bot", "Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls/{number}",
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
        print(f"PR #{number} ({data.get('head', {}).get('ref')}): state={data.get('state')}, mergeable={data.get('mergeable')}, mergeable_state={data.get('mergeable_state')}")

def main():
    token = get_token()
    for num in [121, 123, 125, 130]:
        try:
            check_pr(num, token)
        except Exception as e:
            print(f"Error checking PR #{num}: {e}")

if __name__ == "__main__":
    main()
