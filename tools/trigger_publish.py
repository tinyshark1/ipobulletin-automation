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
    headers = {
        "User-Agent": "IPOBulletin-Bot",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }

    payload = {
        "ref": "main",
        "inputs": {
            "force": "false",
            "source": "manual",
        }
    }

    url = "https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/publish.yml/dispatches"
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"[OK] Dispatched publish.yml successfully (HTTP {resp.status})")
    except urllib.error.HTTPError as e:
        print(f"[ERROR] HTTP {e.code}: {e.read().decode()}")
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    main()
