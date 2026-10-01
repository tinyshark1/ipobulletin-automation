"""
Win-back: subscribers with no open, click or "Keep" in 60 days get one "Still want these?" email with a one-click
"Keep me subscribed" button. No response within 14 days -> paused (inactive, reversible: the Keep link or
"Subscribe again" on the preferences page restarts emails). Nothing is deleted.

Signals come from ipob-mail 1.5.0 (/mail-activity: last click / open per rid, never addresses). Nobody is asked
until tracking has run for 60 days and the reader has been subscribed for 60 days (welcome-series first-seen
date, else the tracking start).
"""
from __future__ import annotations

import datetime as _dt
from typing import Dict, List, Tuple

from mailer import links, render

INACTIVE_DAYS = 60
GRACE_DAYS = 14
MAX_PER_RUN = 300
SUBJECT = "Still want IPO Bulletin emails?"
DAY = 86400


def select(now: float, active: List[str], activity: Dict, welcome_rows: Dict, winback: Dict) -> Tuple[List[str], List[str]]:
    """(addresses to send the win-back email to, hashes to pause)."""
    since = int(activity.get("since") or 0)
    last = activity.get("last") or {}
    sent, paused = winback.get("sent") or {}, winback.get("paused") or {}
    cutoff = now - INACTIVE_DAYS * DAY
    to_send = []
    if since and since <= cutoff:
        for e in active:
            h = links.email_hash(e)
            if h in sent or h in paused or int(last.get(h[:24], 0)) >= cutoff:
                continue
            first = (welcome_rows.get(h) or {}).get("first") or ""
            try:
                joined = _dt.datetime.fromisoformat(first).replace(tzinfo=_dt.timezone.utc).timestamp() if first else since
            except ValueError:
                joined = since
            if joined <= cutoff:
                to_send.append(e)
    to_pause = [h for h, ts in sent.items()
                if int(ts) <= now - GRACE_DAYS * DAY and int(last.get(h[:24], 0)) < int(ts)]
    return to_send[:MAX_PER_RUN], to_pause


def render_winback(email: str, secret: str = None, site: str = None) -> tuple:
    ctx = render.base_context(email, SUBJECT, "One click keeps your emails coming. Otherwise we'll pause them in 14 days.",
                              "Still there?", secret, site)
    ctx["keep_url"] = links.keep_url(email, secret, site)
    ctx["grace_days"] = GRACE_DAYS
    html_out, text_out = render.render("winback", ctx)
    return SUBJECT, html_out, text_out
