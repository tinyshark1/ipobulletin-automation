"""
Publishing guarantee, layer L3: Google Cloud Run job (container image of main, cloud/Dockerfile). Cloud Scheduler starts
it at about :50 each hour from 07:50 to 22:50 IST. It is independent of GitHub at run time, so it covers GitHub
outages and an L2 (WordPress observer) failure.

1. Cheap check first, no model call: outside 07:00-23:00 IST, the slot already has a post, the daily cap is reached,
   or today's L3 token budget is used -> exit in seconds.
2. Otherwise runs the SAME pipeline (run_pipeline.py) in recovery mode with every gate (listed-company register, date
   grounding, freshness, quality gate) as layer L3: it takes the WordPress slot lock first, so it never double-posts
   with L1 / L2, and reports its outcome (with the tokens used) to WordPress.

Env (Secret Manager): WORDPRESS_URL, WORDPRESS_USERNAME, WORDPRESS_APP_PASSWORD. Vertex AI: VERTEX_PROJECT (+
VERTEX_LOCATION) with the job's service account, no API key. Optional: DAILY_POST_CAP (14), L3_DAILY_TOKEN_CAP
(150000), L3_MIN_MINUTE (40), L3_TOKENS_PER_ATTEMPT (15000).
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name) or default)
    except ValueError:
        return default


def wp_get(path: str, auth: bool = False):
    base = (os.getenv("WORDPRESS_URL") or "https://ipobulletin.com").rstrip("/")
    headers = {"Accept": "application/json", "User-Agent": "ipob-cloud-run"}
    if auth:
        tok = f"{os.getenv('WORDPRESS_USERNAME', '')}:{os.getenv('WORDPRESS_APP_PASSWORD', '').replace(' ', '')}"
        headers["Authorization"] = "Basic " + base64.b64encode(tok.encode()).decode()
    with urllib.request.urlopen(urllib.request.Request(f"{base}/wp-json/{path}", headers=headers), timeout=20) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def _utc(t: _dt.datetime) -> str:
    return t.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def tokens_used_today(outcomes: dict, day: str) -> int:
    """Sum of 'tokens=N' in today's L3 outcome reasons (ipob-publisher 1.4.0 GET /outcome)."""
    n = 0
    for slot, layers in (outcomes or {}).items():
        if str(slot).startswith(day):
            m = re.search(r"tokens=(\d+)", str(((layers or {}).get("L3") or {}).get("reason", "")))
            n += int(m.group(1)) if m else 0
    return n


def check(now: _dt.datetime, get: Callable = wp_get) -> tuple:
    """(run?, reason, generation attempts allowed). Cheap: a few REST reads, no model call."""
    now = now.astimezone(IST)
    if not 7 <= now.hour < 21 or (now.hour == 20 and now.minute > 30):
        return False, f"IST {now:%H:%M}: outside 07:00-20:30 window", 0
    slot_start = now.replace(minute=0, second=0, microsecond=0)
    if now.minute < _int("L3_MIN_MINUTE", 40):
        return False, f"IST {now:%H:%M}: too early in the slot (L1 / L2 still have time)", 0
    try:
        if get("wp/v2/posts?" + urllib.parse.urlencode({"after": _utc(slot_start), "per_page": 1, "_fields": "id"})):
            return False, f"slot {slot_start:%Y-%m-%dT%H} already has a post", 0
        today = get("wp/v2/posts?" + urllib.parse.urlencode(
            {"after": _utc(now.replace(hour=0, minute=0, second=0, microsecond=0)), "per_page": 100, "_fields": "id"}))
    except Exception as e:
        return False, f"WordPress not reachable ({type(e).__name__}); nothing to publish to", 0
    if len(today or []) >= _int("DAILY_POST_CAP", 14):
        return False, f"daily cap reached ({len(today)} posts today)", 0
    try:
        used = tokens_used_today(get("ipob-publisher/v1/outcome", auth=True), now.strftime("%Y-%m-%d"))
    except Exception:
        used = 0                                       # plugin < 1.4.0: no ledger; the per-run cap still applies
    left = _int("L3_DAILY_TOKEN_CAP", 150000) - used
    attempts = min(6, left // max(1, _int("L3_TOKENS_PER_ATTEMPT", 15000)))
    if attempts < 1:
        return False, f"L3 token budget for today used ({used} tokens)", 0
    return True, f"slot {slot_start:%Y-%m-%dT%H} is empty; {left} L3 tokens left today", attempts


def configure(attempts: int) -> None:
    """Environment for the pipeline as layer L3 (set before run_pipeline / config are imported)."""
    os.environ.update({
        "PUBLISH_LAYER": "L3", "RECOVERY_MODE": "on", "SKIP_GIT_SYNC": "1", "MAX_POSTS_PER_RUN": "1",
        "MAX_GENERATION_ATTEMPTS": str(attempts), "GITHUB_EVENT_NAME": "cloud-run", "FORCE_PUBLISH": "0",
        "PUBLISH_SOURCE": "cloud-scheduler", "PUBLISH_STATUS": "publish", "QUALITY_GATE": "on",
        "ALLOW_CLAUDE_FALLBACK": "off",
    })
    os.environ.setdefault("SCENE_IMAGES", "off")       # brand card image: no image-model cost in the backstop
    os.environ.setdefault("EMAIL_MODE", "digest")


def main(argv=None, now: Optional[_dt.datetime] = None, get: Callable = wp_get, run: Callable = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check-only", action="store_true", help="only print what the cheap check decides")
    a = ap.parse_args(argv)
    go, why, attempts = check(now or _dt.datetime.now(IST), get)
    print(f"[L3] {'running the pipeline' if go else 'nothing to do'}: {why}")
    if not go or a.check_only:
        return 0
    configure(attempts)
    if run is None:
        import run_pipeline
        run = run_pipeline.run
    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
