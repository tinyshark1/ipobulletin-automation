import subprocess
import urllib.request
import json
import datetime as dt
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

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

    # 1. Check published posts today
    con = sqlite3.connect("data/published.db")
    cur = con.cursor()
    today_str = dt.datetime.now().strftime("%Y-%m-%d")
    cur.execute("SELECT id, title, wp_post_id, published_at, status FROM published_articles WHERE published_at LIKE ? ORDER BY id DESC", (f"{today_str}%",))
    today_posts = cur.fetchall()
    con.close()
    print(f"=== POSTS PUBLISHED TODAY ({today_str}) ===")
    print(f"Total published today: {len(today_posts)} / target 10")
    for p in today_posts:
        print(f"- Post #{p[2]} (ID {p[0]}): {p[1]} [{p[4]}] at {p[3]}")

    # 2. Check recent Actions runs
    req = urllib.request.Request("https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/runs?per_page=20",
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            runs_data = json.loads(resp.read().decode("utf-8"))
            runs = runs_data.get("workflow_runs", [])
            print(f"\n=== RECENT ACTIONS RUNS ({len(runs)} inspected) ===")
            for r in runs[:15]:
                print(f"  {r.get('name')}: event={r.get('event')}, branch={r.get('head_branch')}, status={r.get('status')}, conclusion={r.get('conclusion')} -> {r.get('html_url')}")
    except Exception as e:
        print(f"Error checking Actions runs: {e}")

if __name__ == "__main__":
    main()
