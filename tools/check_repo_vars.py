import subprocess
import urllib.request
import urllib.error
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def main():
    tok = get_token()
    if not tok:
        print("[!] No GitHub token found in git credentials")
        return
    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/variables",
        headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "IPOBulletin-Bot"
        }
    )
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            variables = data.get("variables", [])
            print(f"Total variables: {len(variables)}")
            for v in variables:
                print(f"  {v['name']} = {v['value']}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8')}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
