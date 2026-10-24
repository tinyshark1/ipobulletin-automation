import subprocess
import urllib.request
import json
import datetime as dt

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

    # Try billing API first
    billing_url = "https://api.github.com/users/tinyshark1/settings/billing/actions"
    try:
        req = urllib.request.Request(billing_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            print(f"Billing API: total_minutes_used={data.get('total_minutes_used')}, included_minutes={data.get('included_minutes')}")
            return
    except Exception as e:
        print(f"Billing API not directly accessible: {e}")

    # Fallback: calculate from all runs in October
    page = 1
    total_seconds = 0
    oct_runs = 0
    now = dt.datetime.now(dt.timezone.utc)
    oct_start = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)

    while True:
        url = f"https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs?per_page=100&page={page}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            runs = data.get("workflow_runs", [])
            if not runs:
                break
            done = False
            for r in runs:
                created_at = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
                if created_at < oct_start:
                    done = True
                    break
                oct_runs += 1
                started = dt.datetime.fromisoformat(r["run_started_at"].replace("Z", "+00:00")) if r.get("run_started_at") else created_at
                updated = dt.datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00")) if r.get("updated_at") else started
                dur = (updated - started).total_seconds()
                total_seconds += max(dur, 0)
            if done:
                break
            page += 1
            if page > 10:
                break

    minutes = int(total_seconds // 60)
    print(f"October 2026 Actions Runs: {oct_runs} runs, total estimated time: {minutes} minutes ({total_seconds:.0f}s)")
    print(f"Target: < 1,800 minutes/month. Current usage: ~{minutes} min.")

if __name__ == "__main__":
    main()
