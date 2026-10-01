"""Email settings, all from the environment (GitHub secrets / variables). Nothing here is ever printed."""
import base64
import os

EMAIL_MODES = ("off", "digest", "instant")
DEFAULT_EMAIL_MODE = "digest"

SITE_URL = (os.getenv("WORDPRESS_URL") or "https://ipobulletin.com").rstrip("/")
LOGO_URL = (os.getenv("MAIL_LOGO_URL") or "https://ipobulletin.com/wp-content/uploads/2024/09/cropped-ipobulletin-logo.png")

FROM_ADDRESS = (os.getenv("MAIL_FROM") or "alerts@ipobulletin.com")
FROM_NAME = (os.getenv("MAIL_FROM_NAME") or "IPO Bulletin")
REPLY_TO = (os.getenv("MAIL_REPLY_TO") or "grievance@ipobulletin.com")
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


def link_secret() -> str:
    """Shared with the ipob-mail WordPress plugin (IPOB_MAIL_SECRET) to sign unsubscribe links."""
    return (os.getenv("MAIL_LINK_SECRET") or "")


def wp_auth_header() -> dict:
    """Basic auth with the WordPress application password (same secrets as the publisher)."""
    user = os.getenv("WORDPRESS_USERNAME") or "Project2"
    password = (os.getenv("WORDPRESS_APP_PASSWORD") or "").replace(" ", "")
    if not password:
        return {}
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}
