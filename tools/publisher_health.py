"""
Publisher health: opens / updates / closes the GitHub issue "Publisher stalled" (GitHub emails the owner).

Unhealthy when the 2 most recent publish runs failed, when no post went out for more than 3 h inside the
publishing window (07:00-21:00 IST; the night gap is normal; PUBLISH_STALE_HOURS overrides the 3 h), or when
more than DAILY_POST_CAP + CAP_EXEMPT_PER_DAY (14 + 2 = 16) posts went out in one IST day.
Recovered (issue closed) when the latest run succeeded and the newest post is fresh.

    python3 tools/publisher_health.py --current success|failure   # end of each publish run (if: always())
    python3 tools/publisher_health.py                              # scheduled monitor (publish-monitor.yml)

Escalation (publishing guarantee, item 4): the first time a gap is seen (keyed by the newest post's ID) the owner
also gets one email from news@ (mailer/, stdlib) with the reasons and the last 3 run outcomes
(h-a-exchange/tracker.json); the issue body carries the marker, so later checks of the same gap don't email again.

Env: GITHUB_TOKEN (issues: write, actions: read), GITHUB_REPOSITORY, WORDPRESS_URL, optional RUN_URL;
email: NEWS_SMTP_PASSWORD and OWNER_ALERT_TO (falls back to DIGEST_PREVIEW_TO).
Stdlib only, so the monitor needs no pip install. Never prints secrets or addresses.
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
MAX_AGE_H = 3.0                 # max gap between posts inside the publishing window
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
WINDOW = (7, 21)                # IST hours, same as content/publish_pace.py
MISSED_SLOT_MINUTES = 90        # publishing guarantee: no post for 90 min inside the window while under the cap


def missed_slot_minutes() -> int:
    try:
        return max(30, int(os.getenv("MISSED_SLOT_MINUTES") or MISSED_SLOT_MINUTES))
    except ValueError:
        return MISSED_SLOT_MINUTES


def daily_cap() -> int:
    try:
        return int(os.getenv("DAILY_POST_CAP") or 14)
    except ValueError:
        return 14


def max_age_hours() -> float:
    try:
        return max(1.0, float(os.getenv("PUBLISH_STALE_HOURS") or MAX_AGE_H))
    except ValueError:
        return MAX_AGE_H


def max_per_day() -> int:
    try:
        return int(os.getenv("DAILY_POST_CAP") or 14) + int(os.getenv("CAP_EXEMPT_PER_DAY") or 2)
    except ValueError:
        return 16


def window_age_hours(age_h: float, now: _dt.datetime = None) -> float:
    """Hours without a post that count: only time inside today's 07:00-21:00 IST window."""
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    if not (WINDOW[0] <= now.hour < WINDOW[1]) or (now.hour == 20 and now.minute > 30):
        return 0.0
    since_open = (now - now.replace(hour=WINDOW[0], minute=0, second=0, microsecond=0)).total_seconds() / 3600
    return min(age_h, since_open)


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


def posts_today(site: str, now: _dt.datetime = None):
    """Posts published since IST midnight (up to 100), or None when the site can't be read."""
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    after = now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(_dt.timezone.utc)
    try:
        d = _req("GET", f"{site.rstrip('/')}/wp-json/wp/v2/posts?per_page=100&_fields=id"
                        f"&after={after.strftime('%Y-%m-%dT%H:%M:%S')}")
        return len(d)
    except Exception as e:
        print(f"[HEALTH] posts today unavailable ({type(e).__name__})")
        return None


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


def assess(runs: list, current: str = "", run_url: str = "", post=None, now: _dt.datetime = None,
           today: int = None) -> dict:
    """runs: newest first (completed runs, not including the current one)."""
    seq = ([{"conclusion": current, "url": run_url}] if current else []) + list(runs)
    fails = 0
    for r in seq:
        if r["conclusion"] in FAIL_CONCLUSIONS:
            fails += 1
        elif r["conclusion"] == "success":
            break
    latest_ok = bool(seq) and seq[0]["conclusion"] == "success"
    limit = max_age_hours()
    gap = window_age_hours(post[2], now) if post is not None else 0.0
    stale = gap > limit
    too_many = today is not None and today > max_per_day()
    missed = (not stale and post is not None and gap * 60 > missed_slot_minutes()
              and (today is None or today < daily_cap()))
    reasons = []
    if fails >= 2:
        reasons.append(f"{fails} publish runs in a row failed")
    if stale:
        reasons.append(f"no post for {gap:.1f} h inside {WINDOW[0]:02d}:00-{WINDOW[1]:02d}:00 IST (limit {limit:.0f} h); newest post is "
                       f"{post[2]:.1f} h old")
    if missed:
        reasons.append(f"missed slot: no post for {gap * 60:.0f} min inside {WINDOW[0]:02d}:00-{WINDOW[1]:02d}:00 IST while today's count "
                       f"({today if today is not None else 'unknown'}) is below the cap of {daily_cap()}")
    if too_many:
        reasons.append(f"{today} posts today (IST), more than the {max_per_day()} allowed")
    return {"stalled": bool(reasons), "recovered": latest_ok and not stale and not too_many and not missed,
            "reasons": reasons,
            "failed_runs": [r for r in seq[:fails] if r.get("url")], "fails": fails}


def gap_key(post) -> str:
    return str(post[0]) if post else "unknown"


def marker(key: str) -> str:
    return f"<!-- ipob-alert-gap:{key} -->"


def last_outcomes(n: int = 3) -> list:
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        from content.run_outcome import summary_lines
        return summary_lines(n)
    except Exception:
        return []


def send_owner_email(subject: str, text: str) -> bool:
    """One email to the owner from news@; False when not configured or not sent (never raises)."""
    to = [a.strip() for a in (os.getenv("OWNER_ALERT_TO") or os.getenv("DIGEST_PREVIEW_TO") or "").split(",")
          if a.strip()]
    if not to or not os.getenv("NEWS_SMTP_PASSWORD"):
        print("[HEALTH] owner email not configured; issue only")
        return False
    try:
        import html as _html
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        from mailer.send import Message, get_sender, send_all
        sender = get_sender()
        html_body = "<pre style='font-family:monospace;white-space:pre-wrap'>" + _html.escape(text) + "</pre>"
        res = send_all([Message(a, subject, html_body, text) for a in to], sender, label="publisher alert")
        return bool((res or {}).get("sent"))
    except Exception as e:
        print(f"[HEALTH] owner email not sent ({type(e).__name__})")
        return False


def body(a: dict, post) -> str:
    now = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %H:%M IST")
    lines = [f"**The publisher looks stalled** (checked {now}).", ""]
    lines += [f"- {r}" for r in a["reasons"]]
    if a["failed_runs"]:
        lines += ["", "Failed runs:"] + [f"- {r['url']}" for r in a["failed_runs"]]
    if post:
        lines += ["", f"Newest post: {post[1]} (ID {post[0]}, {post[2]:.1f} h ago)"]
    outs = last_outcomes(3)
    if outs:
        lines += ["", "Last 3 publish runs:"] + [f"- {o}" for o in outs]
    lines += ["", "This issue updates itself and closes automatically after the next successful run.",
              "Check https://www.githubstatus.com if the runs failed before starting (runner not acquired)."]
    return "\n".join(lines)


def main(argv=None, gh=None, post_fn=newest_post, count_fn=posts_today) -> int:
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
        site = os.getenv("WORDPRESS_URL") or "https://ipobulletin.com"
        post = post_fn(site)
        a = assess(runs, args.current, os.getenv("RUN_URL", ""), post, today=count_fn(site))
        issue = gh.open_issue()
        if a["stalled"]:
            text = body(a, post)
            key = gap_key(post)
            alerted = bool(issue) and marker(key) in (issue.get("body") or "")
            if not alerted:
                sent = send_owner_email("IPO Bulletin: publishing has stopped", text)
                print(f"[HEALTH] owner alert for gap after post {key}: {'emailed' if sent else 'issue only'}")
            text += "\n\n" + marker(key)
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
