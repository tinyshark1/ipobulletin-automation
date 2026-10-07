"""
Duplicate-post merge (owner approval required): applies the approved keep -> redirect-from list from
data/duplicate_merges.json through ipob-hubs 1.2.1 (/wp-json/ipob/v1/post-merges). Each duplicate is set to
DRAFT (never deleted) and its old URL 301-redirects to the kept post. Default is a dry run that changes nothing.
Every result is appended to data/duplicate_merge_log.jsonl.

    python tools/merge_duplicates.py                 # dry run (validates on the site, changes nothing)
    python tools/merge_duplicates.py --execute       # apply (only after the owner approved the list)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PLAN = ROOT / "data" / "duplicate_merges.json"
LOG = ROOT / "data" / "duplicate_merge_log.jsonl"


def load_plan(path: Path = PLAN) -> list:
    groups = json.loads(path.read_text(encoding="utf-8"))["groups"]
    seen = set()
    for g in groups:
        ids = [int(g["keep"])] + [int(i) for i in g["from"]]
        if len(set(ids)) != len(ids) or seen & set(ids):
            raise ValueError(f"post listed twice in the plan: group keep={g['keep']}")
        seen |= set(ids)
    return [{"keep": int(g["keep"]), "from": [int(i) for i in g["from"]]} for g in groups]


def post_merges(groups: list, dry_run: bool, post=None) -> dict:
    if post is None:
        from config import WP_URL
        from publisher.wp_client import get_auth_header

        def post(body):
            req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/ipob/v1/post-merges",
                                         data=json.dumps(body).encode(), method="POST",
                                         headers={**get_auth_header(), "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
    return post({"merges": groups, "dry_run": dry_run})


def report(res: dict) -> str:
    mode = "dry run, nothing changed" if res.get("dry_run") else "executed"
    lines = [f"## Duplicate-post merge ({mode})", "", "| Keep | Merged (draft + 301) | Skipped |", "|---:|---|---|"]
    n = 0
    for g in res.get("groups", []):
        merged = ", ".join(f"#{m['id']}" for m in g.get("merged", [])) or "-"
        skipped = ", ".join(f"#{s['id']} ({s['reason']})" for s in g.get("skipped", [])) or g.get("error", "-")
        n += len(g.get("merged", []))
        lines.append(f"| #{g.get('keep')} | {merged} | {skipped} |")
    lines.insert(2, f"{n} post(s) {'would be' if res.get('dry_run') else 'were'} merged.")
    lines.insert(3, "")
    return "\n".join(lines) + "\n"


def main(argv=None, post=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--plan", default=str(PLAN))
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)
    if args.execute and json.loads(Path(args.plan).read_text(encoding="utf-8")).get("status") == "proposed":
        print(f"[REFUSED] {args.plan} is a proposal (status: proposed). Owner approval first: set status to 'approved'.")
        return 1
    groups = load_plan(Path(args.plan))
    res = post_merges(groups, not args.execute, post)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                            "mode": "execute" if args.execute else "dry-run", "result": res}) + "\n")
    text = report(res)
    print(text)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    return 0 if all("error" not in g for g in res.get("groups", [])) else 1


if __name__ == "__main__":
    sys.exit(main())
