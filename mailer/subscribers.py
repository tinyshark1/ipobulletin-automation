"""
Subscriber list. Source of truth is WordPress: the theme's GET /wp-json/ipob/v1/subscribers (sign-ups from
the homepage box). People who unsubscribe through our links, and addresses that bounced (ipob-mail >= 1.2.1, fed by
tools/process_bounces.py), are kept by the ipob-mail plugin as SHA-256 hashes and exposed at
GET /wp-json/ipob/v1/mail-suppressions; they are always removed before sending.
If either list can't be read, active_subscribers() returns None and callers send nothing.
Per-reader choices (Morning Brief / IPO alerts / Sunday roundup) come from GET /wp-json/ipob/v1/mail-prefs
(hashed, ipob-mail >= 1.1.0); audience(kind) applies them. Without that endpoint everyone gets the defaults
(Morning Brief only).
Addresses are held in memory only: never printed, logged or written to disk.
"""
import json
import re
import urllib.request

from mailer import links, settings

_EMAIL_RE = re.compile(r"^[^@\s<>\"',;]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _get_json(path: str):
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}", headers=settings.wp_auth_header())
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def valid_email(value: str) -> bool:
    return bool(value) and len(value) <= 254 and bool(_EMAIL_RE.match(value))


def parse_subscribers(data) -> list:
    rows = data.get("subscribers", []) if isinstance(data, dict) else data if isinstance(data, list) else []
    out = []
    for row in rows:
        email = row.get("email") if isinstance(row, dict) else row
        if isinstance(email, str):
            email = links.normalise(email)
            if valid_email(email) and email not in out:
                out.append(email)
    return out


def parse_suppressions(data) -> set:
    hashes = data.get("hashes", []) if isinstance(data, dict) else []
    return {h.lower() for h in hashes if isinstance(h, str) and re.fullmatch(r"[0-9a-fA-F]{64}", h)}


def filter_active(emails, suppressed_hashes) -> list:
    return [e for e in emails if links.email_hash(e) not in suppressed_hashes]


def active_subscribers():
    """List of addresses to mail, or None when the subscriber or unsubscribe list is unavailable."""
    try:
        emails = parse_subscribers(_get_json("ipob/v1/subscribers"))
    except Exception as e:
        print(f"[MAIL] subscriber list unavailable ({type(e).__name__}); sending nothing")
        return None
    try:
        suppressed = parse_suppressions(_get_json("ipob/v1/mail-suppressions"))
    except Exception as e:
        print(f"[MAIL] unsubscribe list unavailable ({type(e).__name__}; is the ipob-mail plugin active?); "
              "sending nothing")
        return None
    active = filter_active(emails, suppressed)
    print(f"[MAIL] subscribers: {len(emails)} total, {len(emails) - len(active)} inactive (unsubscribed or bounced), "
          f"{len(active)} active")
    return active


DEFAULT_PREFS = {"brief": True, "alerts": False, "weekly": False}


def parse_prefs(data):
    """(defaults, {hash: {kind: bool}}) from the mail-prefs payload; plugin defaults win over ours."""
    defaults = dict(DEFAULT_PREFS)
    prefs = {}
    if isinstance(data, dict):
        if isinstance(data.get("defaults"), dict):
            defaults.update({k: bool(v) for k, v in data["defaults"].items() if k in DEFAULT_PREFS})
        if isinstance(data.get("prefs"), dict):
            for h, row in data["prefs"].items():
                if isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) and isinstance(row, dict):
                    prefs[h] = {k: bool(v) for k, v in row.items() if k in DEFAULT_PREFS}
    return defaults, prefs


def wants(email: str, kind: str, defaults: dict, prefs: dict) -> bool:
    return prefs.get(links.email_hash(email), {}).get(kind, defaults.get(kind, False))


def audience(kind: str):
    """Active subscribers who chose `kind` (brief | alerts | weekly), or None when the lists are unavailable."""
    active = active_subscribers()
    if active is None:
        return None
    try:
        defaults, prefs = parse_prefs(_get_json("ipob/v1/mail-prefs"))
    except Exception as e:
        print(f"[MAIL] preferences unavailable ({type(e).__name__}); using defaults (Morning Brief only)")
        defaults, prefs = dict(DEFAULT_PREFS), {}
    chosen = [e for e in active if wants(e, kind, defaults, prefs)]
    print(f"[MAIL] audience {kind}: {len(chosen)} of {len(active)} active subscribers")
    return chosen
