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
        
    run_id = sys.argv[1] if len(sys.argv) > 1 else "38872200999"
    url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs/{run_id}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
        print(f"Run ID: {run_id}")
        print(f"Name: {data.get('name')}")
        print(f"Event: {data.get('event')}")
        print(f"Status: {data.get('status')}")
        print(f"Conclusion: {data.get('conclusion')}")
        print(f"Head commit: {data.get('head_commit', {}).get('message')}")
        
    jobs_url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs/{run_id}/jobs"
    req_jobs = urllib.request.Request(jobs_url, headers=headers)
    with urllib.request.urlopen(req_jobs) as resp:
        jobs_data = json.loads(resp.read().decode())
        for j in jobs_data.get("jobs", []):
            print(f"\nJob: {j.get('name')}, status={j.get('status')}, conclusion={j.get('conclusion')}")
            for step in j.get("steps", []):
                print(f"  Step: {step.get('name')}, conclusion={step.get('conclusion')}")

if __name__ == "__main__":
    main()
