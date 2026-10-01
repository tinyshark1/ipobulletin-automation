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
BOARDS = ("all", "mainboard", "sme")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,190}-ipo$")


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


def parse_boards(data) -> dict:
    """{hash: 'mainboard' | 'sme'} for readers who limited IPO alerts to one board (ipob-mail >= 1.3.0)."""
    out = {}
    rows = data.get("prefs") if isinstance(data, dict) else None
    for h, row in (rows or {}).items() if isinstance(rows, dict) else []:
        if isinstance(row, dict) and row.get("board") in ("mainboard", "sme") and re.fullmatch(r"[0-9a-f]{64}", str(h)):
            out[h] = row["board"]
    return out


def parse_follows(data) -> dict:
    """{email: {ipo slug, …}} from GET /ipob/v1/mail-follows (confirmed follows only)."""
    out = {}
    rows = data.get("follows", []) if isinstance(data, dict) else []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("email"), str):
            continue
        email = links.normalise(row["email"])
        slugs = {s for s in row.get("ipos") or [] if isinstance(s, str) and _SLUG_RE.match(s)}
        if valid_email(email) and slugs:
            out.setdefault(email, set()).update(slugs)
    return out


def wants(email: str, kind: str, defaults: dict, prefs: dict) -> bool:
    return prefs.get(links.email_hash(email), {}).get(kind, defaults.get(kind, False))


def _prefs_payload():
    try:
        return _get_json("ipob/v1/mail-prefs")
    except Exception as e:
        print(f"[MAIL] preferences unavailable ({type(e).__name__}); using defaults (Morning Brief only)")
        return None


def _followers(suppressed: set) -> dict:
    """Confirmed followers who are not unsubscribed or bounced; {} when the endpoint is missing (ipob-mail < 1.3.0)."""
    try:
        follows = parse_follows(_get_json("ipob/v1/mail-follows"))
    except Exception as e:
        print(f"[MAIL] follows unavailable ({type(e).__name__}; ipob-mail 1.3.0 not active?); no follow alerts")
        return {}
    return {e: s for e, s in follows.items() if links.email_hash(e) not in suppressed}


def _suppressed():
    try:
        return parse_suppressions(_get_json("ipob/v1/mail-suppressions"))
    except Exception:
        return None


def audience(kind: str):
    """Active subscribers who chose `kind` (brief | alerts | weekly), or None when the lists are unavailable.
    People who only follow an IPO (not on the theme's subscriber list) are added only if they explicitly ticked
    `kind` on their preferences page."""
    active = active_subscribers()
    if active is None:
        return None
    payload = _prefs_payload()
    defaults, prefs = parse_prefs(payload) if payload is not None else (dict(DEFAULT_PREFS), {})
    chosen = [e for e in active if wants(e, kind, defaults, prefs)]
    extra = []
    if prefs:
        suppressed = _suppressed() or set()
        extra = [e for e in _followers(suppressed) if e not in active and prefs.get(links.email_hash(e), {}).get(kind) is True]
    print(f"[MAIL] audience {kind}: {len(chosen)} of {len(active)} active subscribers"
          + (f" + {len(extra)} follower(s) who opted in" if extra else ""))
    return chosen + extra


def alert_targets():
    """(readers, followers) for IPO alerts, or None when the subscriber or unsubscribe list is unavailable.
    readers: {email: 'all' | 'mainboard' | 'sme'} for subscribers who chose IPO alerts;
    followers: {email: {ipo slug, …}} for confirmed follows (unsubscribed / bounced removed)."""
    active = active_subscribers()
    if active is None:
        return None
    suppressed = _suppressed()
    if suppressed is None:
        return None
    payload = _prefs_payload()
    defaults, prefs = parse_prefs(payload) if payload is not None else (dict(DEFAULT_PREFS), {})
    boards = parse_boards(payload)
    readers = {e: boards.get(links.email_hash(e), "all") for e in active if wants(e, "alerts", defaults, prefs)}
    followers = _followers(suppressed)
    for e in followers:                         # follow-only readers who also ticked "IPO alerts" themselves
        h = links.email_hash(e)
        if e not in readers and e not in active and prefs.get(h, {}).get("alerts") is True:
            readers[e] = boards.get(h, "all")
    n_board = sum(1 for b in readers.values() if b != "all")
    print(f"[MAIL] alert audience: {len(readers)} reader(s) with IPO alerts ({n_board} limited to one board), "
          f"{len(followers)} follower(s)")
    return readers, followers
