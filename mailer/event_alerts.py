"""
Opt-in IPO alerts: one short email per run listing today's new events of the chosen kinds:
  opens      an IPO opens for subscription today
  allotment  allotment is out today
  listing    an IPO lists today
Data comes from mailer.brief.todays_events (api.ipobulletin.com, then the exchange feed). Only readers who
ticked "IPO alerts" on the preferences page get them, never more than 3 a day (enforced with the ipob-mail
alert log), and an event is never sent twice (the log keeps today's event keys).
"""
from __future__ import annotations

import datetime as _dt
import json
import urllib.request
from typing import Dict, List, Optional

from mailer import brief as mb
from mailer import links, render, settings

KIND_EVENT = {"opens": "Opens", "allotment": "Allotment", "listing": "Lists"}
DAILY_LIMIT = 3
SENTENCE = {
    "Opens": "{name} IPO opens for subscription today.",
    "Allotment": "Allotment for the {name} IPO is out today. You can check your status on the registrar's website.",
    "Lists": "{name} IPO lists on the exchanges today.",
}
SHORT = {"Opens": "opens today", "Allotment": "allotment out", "Lists": "lists today"}


def event_key(e: Dict, date: _dt.date) -> str:
    return f"{date.isoformat()}:{e['event'].lower()}:{e['slug']}"


def collect(kinds: List[str], now: Optional[_dt.datetime] = None, fetch=None) -> Dict:
    fetch = fetch or mb.ltd.http_get_json
    now = (now or _dt.datetime.now(mb.IST)).astimezone(mb.IST)
    today = now.date()
    campaign = "ipo-alert-" + today.isoformat()
    wanted = {KIND_EVENT[k] for k in kinds if k in KIND_EVENT}
    events = [e for e in mb.todays_events(fetch, today) if e["event"] in wanted]
    hubs = mb.existing_hubs(fetch, [e["slug"] for e in events])
    calendar = links.with_utm(f"{settings.SITE_URL}/upcoming-ipos/", campaign)
    for e in events:
        e["key"] = event_key(e, today)
        e["sentence"] = SENTENCE[e["event"]].format(name=e["name"])
        e["url"] = links.with_utm(hubs[e["slug"]], campaign) if e["slug"] in hubs else calendar
    return {"date": today, "campaign": campaign, "events": events, "calendar_url": calendar}


def subject(events: List[Dict]) -> str:
    if len(events) == 1:
        e = events[0]
        return f"{e['name']} IPO {SHORT[e['event']]}"
    parts = [f"{e['name']} {SHORT[e['event']]}" for e in events[:2]]
    more = len(events) - 2
    return "IPO alert: " + ", ".join(parts) + (f" and {more} more" if more > 0 else "")


def render_alert(alert: Dict, events: List[Dict], email: str, secret: str = None, site: str = None) -> tuple:
    subj = render.clean_text(subject(events), 120)
    pre = " · ".join(e["sentence"] for e in events)
    ctx = render.base_context(email, subj, pre, "IPO alert", secret, site)
    ctx.update({"events": events, "calendar_url": alert["calendar_url"],
                "date_label": alert["date"].strftime("%A, %-d %B %Y")})
    html_out, text_out = render.render("event_alert", ctx)
    return subj, html_out, text_out


# ---- ipob-mail alert log (WordPress) --------------------------------------------------------------------
def _wp(path: str, payload: Optional[dict] = None):
    headers = {"Accept": "application/json", **settings.wp_auth_header()}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}", data=data, headers=headers,
                                 method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def read_log(date: _dt.date) -> Optional[Dict]:
    try:
        log = _wp(f"ipob/v1/mail-alert-log?date={date.isoformat()}")
    except Exception as e:
        print(f"[ALERTS] alert log unavailable ({type(e).__name__})")
        return None
    counts = log.get("counts") if isinstance(log.get("counts"), dict) else {}
    return {"events": set(log.get("events") or []), "counts": counts,
            "limit": int(log.get("limit") or DAILY_LIMIT)}


def write_log(date: _dt.date, event_keys: List[str], hashes: List[str]) -> bool:
    try:
        _wp("ipob/v1/mail-alert-log", {"date": date.isoformat(), "events": event_keys, "hashes": hashes})
        return True
    except Exception as e:
        print(f"[ALERTS] could not update the alert log ({type(e).__name__})")
        return False
