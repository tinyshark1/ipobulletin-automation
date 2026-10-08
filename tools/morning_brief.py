"""
Morning Brief runner (GitHub Actions cron 02:00 UTC = 07:30 IST, .github/workflows/morning-brief.yml).

    python tools/morning_brief.py --out out/morning-brief            # render only (HTML + text + summary)
    python tools/morning_brief.py --out out/morning-brief --send     # render, then send per the rollout rules
    python tools/morning_brief.py --weekly --out out/weekly --send   # Sunday Roundup (last 7 days)

Rollout (safety):
  DIGEST_LIVE not true   -> send only to DIGEST_PREVIEW_TO (comma-separated); if that is unset, send nothing
                            (the rendered HTML is still written for the workflow artifact)
  DIGEST_LIVE=true       -> every active subscriber who chose this email on the preferences page
                            (Morning Brief is on by default, Sunday Roundup is opt-in)
Skips the day (no send) when fewer than 2 stories were published in the last 24 h.
Logs counts only; recipient addresses are never printed.
"""
import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mailer import brief as mb  # noqa: E402
from mailer import links, settings  # noqa: E402
from mailer.send import Message, get_sender, send_all  # noqa: E402

MAX_BYTES = 100_000
PREVIEW_ADDRESS = "preview@ipobulletin.com"     # placeholder recipient for the artifact copy


def truthy(v) -> bool:
    return str(v or "").strip().lower() in ("1", "true", "yes", "on")


def preview_recipients() -> list:
    from mailer.subscribers import valid_email
    raw = os.getenv("DIGEST_PREVIEW_TO") or ""
    out = []
    for part in raw.replace(";", ",").split(","):
        e = links.normalise(part)
        if valid_email(e) and e not in out:
            out.append(e)
    return out


def fit(brief: dict, secret: str) -> tuple:
    """Rendered preview, dropping stories from the end until the HTML is under 100 KB (keeps >= 6)."""
    while True:
        subj, html_out, text_out = mb.render_brief(brief, PREVIEW_ADDRESS, secret or "preview")
        if len(html_out.encode()) < MAX_BYTES or len(brief["stories"]) <= 6:
            return subj, html_out, text_out
        brief["stories"] = brief["stories"][:-1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="out/morning-brief")
    ap.add_argument("--send", action="store_true", help="send per DIGEST_LIVE / DIGEST_PREVIEW_TO")
    ap.add_argument("--now", help="ISO time (IST if naive), for tests and back-dated previews")
    ap.add_argument("--weekly", action="store_true", help="Sunday Roundup instead of the Morning Brief")
    args = ap.parse_args(argv)

    now = None
    if args.now:
        now = _dt.datetime.fromisoformat(args.now)
        now = now if now.tzinfo else now.replace(tzinfo=mb.IST)
    brief = mb.collect(now, weekly=args.weekly)
    kind = "weekly" if args.weekly else "brief"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"date": brief["date"].isoformat(), "stories": len(brief["stories"]), "events": len(brief["events"]),
               "gmp_rows": len((brief["gmp"] or {}).get("rows", [])), "learn": bool(brief["learn"]),
               "sent": 0, "failed": 0, "status": ""}

    def finish(status: str, code: int = 0) -> int:
        summary["status"] = status
        summary["kind"] = kind
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
        print(f"[BRIEF] {status} | " + ", ".join(f"{k}={v}" for k, v in summary.items() if k != "status"))
        return code

    if len(brief["stories"]) < mb.MIN_STORIES:
        return finish(f"skipped: only {len(brief['stories'])} new stories in 24 h (need {mb.MIN_STORIES})")

    secret = settings.link_secret()
    subj, html_out, text_out = fit(brief, secret)
    stem = "sunday-roundup" if args.weekly else "morning-brief"
    (out / f"{stem}.html").write_text(html_out, encoding="utf-8")
    (out / f"{stem}.txt").write_text(text_out, encoding="utf-8")
    summary["subject"] = subj
    summary["html_bytes"] = len(html_out.encode())

    if not args.send:
        return finish("rendered only (no --send)")
    if not secret:
        return finish("not sent: no link secret (install ipob-mail 1.2.0 or set MAIL_LINK_SECRET); unsubscribe links would not work")
    live = truthy(os.getenv("DIGEST_LIVE"))
    if live:
        from mailer.subscribers import audience
        recipients = audience(kind)
        if recipients is None:
            return finish("not sent: subscriber or unsubscribe list unavailable", 1)
    else:
        recipients = preview_recipients()
        if not recipients:
            return finish("not sent: DIGEST_PREVIEW_TO is not set (preview mode); see the HTML artifact")
    sender = get_sender()
    if sender is None:
        return finish("not sent: no mail transport (NEWS_SMTP_PASSWORD or BREVO_API_KEY)")

    # Re-check right before sending: only posts that are live now (work order C12)
    brief["stories"] = mb.live_only(brief["stories"])
    summary["stories"] = len(brief["stories"])
    if len(brief["stories"]) < mb.MIN_STORIES:
        return finish(f"skipped: only {len(brief['stories'])} live stories at send time (need {mb.MIN_STORIES})")

    from mailer import track
    tracked = track.enabled()
    campaign = brief.get("campaign") or kind
    messages = []
    for email in recipients:
        s, h, t = mb.render_brief(brief, email, secret)
        h = track.apply(h, email, campaign, secret) if tracked else h
        messages.append(Message(email, s, h, t, links.list_unsubscribe_headers(email, secret)))
    counts = send_all(messages, sender, label=f"{kind} " + ("live" if live else "preview"))
    if live:
        from mailer import stats
        stats.record_sends(kind, counts)
    summary.update(sent=counts["sent"], failed=counts["failed"], audience="live" if live else "preview")
    return finish("sent" if counts["sent"] else "send failed", 0 if counts["sent"] or not messages else 1)


if __name__ == "__main__":
    sys.exit(main())
