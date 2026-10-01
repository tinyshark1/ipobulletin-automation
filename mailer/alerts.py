"""
Per-post email, gated by EMAIL_MODE:
  off     no subscriber email at all
  digest  (default) no per-post email; posts go out in the daily Morning Brief
  instant one email per published post to every active subscriber (not recommended at 24-30 posts/day)

Called from publisher.wp_client.publish_post() after a post goes live. Never raises.
"""
from mailer import links, render, settings
from mailer.send import Message, get_sender, send_all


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
            print("[MAIL] no mail transport configured (SMTP_USER/SMTP_PASSWORD or BREVO_API_KEY); sending nothing")
            return {"mode": mode, "sent": 0}
        from mailer.subscribers import active_subscribers
        recipients = active_subscribers()
        if not recipients:
            return {"mode": mode, "sent": 0}
        post = {"title": title, "link": link, "excerpt": excerpt, "category": category}
        counts = send_all(build_messages(post, recipients, secret), sender, label=f"alert post {post_id}")
        return {"mode": mode, **counts}
    except Exception as e:
        print(f"[MAIL] alert for post {post_id} failed ({type(e).__name__})")
        return {"mode": mode, "sent": 0}
