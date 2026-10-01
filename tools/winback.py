"""
Win-back runner (.github/workflows/winback.yml, daily). See mailer/winback.py.

    python tools/winback.py --out out/winback                    # render the email; report counts (no changes)
    python tools/winback.py --out out/winback --send             # live: send win-back emails, pause non-responders
    python tools/winback.py --out out/winback --preview-send     # send the email to DIGEST_PREVIEW_TO

Subscribers are mailed and paused only when DIGEST_LIVE=true; before that scheduled runs only render and count.
Needs ipob-mail 1.5.0 (activity + win-back state). Logs counts only.
"""
import argparse
import datetime as _dt
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mailer import links, settings, subscribers, track  # noqa: E402
from mailer import winback as wb  # noqa: E402
from mailer.send import Message, get_sender, send_all  # noqa: E402
from tools.morning_brief import PREVIEW_ADDRESS, preview_recipients, truthy  # noqa: E402


def _wp(path: str, payload=None):
    headers = {"Accept": "application/json", **settings.wp_auth_header()}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}", data=data, headers=headers,
                                 method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main(argv=None, now: float = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="out/winback")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--preview-send", action="store_true")
    args = ap.parse_args(argv)
    now = now or time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"date": _dt.datetime.fromtimestamp(now, _dt.timezone.utc).date().isoformat(), "sent": 0, "status": ""}

    def finish(status: str, code: int = 0) -> int:
        summary["status"] = status
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
        print(f"[WINBACK] {status} | " + ", ".join(f"{k}={v}" for k, v in summary.items() if k != "status"))
        return code

    secret = settings.link_secret()
    _, h, t = wb.render_winback(PREVIEW_ADDRESS, secret or "preview")
    (out / "winback.html").write_text(h, encoding="utf-8")
    (out / "winback.txt").write_text(t, encoding="utf-8")
    if not secret:
        return finish("not sent: no link secret (install ipob-mail 1.2.0+ or set MAIL_LINK_SECRET)")

    if args.preview_send:
        recips = preview_recipients()
        if not recips:
            return finish("not sent: DIGEST_PREVIEW_TO is not set")
        plan, pause = recips, []
    else:
        try:
            activity = _wp("ipob/v1/mail-activity")
            state = _wp("ipob/v1/mail-winback")
        except Exception as e:
            return finish(f"not run: activity / win-back state unavailable ({type(e).__name__}; is ipob-mail 1.5.0 active?)")
        try:
            welcome_rows = (_wp("ipob/v1/mail-welcome") or {}).get("rows") or {}
        except Exception:
            welcome_rows = {}
        active = subscribers.active_subscribers()
        if active is None:
            return finish("not run: subscriber or unsubscribe list unavailable", 1)
        plan, pause = wb.select(now, active, activity, welcome_rows, state)
        since = int(activity.get("since") or 0)
        summary.update(tracking_days=int((now - since) // wb.DAY) if since else 0,
                       eligible=len(plan), to_pause=len(pause), awaiting=len(state.get("sent") or {}))
        live = truthy(os.getenv("DIGEST_LIVE"))
        if not (args.send and live):
            return finish("counted only" + ("" if live else " (preview mode: DIGEST_LIVE is not true)"))
        if pause:
            res = _wp("ipob/v1/mail-winback", {"pause": pause})
            summary["paused"] = int(res.get("paused", 0))
        if not plan:
            return finish("nothing to send")

    sender = get_sender()
    if sender is None:
        return finish("not sent: no mail transport (NEWS_SMTP_PASSWORD, SMTP_USER/SMTP_PASSWORD or BREVO_API_KEY)")
    tracked = track.enabled()
    messages = []
    for e in plan:
        s, h, t = wb.render_winback(e, secret)
        h = track.apply(h, e, "winback", secret) if tracked else h
        messages.append(Message(e, s, h, t, links.list_unsubscribe_headers(e, secret)))
    sent = []
    counts = send_all(messages, sender, label="winback " + ("preview" if args.preview_send else "live"),
                      on_sent=lambda m: sent.append(links.email_hash(m.to)))
    if sent and not args.preview_send:
        _wp("ipob/v1/mail-winback", {"sent": sent})
    if not args.preview_send:
        from mailer import stats
        stats.record_sends("winback", counts)
    summary.update(sent=counts["sent"], failed=counts["failed"])
    return finish("sent" if counts["sent"] else "send failed", 0 if counts["sent"] else 1)


if __name__ == "__main__":
    sys.exit(main())
