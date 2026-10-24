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

class NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req and "Authorization" in new_req.headers:
            del new_req.headers["Authorization"]
        return new_req

def inspect_run(run_id, run_num, token):
    headers = {"User-Agent": "IPOBulletin-Bot", "Accept": "application/vnd.github.v3+json", "Authorization": f"Bearer {token}"}
    jobs_url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs/{run_id}/jobs"
    req = urllib.request.Request(jobs_url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        jobs = json.loads(resp.read().decode("utf-8")).get("jobs", [])
        if not jobs:
            return
        job_id = jobs[0]["id"]

    opener = urllib.request.build_opener(NoAuthRedirect)
    log_url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/jobs/{job_id}/logs"
    req = urllib.request.Request(log_url, headers=headers)
    try:
        with opener.open(req, timeout=15) as resp:
            lines = resp.read().decode("utf-8", errors="replace").splitlines()
            print(f"\n=== RUN #{run_num} (Job {job_id}) ===")
            for line in lines:
                if any(k in line for k in ["PIPELINE COMPLETE", "No publishing slot", "Nothing due", "RESOURCE_EXHAUSTED", "429", "RECOVERY", "OUTCOME", "FAIL", "BLOCKED", "prepublish_gate", "uniqueness"]):
                    print(" ", line[:140])
    except Exception as e:
        print(f"Error reading log for {run_id}: {e}")

def main():
    token = get_token()
    headers = {"User-Agent": "IPOBulletin-Bot", "Accept": "application/vnd.github.v3+json", "Authorization": f"Bearer {token}"}
    runs_url = "https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/publish.yml/runs?per_page=10"
    req = urllib.request.Request(runs_url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        runs = json.loads(resp.read().decode("utf-8")).get("workflow_runs", [])
        for r in runs[:6]:
            inspect_run(r["id"], r["run_number"], token)

if __name__ == "__main__":
    main()
