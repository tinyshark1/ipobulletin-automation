"""Email settings, all from the environment (GitHub secrets / variables). Nothing here is ever printed."""
import base64
import os
from email.utils import parseaddr

EMAIL_MODES = ("off", "digest", "instant")
DEFAULT_EMAIL_MODE = "digest"

SITE_URL = (os.getenv("WORDPRESS_URL") or "https://ipobulletin.com").rstrip("/")
LOGO_URL = (os.getenv("MAIL_LOGO_URL") or "https://ipobulletin.com/wp-content/uploads/2026/09/cropped-logo-icon-180x180.png")

# Sender: the news@ IONOS mailbox (SMTP login = the From address, as IONOS requires).
DEFAULT_EMAIL_FROM = "IPO Bulletin <news@ipobulletin.com>"
FROM_NAME, FROM_ADDRESS = parseaddr(os.getenv("EMAIL_FROM") or DEFAULT_EMAIL_FROM)
if "@" not in FROM_ADDRESS:
    FROM_NAME, FROM_ADDRESS = parseaddr(DEFAULT_EMAIL_FROM)
FROM_NAME = FROM_NAME or "IPO Bulletin"
REPLY_TO = os.getenv("EMAIL_REPLY_TO") or "contact@ipobulletin.com"
# Optional mailto: fallback in List-Unsubscribe; only set it once that mailbox exists and is read.
UNSUBSCRIBE_MAILTO = os.getenv("MAIL_UNSUBSCRIBE_MAILTO") or ""

POSTAL_ADDRESS = "Kenduadih, Dhanbad, Jharkhand 828116"
GRIEVANCE_EMAIL = "grievance@ipobulletin.com"
BRAND = "Team IPO Bulletin"

# Seconds between two messages (1 per 2 s keeps IONOS and Brevo free tier happy).
THROTTLE_SECONDS = float((os.getenv("MAIL_THROTTLE_SECONDS") or "2"))


def email_mode() -> str:
    """EMAIL_MODE: off | digest | instant. Unset or unknown -> 'digest' (no per-post emails)."""
    mode = (os.getenv("EMAIL_MODE") or DEFAULT_EMAIL_MODE).strip().lower()
    return mode if mode in EMAIL_MODES else DEFAULT_EMAIL_MODE


_LINK_SECRET_CACHE = {}


def _fetch_link_secret() -> str:
    """The secret ipob-mail (>= 1.2.0) generated, from its authenticated endpoint. '' when unavailable."""
    import json
    import urllib.request
    headers = {"Accept": "application/json", **wp_auth_header()}
    if "Authorization" not in headers:
        return ""
    req = urllib.request.Request(f"{SITE_URL}/wp-json/ipob/v1/mail-secret", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        secret = (json.loads(r.read().decode("utf-8")) or {}).get("secret") or ""
    return secret if isinstance(secret, str) and len(secret) >= 32 else ""


def link_secret() -> str:
    """Secret that signs unsubscribe / preferences links, shared with the ipob-mail WordPress plugin.
    MAIL_LINK_SECRET (GitHub secret) wins when set; otherwise it is fetched once per run from WordPress with the
    pipeline's application password. '' when neither works (callers then send nothing). Never printed."""
    env = os.getenv("MAIL_LINK_SECRET") or ""
    if env:
        return env
    if "value" not in _LINK_SECRET_CACHE:
        try:
            _LINK_SECRET_CACHE["value"] = _fetch_link_secret()
            if _LINK_SECRET_CACHE["value"]:
                print("[MAIL] link secret: from WordPress (ipob-mail)")
            else:
                print("[MAIL] link secret: WordPress returned none")
        except Exception as e:
            _LINK_SECRET_CACHE["value"] = ""
            code = getattr(e, "code", "")
            print(f"[MAIL] link secret unavailable from WordPress ({type(e).__name__}{' ' + str(code) if code else ''}; "
                  "is ipob-mail 1.2.0 active?)")
    return _LINK_SECRET_CACHE["value"]


def wp_auth_header() -> dict:
    """Basic auth with the WordPress application password (same secrets as the publisher)."""
    user = os.getenv("WORDPRESS_USERNAME") or "Project2"
    password = (os.getenv("WORDPRESS_APP_PASSWORD") or "").replace(" ", "")
    if not password:
        return {}
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}
