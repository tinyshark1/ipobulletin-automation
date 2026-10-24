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

def main():
    token = get_token()
    headers = {"User-Agent": "IPOBulletin-Bot", "Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request("https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls?state=open",
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        prs = json.loads(resp.read().decode())
        print(f"Total open PRs: {len(prs)}")
        for p in prs:
            print(f"- PR #{p['number']}: {p['title']} ({p['head']['ref']}) -> {p['html_url']}")

if __name__ == "__main__":
    main()
