"""
Opt-in IPO alerts runner (.github/workflows/ipo-alerts.yml).

    python tools/ipo_alerts.py --kinds opens,listing --out out/ipo-alerts           # render only
    python tools/ipo_alerts.py --kinds allotment --out out/ipo-alerts --send        # send per rollout rules

Same rollout as the Morning Brief: DIGEST_LIVE not true -> only DIGEST_PREVIEW_TO; unset -> nothing sent.
Live: readers who ticked "IPO alerts" (filtered by their Mainboard / SME choice) plus followers of today's IPOs,
each with their own events, if they have had fewer than 3 alerts today. Events already sent today
(ipob-mail alert log) are skipped; live sending stops if that log can't be read, so nothing is ever repeated.
Logs counts only.
"""
import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mailer import event_alerts as ea  # noqa: E402
from mailer import links, settings  # noqa: E402
from mailer.send import Message, get_sender, send_all  # noqa: E402
from tools.morning_brief import preview_recipients, truthy  # noqa: E402

PREVIEW_ADDRESS = "preview@ipobulletin.com"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--kinds", default="opens,listing", help="comma-separated: opens, allotment, listing")
    ap.add_argument("--out", default="out/ipo-alerts")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--now", help="ISO time (IST if naive)")
    args = ap.parse_args(argv)
    kinds = [k.strip() for k in args.kinds.split(",") if k.strip() in ea.KIND_EVENT]

    now = None
    if args.now:
        now = _dt.datetime.fromisoformat(args.now)
        now = now if now.tzinfo else now.replace(tzinfo=ea.mb.IST)
    alert = ea.collect(kinds, now)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"date": alert["date"].isoformat(), "kinds": kinds, "events": len(alert["events"]),
               "new_events": 0, "sent": 0, "failed": 0, "status": ""}

    def finish(status: str, code: int = 0) -> int:
        summary["status"] = status
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
        print(f"[ALERTS] {status} | " + ", ".join(f"{k}={v}" for k, v in summary.items() if k != "status"))
        return code

    live = truthy(os.getenv("DIGEST_LIVE"))
    log = ea.read_log(alert["date"]) if args.send else None
    if args.send and live and log is None:
        return finish("not sent: alert log unavailable (is ipob-mail 1.1.0 active?)", 1)
    done = (log or {}).get("events", set())
    events = [e for e in alert["events"] if e["key"] not in done]
    summary["new_events"] = len(events)
    if not events:
        return finish("nothing new to send")

    secret = settings.link_secret()
    subj, html_out, text_out = ea.render_alert(alert, events, PREVIEW_ADDRESS, secret or "preview")
    (out / "ipo-alert.html").write_text(html_out, encoding="utf-8")
    (out / "ipo-alert.txt").write_text(text_out, encoding="utf-8")
    summary["subject"] = subj

    if not args.send:
        return finish("rendered only (no --send)")
    if not secret:
        return finish("not sent: no link secret (install ipob-mail 1.2.0 or set MAIL_LINK_SECRET); unsubscribe links would not work")
    followers = {}
    if live:
        from mailer import subscribers
        targets = subscribers.alert_targets()
        if targets is None:
            return finish("not sent: subscriber or unsubscribe list unavailable", 1)
        readers, followers = targets
        per_reader = ea.plan(events, readers, followers)
        limit = log["limit"]
        capped = [e for e in per_reader if int(log["counts"].get(links.email_hash(e), 0)) >= limit]
        per_reader = {e: evs for e, evs in per_reader.items() if e not in capped}
        summary["over_daily_limit"] = len(capped)
        summary["followers"] = sum(1 for e in per_reader if e in followers)
    else:
        per_reader = {e: events for e in preview_recipients()}
        if not per_reader:
            return finish("not sent: DIGEST_PREVIEW_TO is not set (preview mode); see the HTML artifact")
    sender = get_sender()
    if sender is None:
        return finish("not sent: no mail transport (NEWS_SMTP_PASSWORD, SMTP_USER/SMTP_PASSWORD or BREVO_API_KEY)")

    from mailer import track
    tracked = track.enabled()
    messages = []
    for email, evs in per_reader.items():
        s, h, t = ea.render_alert(alert, evs, email, secret, followed=followers.get(email))
        h = track.apply(h, email, alert["campaign"], secret) if tracked else h
        messages.append(Message(email, s, h, t, links.list_unsubscribe_headers(email, secret)))
    sent_hashes = []
    counts = send_all(messages, sender, label="ipo alert " + ("live" if live else "preview"),
                      on_sent=lambda m: sent_hashes.append(links.email_hash(m.to)))
    if live:
        from mailer import stats
        stats.record_sends("ipo-alert", counts)
    if counts["sent"] or not messages:
        ea.write_log(alert["date"], [e["key"] for e in events], sent_hashes)
    summary.update(sent=counts["sent"], failed=counts["failed"], audience="live" if live else "preview")
    return finish("sent" if counts["sent"] else ("no recipients" if not messages else "send failed"),
                  0 if counts["sent"] or not messages else 1)


if __name__ == "__main__":
    sys.exit(main())
