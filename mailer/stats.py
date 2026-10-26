"""Reports each live send run to ipob-mail (1.7.0+, POST /ipob/v1/mail-stats) for the weekly metrics. Counts only."""
import json
import urllib.request

from mailer import settings


def record_sends(kind: str, counts: dict, date: str = None) -> bool:
    """kind: brief | weekly | ipo-alert | welcome | winback. Best effort: a failure never stops sending."""
    body = {"kind": kind, "sent": int(counts.get("sent", 0)), "failed": int(counts.get("failed", 0))}
    if date:
        body["date"] = date
    if not (body["sent"] or body["failed"]):
        return True
    try:
        req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/ipob/v1/mail-stats", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "application/json",
                                              **settings.wp_auth_header()}, method="POST")
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception as e:
        print(f"[MAIL] send counts not recorded ({type(e).__name__}; ipob-mail 1.7.0 needed for weekly metrics)")
        return False
