"""
Privacy-friendly engagement signals for subscriber emails (ipob-mail >= 1.5.0):

  * links in the HTML part go through a signed redirect on ipobulletin.com (/email/c/), which records the time
    of the reader's last click and a per-day click count for the email type, then forwards to the article;
  * a 1x1 image (/email/o/) records an approximate open (many clients block or prefetch images, so opens are
    only a hint; clicks and "Keep me subscribed" are what count for win-back).

Readers are identified by rid = the first 24 hex characters of the SHA-256 hash of their address: never the
address. Unsubscribe / preferences / keep links, mailto: links and the plain-text part are left untouched.
Tracking is switched on only when WordPress reports ipob-mail 1.5.0+ (enabled()), so links never point at an
endpoint that doesn't exist yet. MAIL_TRACKING=off disables it.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import urllib.request
from urllib.parse import urlencode

from mailer import links, settings

_HREF = re.compile(r'href="(https?://[^"]+)"')
_SKIP = ("/email/unsubscribe/", "/email/preferences/", "/email/keep/", "/email/c/", "/email/o/")
_CACHE = {}


def campaign_key(campaign: str) -> str:
    """Same as WordPress sanitize_key + 60-char cut, so both sides sign the same string."""
    return re.sub(r"[^a-z0-9_-]", "", (campaign or "").lower())[:60]


def rid(email: str) -> str:
    return links.email_hash(email)[:24]


def _sig(secret: str, *parts: str) -> str:
    return hmac.new(secret.encode(), ("ipob-track:" + "|".join(parts)).encode(), hashlib.sha256).hexdigest()[:20]


def click_url(target: str, email: str, campaign: str, secret: str, site: str = None) -> str:
    u = base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
    r, c = rid(email), campaign_key(campaign)
    return f"{site or settings.SITE_URL}/email/c/?" + urlencode({"u": u, "r": r, "c": c, "s": _sig(secret, "c", u, r, c)})


def open_pixel(email: str, campaign: str, secret: str, site: str = None) -> str:
    r, c = rid(email), campaign_key(campaign)
    src = f"{site or settings.SITE_URL}/email/o/?" + urlencode({"r": r, "c": c, "s": _sig(secret, "o", r, c)})
    return f'<img src="{src}" width="1" height="1" alt="" style="display:block;width:1px;height:1px;border:0;">'


def apply(html: str, email: str, campaign: str, secret: str, site: str = None) -> str:
    """Rewrites content links to signed redirects and adds the open pixel before </body>."""
    import html as htmllib

    def repl(m):
        url = htmllib.unescape(m.group(1))
        if any(s in url for s in _SKIP):
            return m.group(0)
        return 'href="' + htmllib.escape(click_url(url, email, campaign, secret, site), quote=True) + '"'

    out = _HREF.sub(repl, html)
    pixel = open_pixel(email, campaign, secret, site).replace("&", "&amp;")
    return out.replace("</body>", pixel + "</body>", 1) if "</body>" in out else out + pixel


def enabled() -> bool:
    """True when MAIL_TRACKING isn't 'off' and WordPress runs ipob-mail >= 1.5.0 (checked once per run)."""
    if (os.getenv("MAIL_TRACKING") or "").strip().lower() in ("off", "false", "0", "no"):
        return False
    if "on" not in _CACHE:
        try:
            req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/ipob/v1/mail-status",
                                         headers={"Accept": "application/json", **settings.wp_auth_header()})
            with urllib.request.urlopen(req, timeout=20) as r:
                status = json.loads(r.read().decode("utf-8"))
            _CACHE["on"] = bool(status.get("tracking"))
        except Exception as e:
            print(f"[MAIL] tracking off (mail-status unavailable: {type(e).__name__})")
            _CACHE["on"] = False
        print(f"[MAIL] click tracking: {'on' if _CACHE['on'] else 'off (needs ipob-mail 1.5.0)'}")
    return _CACHE["on"]
