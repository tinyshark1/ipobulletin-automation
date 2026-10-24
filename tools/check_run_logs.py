import subprocess
import urllib.request
import json
import sys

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

    # Get jobs for run 1466
    runs_url = "https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/publish.yml/runs?per_page=5"
    req = urllib.request.Request(runs_url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        runs = json.loads(resp.read().decode("utf-8")).get("workflow_runs", [])
        run_id = runs[0]["id"]
        run_num = runs[0]["run_number"]
        print(f"Latest run ID: {run_id} (run #{run_num})")

    jobs_url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs/{run_id}/jobs"
    req = urllib.request.Request(jobs_url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        jobs = json.loads(resp.read().decode("utf-8")).get("jobs", [])
        for j in jobs:
            print(f"Job: {j['name']}, status={j['status']}, conclusion={j['conclusion']}")
            for s in j.get("steps", []):
                print(f"  Step: {s['name']}, conclusion={s['conclusion']}")

if __name__ == "__main__":
    main()
