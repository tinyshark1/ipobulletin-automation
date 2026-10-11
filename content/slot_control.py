"""
Slot lock and outcome reports shared by the three publishers (publishing guarantee):
L1 GitHub Actions (publish.yml), L2 the WordPress observer (ipob-publisher 1.4.0), L3 Google Cloud Run.

A slot is one IST hour ("2026-10-09T08"). Before writing, a layer asks WordPress for the slot:
    POST /wp-json/ipob-publisher/v1/slot-lock {slot, layer, ttl}   -> {granted, holder, reason}
and refuses to publish when another layer holds it (TTL ~15 min) or the slot already has a post, so two layers never
publish the same slot. At the end every layer reports why it did or didn't publish:
    POST /wp-json/ipob-publisher/v1/outcome {slot, layer, outcome, reason}
so the next layer knows what failed. Both need the WordPress application password (manage_options).

Fail-open: when the endpoints are missing (plugin < 1.4.0) or WordPress can't be reached, L1 publishes as before;
only one layer exists then. Never raises.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import urllib.error
import urllib.request
from typing import Callable, Dict, Optional, Tuple

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
LOCK_TTL = 15 * 60


def layer() -> str:
    return os.getenv("PUBLISH_LAYER") or "L1"


def slot_id(now: _dt.datetime = None) -> str:
    return (now or _dt.datetime.now(IST)).astimezone(IST).strftime("%Y-%m-%dT%H")


def _wp_auth() -> Tuple[str, Dict[str, str]]:
    try:
        from config import WP_URL
        from publisher.wp_client import get_auth_header
        return WP_URL.rstrip("/"), get_auth_header()
    except Exception:
        import base64
        url = (os.getenv("WORDPRESS_URL") or "https://ipobulletin.com").rstrip("/")
        user = os.getenv("WORDPRESS_USERNAME") or "Project2"
        pw = (os.getenv("WORDPRESS_APP_PASSWORD") or "").replace(" ", "")
        tok = base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")
        return url, {"Authorization": f"Basic {tok}", "User-Agent": "IPOBulletin-SlotControl/1.0"}


def _post(path: str, body: Dict) -> Dict:
    base, auth_headers = _wp_auth()
    req = urllib.request.Request(f"{base}/wp-json/ipob-publisher/v1/{path}", method="POST",
                                 data=json.dumps(body).encode(),
                                 headers={**auth_headers, "Content-Type": "application/json",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def acquire(slot: str = None, who: str = None, ttl: int = LOCK_TTL, post: Callable = None) -> Tuple[bool, str]:
    """(granted, reason). Fail-open on a missing endpoint or an unreachable site."""
    slot, who, post = slot or slot_id(), who or layer(), post or _post
    try:
        res = post("slot-lock", {"slot": slot, "layer": who, "ttl": ttl})
    except urllib.error.HTTPError as e:
        if e.code == 409:
            try:
                res = json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                res = {}
            return False, res.get("reason") or f"slot {slot} held by {res.get('holder') or 'another layer'}"
        return True, f"slot lock unavailable (HTTP {e.code}); publishing without a lock"
    except Exception as e:
        return True, f"slot lock unavailable ({type(e).__name__}); publishing without a lock"
    if res.get("granted"):
        return True, f"slot {slot} locked by {who}"
    return False, res.get("reason") or f"slot {slot} held by {res.get('holder') or 'another layer'}"


def report(outcome: str, reason: str = "", slot: str = None, who: str = None, post: Callable = None,
           extra: Optional[Dict] = None) -> bool:
    """Posts this layer's outcome for the slot; False when it couldn't be delivered (never raises)."""
    body = {"slot": slot or slot_id(), "layer": who or layer(), "outcome": outcome, "reason": (reason or "")[:300]}
    if extra:
        body.update(extra)
    try:
        (post or _post)("outcome", body)
        return True
    except Exception as e:
        print(f"[SLOT] outcome not sent to WordPress ({type(e).__name__})")
        return False
