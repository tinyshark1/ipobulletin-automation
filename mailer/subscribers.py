"""
Subscriber list. Source of truth is WordPress: the theme's GET /wp-json/ipob/v1/subscribers (sign-ups from
the homepage box). People who unsubscribe through our links are kept by the ipob-mail plugin as SHA-256
hashes and exposed at GET /wp-json/ipob/v1/mail-suppressions; they are always removed before sending.
If either list can't be read, active_subscribers() returns None and callers send nothing.
Addresses are held in memory only: never printed, logged or written to disk.
"""
import json
import re
import urllib.request

from mailer import links, settings

_EMAIL_RE = re.compile(r"^[^@\s<>\"',;]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _get_json(path: str):
    from publisher.wp_client import get_auth_header
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}", headers=get_auth_header())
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
    print(f"[MAIL] subscribers: {len(emails)} total, {len(emails) - len(active)} unsubscribed, {len(active)} active")
    return active
