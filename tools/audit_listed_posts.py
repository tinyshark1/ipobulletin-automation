"""
Daily listed-company self-audit (work order A6). Refreshes the official register (research/listed_register.py),
then re-checks every published IPO post against it: a post that presented an already-listed company as an
upcoming IPO / DRHP (listed more than 7 days before the post), or a listing-day story published outside the
7 days after the real listing date, is moved to DRAFT (never deleted) and the owner gets the list by email
(DIGEST_PREVIEW_TO) and in the GitHub issue "Listed-company audit". A register older than 3 days opens the
issue "Listed-company register stale". Logs counts and post IDs only.

    python tools/audit_listed_posts.py --dry-run      # report only
    python tools/audit_listed_posts.py                # move mismatches to draft (scheduled run)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quality import publish_rules as rules  # noqa: E402
from research import listed_register as L  # noqa: E402

LOG = ROOT / "data" / "listed_audit_log.jsonl"
MAX_PER_RUN = 60
IPO_CATEGORY_RE = re.compile(r"ipo|listing|gmp|allotment|sme", re.I)


def _title(p: Dict) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))).strip()


def _wp_get(path: str):
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/{path}", headers={**get_auth_header(), "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def _wp_draft(post_id: int) -> bool:
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/wp/v2/posts/{int(post_id)}",
                                 data=json.dumps({"status": "draft"}).encode(), method="POST",
                                 headers={**get_auth_header(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8")).get("status") == "draft"


def fetch_posts(get: Callable[[str], object]) -> List[Dict]:
    cats = {c["id"]: c.get("name", "") for c in (get("wp/v2/categories?per_page=100&_fields=id,name") or [])}
    out, page = [], 1
    while True:
        try:
            batch = get(f"wp/v2/posts?status=publish&per_page=100&page={page}&_fields=id,date,link,title,categories")
        except Exception as e:
            if page > 1 and "400" in str(e):
                break
            raise
        if not batch:
            break
        for p in batch:
            p["category_names"] = [cats.get(c, "") for c in p.get("categories") or []]
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def mismatches(posts: List[Dict], reg: Optional[Dict] = None) -> List[Dict]:
    """Posts that break the listed-company rules as of their own publish date."""
    found = []
    for p in posts:
        title = _title(p)
        cats = p.get("category_names") or []
        if not (any(IPO_CATEGORY_RE.search(c) for c in cats) or rules.IPO_CLAIM_RE.search(title)
                or rules.LISTING_DAY_RE.search(title)):
            continue
        day = _dt.date.fromisoformat(str(p.get("date", ""))[:10])
        cat = "IPO News & Analysis" if "IPO News & Analysis" in cats else (cats[0] if cats else "")
        ok, why = rules.check_not_already_listed(title, "", "", cat, today=day, reg=reg)
        if not ok:
            found.append({"id": p["id"], "title": title, "link": p.get("link", ""), "date": str(p.get("date", ""))[:10],
                          "reason": why})
    return found


def report(found: List[Dict], drafted: List[int], dry: bool) -> str:
    verb = "would be moved" if dry else "moved"
    lines = [f"## Listed-company audit ({'dry run' if dry else 'executed'})", "",
             f"{len(found)} published post(s) break the listed-company rule; {len(drafted) if not dry else len(found)} {verb} to draft (nothing deleted).", ""]
    if found:
        lines += ["| Post | Published | Title | Why |", "|---:|---|---|---|"]
        for f in found:
            lines.append(f"| #{f['id']} | {f['date']} | {f['title'][:80]} | {f['reason'][:140]} |")
    return "\n".join(lines) + "\n"


def notify(subject: str, body_md: str, issue_title: str) -> None:
    """Email the owner (DIGEST_PREVIEW_TO) and open / update a GitHub issue (GitHub emails the owner too)."""
    try:
        from mailer.send import Message, get_sender, send_all
        to = [a.strip() for a in (os.getenv("DIGEST_PREVIEW_TO") or "").split(",") if a.strip()]
        sender = get_sender() if to else None
        if sender:
            html_body = "<pre style='font-family:monospace;white-space:pre-wrap'>" + html.escape(body_md) + "</pre>"
            send_all([Message(a, subject, html_body, body_md) for a in to], sender, label="audit alert")
    except Exception as e:
        print(f"[AUDIT] owner email not sent ({type(e).__name__})")
    repo, token = os.getenv("GITHUB_REPOSITORY", ""), os.getenv("GITHUB_TOKEN", "")
    if not (repo and token):
        return
    try:
        def call(method, url, body=None):
            req = urllib.request.Request(f"https://api.github.com/repos/{repo}{url}", method=method,
                                         data=json.dumps(body).encode() if body else None,
                                         headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode() or "null")
        issues = call("GET", "/issues?state=open&per_page=50") or []
        hit = next((i for i in issues if i.get("title") == issue_title and "pull_request" not in i), None)
        if hit:
            call("POST", f"/issues/{hit['number']}/comments", {"body": body_md})
        else:
            call("POST", "/issues", {"title": issue_title, "body": body_md})
    except Exception as e:
        print(f"[AUDIT] issue not updated ({type(e).__name__})")


def main(argv=None, get=None, draft=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-refresh", action="store_true")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)
    reg = L.load() if args.skip_refresh else L.refresh()
    age = L.stale_days(reg)
    print(f"[AUDIT] register: {len(reg.get('companies', []))} companies, oldest source {age} day(s) old")
    if age is None or age > L.STALE_ALERT_DAYS:
        notify("IPO Bulletin: listed-company register is stale",
               f"The NSE / BSE listed-company register could not be refreshed for {age if age is not None else 'an unknown number of'} day(s).\n\n"
               + json.dumps(reg.get("sources", {}), indent=1), "Listed-company register stale")
    posts = fetch_posts(get or _wp_get)
    found = mismatches(posts, reg)
    drafted = []
    if not args.dry_run:
        for f in found[:MAX_PER_RUN]:
            try:
                if (draft or _wp_draft)(f["id"]):
                    drafted.append(f["id"])
            except Exception as e:
                print(f"[AUDIT] post {f['id']}: not moved ({type(e).__name__})")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": _dt.datetime.now(rules.IST).isoformat(timespec="seconds"), "checked": len(posts),
                             "mismatches": [{"id": f["id"], "reason": f["reason"]} for f in found],
                             "drafted": drafted, "dry_run": args.dry_run}, ensure_ascii=False) + "\n")
    text = report(found, drafted, args.dry_run)
    print(f"[AUDIT] checked {len(posts)} published post(s); {len(found)} mismatch(es); {len(drafted)} moved to draft")
    print(text)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    if found and not args.dry_run:
        notify(f"IPO Bulletin: {len(drafted)} post(s) moved to draft by the listed-company audit", text,
               "Listed-company audit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
