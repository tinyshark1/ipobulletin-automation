"""
Per-post email, gated by EMAIL_MODE:
  off     no subscriber email at all
  digest  (default) no per-post email; posts go out in the daily Morning Brief
  instant one email per published post, only to subscribers who opted into IPO alerts (preferences page),
          at most ALERTS_PER_DAY (default 3) per subscriber per IST day (work order C14)

Called from publisher.wp_client.publish_post() after a post goes live. Never raises.
"""
import datetime as _dt
import json
import os
from pathlib import Path

from mailer import links, render, settings
from mailer.send import Message, get_sender, send_all

SENT_FILE = Path(__file__).resolve().parent.parent / "data" / "alert_sends.json"   # {date: {hash24: n}}, no addresses
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))


def per_day_cap() -> int:
    try:
        return max(0, int(os.getenv("ALERTS_PER_DAY") or 3))
    except ValueError:
        return 3


def _sent_today(today: str) -> dict:
    try:
        return json.loads(SENT_FILE.read_text(encoding="utf-8")).get(today, {})
    except (OSError, ValueError):
        return {}


def _save_sent(today: str, counts: dict) -> None:
    try:
        SENT_FILE.parent.mkdir(parents=True, exist_ok=True)
        SENT_FILE.write_text(json.dumps({today: counts}, sort_keys=True), encoding="utf-8")   # keeps today only
    except OSError as e:
        print(f"[MAIL] alert counter not saved ({type(e).__name__})")


def under_cap(recipients, today: str) -> tuple:
    """(recipients still under today's cap, counts) - counts keyed by a 24-char email hash, never the address."""
    counts, cap = _sent_today(today), per_day_cap()
    return [e for e in recipients if counts.get(links.email_hash(e)[:24], 0) < cap], counts


def post_is_live(post_id) -> bool:
    try:
        from mailer import brief as mb
        got = mb._wp_get("wp/v2/posts", {"include": str(int(post_id)), "status": "publish", "_fields": "id"},
                         mb.ltd.http_get_json)
        return isinstance(got, list) and any(p.get("id") == int(post_id) for p in got if isinstance(p, dict))
    except Exception:
        return False


def build_messages(post: dict, recipients, secret: str) -> list:
    out = []
    for email in recipients:
        subject, html_out, text_out = render.render_alert(post, email, secret)
        out.append(Message(email, subject, html_out, text_out, links.list_unsubscribe_headers(email, secret)))
    return out


def on_post_published(post_id, title: str, link: str, excerpt: str = "", category: str = "") -> dict:
    mode = settings.email_mode()
    if mode != "instant":
        print(f"[MAIL] EMAIL_MODE={mode}: no per-post email for post {post_id}")
        return {"mode": mode, "sent": 0}
    try:
        secret = settings.link_secret()
        if not secret:
            print("[MAIL] no link secret (ipob-mail 1.2.0 on WordPress or MAIL_LINK_SECRET) for unsubscribe links; sending nothing")
            return {"mode": mode, "sent": 0}
        sender = get_sender()
        if sender is None:
            print("[MAIL] no mail transport configured (NEWS_SMTP_PASSWORD or BREVO_API_KEY); sending nothing")
            return {"mode": mode, "sent": 0}
        from mailer.subscribers import audience
        recipients = audience("alerts")                    # opted into IPO alerts only (default off)
        if not recipients:
            print(f"[MAIL] no subscriber opted into per-post alerts (or list unavailable); none sent for post {post_id}")
            return {"mode": mode, "sent": 0}
        if not post_is_live(post_id):
            print(f"[MAIL] post {post_id} is not published (any more); no alert")
            return {"mode": mode, "sent": 0}
        today = _dt.datetime.now(IST).date().isoformat()
        allowed, day_counts = under_cap(recipients, today)
        if len(allowed) < len(recipients):
            print(f"[MAIL] {len(recipients) - len(allowed)} subscriber(s) already got {per_day_cap()} alerts today")
        if not allowed:
            return {"mode": mode, "sent": 0}
        post = {"title": title, "link": link, "excerpt": excerpt, "category": category}

        def on_sent(m):
            h = links.email_hash(m.to)[:24]
            day_counts[h] = day_counts.get(h, 0) + 1
        counts = send_all(build_messages(post, allowed, secret), sender, label=f"alert post {post_id}", on_sent=on_sent)
        _save_sent(today, day_counts)
        return {"mode": mode, **counts}
    except Exception as e:
        print(f"[MAIL] alert for post {post_id} failed ({type(e).__name__})")
        return {"mode": mode, "sent": 0}
