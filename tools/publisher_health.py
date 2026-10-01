"""
Publisher health: opens / updates / closes the GitHub issue "Publisher stalled" (GitHub emails the owner).

Stalled when the 2 most recent publish runs failed, or the newest post on the site is older than 3 hours.
Recovered (issue closed) when the latest run succeeded and the newest post is fresh.

    python3 tools/publisher_health.py --current success|failure   # end of each publish run (if: always())
    python3 tools/publisher_health.py                              # scheduled monitor (publish-monitor.yml)

Env: GITHUB_TOKEN (issues: write, actions: read), GITHUB_REPOSITORY, WORDPRESS_URL, optional RUN_URL.
Stdlib only, so the monitor needs no pip install. Never prints secrets.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import urllib.error
import urllib.request

TITLE = "Publisher stalled"
WORKFLOW = "publish.yml"
MAX_AGE_H = 3.0
FAIL_CONCLUSIONS = {"failure", "timed_out", "startup_failure"}


def _req(method: str, url: str, token: str = "", body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ipob-publisher-health"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read().decode() or "null")


class GitHub:
    def __init__(self, repo: str, token: str):
        self.base, self.token = f"https://api.github.com/repos/{repo}", token

    def runs(self, n: int = 5) -> list:
        d = _req("GET", f"{self.base}/actions/workflows/{WORKFLOW}/runs?status=completed&per_page={n}", self.token)
        return [{"conclusion": r.get("conclusion"), "url": r.get("html_url"), "number": r.get("run_number"),
                 "created": r.get("created_at")} for r in (d or {}).get("workflow_runs", [])]

    def open_issue(self):
        d = _req("GET", f"{self.base}/issues?state=open&per_page=50", self.token) or []
        return next((i for i in d if i.get("title") == TITLE and "pull_request" not in i), None)

    def create(self, body):
        return _req("POST", f"{self.base}/issues", self.token, {"title": TITLE, "body": body})

    def update(self, num, body):
        return _req("PATCH", f"{self.base}/issues/{num}", self.token, {"body": body})

    def comment(self, num, text):
        return _req("POST", f"{self.base}/issues/{num}/comments", self.token, {"body": text})

    def close(self, num):
        return _req("PATCH", f"{self.base}/issues/{num}", self.token, {"state": "closed", "state_reason": "completed"})


def newest_post(site: str):
    """(post id, link, age in hours) of the newest published post, or None when the site can't be read."""
    try:
        d = _req("GET", f"{site.rstrip('/')}/wp-json/wp/v2/posts?per_page=1&_fields=id,link,date_gmt")
        p = d[0]
        when = _dt.datetime.fromisoformat(p["date_gmt"]).replace(tzinfo=_dt.timezone.utc)
        return p["id"], p["link"], (_dt.datetime.now(_dt.timezone.utc) - when).total_seconds() / 3600
    except Exception as e:
        print(f"[HEALTH] newest post unavailable ({type(e).__name__})")
        return None


def assess(runs: list, current: str = "", run_url: str = "", post=None) -> dict:
    """runs: newest first (completed runs, not including the current one)."""
    seq = ([{"conclusion": current, "url": run_url}] if current else []) + list(runs)
    fails = 0
    for r in seq:
        if r["conclusion"] in FAIL_CONCLUSIONS:
            fails += 1
        elif r["conclusion"] == "success":
            break
    latest_ok = bool(seq) and seq[0]["conclusion"] == "success"
    stale = post is not None and post[2] > MAX_AGE_H
    reasons = []
    if fails >= 2:
        reasons.append(f"{fails} publish runs in a row failed")
    if stale:
        reasons.append(f"newest post is {post[2]:.1f} h old (limit {MAX_AGE_H:.0f} h)")
    return {"stalled": bool(reasons), "recovered": latest_ok and not stale, "reasons": reasons,
            "failed_runs": [r for r in seq[:fails] if r.get("url")], "fails": fails}


def body(a: dict, post) -> str:
    now = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %H:%M IST")
    lines = [f"**The publisher looks stalled** (checked {now}).", ""]
    lines += [f"- {r}" for r in a["reasons"]]
    if a["failed_runs"]:
        lines += ["", "Failed runs:"] + [f"- {r['url']}" for r in a["failed_runs"]]
    if post:
        lines += ["", f"Newest post: {post[1]} (ID {post[0]}, {post[2]:.1f} h ago)"]
    lines += ["", "This issue updates itself and closes automatically after the next successful run.",
              "Check https://www.githubstatus.com if the runs failed before starting (runner not acquired)."]
    return "\n".join(lines)


def main(argv=None, gh=None, post_fn=newest_post) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--current", choices=["success", "failure", ""], default="",
                    help="status of the publish run calling this (end-of-run step)")
    args = ap.parse_args(argv)
    repo, token = os.getenv("GITHUB_REPOSITORY", ""), os.getenv("GITHUB_TOKEN", "")
    if gh is None:
        if not (repo and token):
            print("[HEALTH] GITHUB_REPOSITORY / GITHUB_TOKEN missing; skipped")
            return 0
        gh = GitHub(repo, token)
    try:
        runs = gh.runs(6)
        if args.current:                               # the calling run is not completed yet: drop it if listed
            cur = os.getenv("GITHUB_RUN_NUMBER", "")
            runs = [r for r in runs if str(r.get("number")) != cur]
        post = post_fn(os.getenv("WORDPRESS_URL") or "https://ipobulletin.com")
        a = assess(runs, args.current, os.getenv("RUN_URL", ""), post)
        issue = gh.open_issue()
        if a["stalled"]:
            text = body(a, post)
            if issue:
                gh.update(issue["number"], text)
                print(f"[HEALTH] stalled: updated issue #{issue['number']}")
            else:
                created = gh.create(text)
                print(f"[HEALTH] stalled: opened issue #{(created or {}).get('number')}")
        elif a["recovered"] and issue:
            gh.comment(issue["number"], "Recovered: the latest publish run succeeded and new posts are going out. Closing.")
            gh.close(issue["number"])
            print(f"[HEALTH] recovered: closed issue #{issue['number']}")
        else:
            print(f"[HEALTH] ok ({a['fails']} recent failure(s)" + (f", newest post {post[2]:.1f} h old)" if post else ")"))
    except urllib.error.HTTPError as e:
        print(f"[HEALTH] GitHub API error {e.code}; skipped")
    except Exception as e:
        print(f"[HEALTH] skipped ({type(e).__name__})")
    return 0                                           # never fails the calling job


if __name__ == "__main__":
    sys.exit(main())
