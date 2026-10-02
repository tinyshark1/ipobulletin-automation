"""
Signed per-subscriber links, verified by the ipob-mail WordPress plugin with the same secret:

    /email/unsubscribe/?e=<base64url(email)>&t=<token>   GET: confirm page, POST: one-click (RFC 8058)
    /email/preferences/?e=<base64url(email)>&t=<token>

token = first 32 hex chars of HMAC-SHA256(secret, "ipob-mail:" + lower(email)).
"""
import base64
import hashlib
import hmac
import html as htmllib
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from mailer import settings


def normalise(email: str) -> str:
    return (email or "").strip().lower()


def token(email: str, secret: str) -> str:
    msg = ("ipob-mail:" + normalise(email)).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:32]


def encode_email(email: str) -> str:
    return base64.urlsafe_b64encode(normalise(email).encode("utf-8")).decode("ascii").rstrip("=")


def email_hash(email: str) -> str:
    """What the plugin stores for unsubscribed addresses (never the address itself)."""
    return hashlib.sha256(normalise(email).encode("utf-8")).hexdigest()


def _signed(path: str, email: str, secret: str, site: str) -> str:
    return f"{site}/email/{path}/?" + urlencode({"e": encode_email(email), "t": token(email, secret)})


def unsubscribe_url(email: str, secret: str = None, site: str = None) -> str:
    return _signed("unsubscribe", email, secret or settings.link_secret(), site or settings.SITE_URL)


def preferences_url(email: str, secret: str = None, site: str = None) -> str:
    return _signed("preferences", email, secret or settings.link_secret(), site or settings.SITE_URL)


def keep_url(email: str, secret: str = None, site: str = None) -> str:
    """One-click "Keep me subscribed" (win-back email, ipob-mail >= 1.5.0)."""
    return _signed("keep", email, secret or settings.link_secret(), site or settings.SITE_URL)


def ref_code(email: str, secret: str = None) -> str:
    """Reader's referral code: first 12 hex chars of HMAC-SHA256(secret, "ipob-ref:" + email). Not reversible."""
    msg = ("ipob-ref:" + normalise(email)).encode("utf-8")
    return hmac.new((secret or settings.link_secret()).encode("utf-8"), msg, hashlib.sha256).hexdigest()[:12]


def share_url(email: str, secret: str = None, site: str = None) -> str:
    """The reader's own link to the site; sign-ups that start from it count as their referrals (ipob-mail 1.6.0)."""
    return f"{site or settings.SITE_URL}/?" + urlencode({"ref": ref_code(email, secret), "utm_source": "referral",
                                                          "utm_medium": "email", "utm_campaign": "forward"})


def forward_mailto(email: str, secret: str = None, site: str = None) -> str:
    """mailto: link that opens a new email to a friend with the share link filled in."""
    from urllib.parse import quote
    subject = "IPO news in one short morning email"
    body = ("I read IPO Bulletin's free Morning Brief: IPO dates, an unofficial GMP snapshot and the top stories "
            "in five minutes. Thought you might like it: " + share_url(email, secret, site))
    return f"mailto:?subject={quote(subject)}&body={quote(body)}"


def list_unsubscribe_headers(email: str, secret: str = None, site: str = None) -> dict:
    """RFC 2369 + RFC 8058 one-click headers (Gmail / Yahoo bulk-sender requirement)."""
    value = f"<{unsubscribe_url(email, secret, site)}>"
    if settings.UNSUBSCRIBE_MAILTO:
        value += f", <mailto:{settings.UNSUBSCRIBE_MAILTO}?subject=unsubscribe>"
    return {"List-Unsubscribe": value, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def with_utm(url: str, campaign: str, source: str = "newsletter", medium: str = "email", site: str = None) -> str:
    """Adds utm_* to our own links (existing utm_* values are replaced); other hosts are left alone."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    if host and host != (urlsplit(site or settings.SITE_URL).hostname or "").removeprefix("www."):
        return url
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.startswith("utm_")]
    query += [("utm_source", source), ("utm_medium", medium), ("utm_campaign", campaign)]
    return urlunsplit(parts._replace(path=parts.path or ("/" if host else ""), query=urlencode(query)))


# GA4 campaign by mail type: clicks from our emails show as Email (utm_medium=email), not Direct.
CAMPAIGNS = {"brief": "morning_brief", "weekly": "weekly", "welcome": "welcome", "alert": "ipo_alert",
             "event_alert": "ipo_alert", "winback": "winback"}
_HREF = re.compile(r'href="([^"]*)"')
_TEXT_URL = re.compile(r"https?://[^\s<>\"')\]]+")


def taggable(url: str, site: str = None) -> bool:
    """Our own pages only. Never the signed /email/* links (unsubscribe, preferences, keep, click tracking) and
    never the reader's referral share link (it keeps its own utm_source=referral)."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return False
    host = (parts.hostname or "").removeprefix("www.")
    if host != (urlsplit(site or settings.SITE_URL).hostname or "").removeprefix("www."):
        return False
    if parts.path.startswith("/email/") or parts.path.startswith("/wp-content/"):
        return False
    return not any(k == "ref" for k, _ in parse_qsl(parts.query, keep_blank_values=True))


def tag_html(body: str, campaign: str, site: str = None) -> str:
    """utm_source=newsletter, utm_medium=email, utm_campaign=<campaign> on every taggable href."""
    def sub(m):
        url = htmllib.unescape(m.group(1))
        if not taggable(url, site):
            return m.group(0)
        return 'href="' + htmllib.escape(with_utm(url, campaign, site=site), quote=True) + '"'
    return _HREF.sub(sub, body)


def tag_text(body: str, campaign: str, site: str = None) -> str:
    """The same for bare URLs in the plain-text part."""
    def sub(m):
        url = m.group(0).rstrip(".,;:")
        tail = m.group(0)[len(url):]
        return (with_utm(url, campaign, site=site) if taggable(url, site) else url) + tail
    return _TEXT_URL.sub(sub, body)
