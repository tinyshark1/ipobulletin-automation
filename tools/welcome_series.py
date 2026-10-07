"""
Welcome series runner (.github/workflows/welcome.yml, hourly). Day 0 normally goes out instantly from WordPress
(ipob-mail 1.8.0); this run sends Day 2 / Day 5 and is the fallback for Day 0. See mailer/welcome.py.

    python tools/welcome_series.py --out out/welcome                   # render the three emails only
    python tools/welcome_series.py --out out/welcome --send            # live: due stages to new subscribers
    python tools/welcome_series.py --out out/welcome --preview-send    # send all three to DIGEST_PREVIEW_TO

Rollout: nothing goes to subscribers until DIGEST_LIVE=true. Before that, scheduled runs only render (artifact)
and a manual run with "preview" sends the three emails to DIGEST_PREVIEW_TO. The first live run records everyone
already subscribed (no emails); after that, subscribers first seen on the list get day 0 / 2 / 5.
EMAIL_MODE=off sends nothing. Logs counts only.
"""
import argparse
import datetime as _dt
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mailer import links, settings, subscribers  # noqa: E402
from mailer import welcome as wl  # noqa: E402
from mailer.send import Message, get_sender, send_all  # noqa: E402
from tools.morning_brief import PREVIEW_ADDRESS, preview_recipients, truthy  # noqa: E402

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))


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


def read_state():
    try:
        d = _wp("ipob/v1/mail-welcome")
    except Exception as e:
        print(f"[WELCOME] welcome state unavailable ({type(e).__name__}; is ipob-mail 1.4.0 active?)")
        return None
    rows = d.get("rows") if isinstance(d.get("rows"), dict) else {}
    return {"seeded": bool(d.get("seeded")), "rows": rows}


def write_state(body: dict) -> bool:
    try:
        _wp("ipob/v1/mail-welcome", body)
        return True
    except Exception as e:
        print(f"[WELCOME] could not save welcome state ({type(e).__name__})")
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="out/welcome")
    ap.add_argument("--send", action="store_true", help="live sending (only when DIGEST_LIVE=true)")
    ap.add_argument("--preview-send", action="store_true", help="send all three emails to DIGEST_PREVIEW_TO")
    ap.add_argument("--now", help="ISO time (IST if naive)")
    args = ap.parse_args(argv)
    now = _dt.datetime.fromisoformat(args.now) if args.now else _dt.datetime.now(IST)
    now = (now if now.tzinfo else now.replace(tzinfo=IST)).astimezone(IST)
    today = now.date()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"date": today.isoformat(), "sent": 0, "failed": 0, "status": ""}

    def finish(status: str, code: int = 0) -> int:
        summary["status"] = status
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
        print(f"[WELCOME] {status} | " + ", ".join(f"{k}={v}" for k, v in summary.items() if k != "status"))
        return code

    secret = settings.link_secret()
    contents = {st: wl.content(st) for st in wl.STAGES}
    for st, c in contents.items():
        _, h, t = wl.render_welcome(c, PREVIEW_ADDRESS, secret or "preview")
        (out / f"welcome-day{st}.html").write_text(h, encoding="utf-8")
        (out / f"welcome-day{st}.txt").write_text(t, encoding="utf-8")

    if not (args.send or args.preview_send):
        return finish("rendered only")
    if settings.email_mode() == "off":
        return finish("not sent: EMAIL_MODE=off")
    if not secret:
        return finish("not sent: no link secret (install ipob-mail 1.2.0+ or set MAIL_LINK_SECRET)")
    live = truthy(os.getenv("DIGEST_LIVE"))
    if args.send:                                   # mirror DIGEST_LIVE to WordPress's instant Day-0 welcome (1.8.0)
        try:
            _wp("ipob/v1/mail-settings", {"live": live})
        except Exception as e:
            print(f"[WELCOME] could not set the instant-welcome switch ({type(e).__name__}; ipob-mail 1.8.0 needed)")

    plan, late = [], {}                             # (email, stage); hash -> stages closed by a late Day 0
    if args.preview_send:
        recips = preview_recipients()
        if not recips:
            return finish("not sent: DIGEST_PREVIEW_TO is not set")
        plan = [(e, st) for e in recips for st in wl.STAGES]
    elif not live:
        return finish("not sent: preview mode (DIGEST_LIVE is not true); see the rendered emails in the artifact")
    else:
        state = read_state()
        if state is None:
            return finish("not sent: welcome state unavailable", 1)
        active = subscribers.active_subscribers()
        if active is None:
            return finish("not sent: subscriber or unsubscribe list unavailable", 1)
        hashes = {e: links.email_hash(e) for e in active}
        if not state["seeded"]:
            ok = write_state({"seed": sorted(hashes.values())})
            summary["seeded"] = len(hashes)
            return finish(f"first live run: recorded {len(hashes)} existing subscriber(s); the series starts with new sign-ups",
                          0 if ok else 1)
        rows = state["rows"]
        new = {h: today.isoformat() for h in hashes.values() if h not in rows}
        if new and not write_state({"first": new}):
            return finish("not sent: could not record new subscribers", 1)
        summary["new_subscribers"] = len(new)
        if new:                                    # count "forward to a friend" sign-ups (ipob-mail 1.6.0)
            try:
                summary["referrals_confirmed"] = int(_wp("ipob/v1/mail-referrals", {"confirm": sorted(new)}).get("confirmed", 0))
            except Exception as e:
                print(f"[WELCOME] referral counts not updated ({type(e).__name__})")
        plan, late = [], {}
        for e, h in hashes.items():
            row = rows.get(h) or {"first": new.get(h, ""), "sent": []}
            sent = [int(x) for x in row.get("sent") or []]
            st = wl.due_stage(row.get("first", ""), sent, today)
            if st is not None:
                plan.append((e, st))
                if st == 0:
                    late[h] = wl.skipped_with_late_day0(row.get("first", ""), today)
        summary["tracked_active"] = len(hashes) - len(new)
        summary["awaiting_day0"] = sum(1 for _, s in plan if s == 0)
    summary["due"] = {f"day{st}": sum(1 for _, s in plan if s == st) for st in wl.STAGES}
    if not plan:
        return finish("nothing due")
    sender = get_sender()
    if sender is None:
        return finish("not sent: no mail transport (NEWS_SMTP_PASSWORD or BREVO_API_KEY)")
    from mailer import track
    tracked = track.enabled()
    messages, stage_of = [], {}
    for e, st in plan:
        s, h, t = wl.render_welcome(contents[st], e, secret)
        h = track.apply(h, e, contents[st]["campaign"], secret) if tracked else h
        m = Message(e, s, h, t, links.list_unsubscribe_headers(e, secret))
        stage_of[id(m)] = st
        messages.append(m)
    done = {}
    counts = send_all(messages, sender, label="welcome " + ("preview" if args.preview_send else "live"),
                      on_sent=lambda m: done.setdefault(links.email_hash(m.to), []).append(stage_of[id(m)]))
    if done and not args.preview_send:
        for h, stages in done.items():          # a late Day 0 also closes the windows that already started
            if 0 in stages:
                stages.extend(st for st in late.get(h, []) if st not in stages)
        write_state({"sent": done})
    if not args.preview_send:
        from mailer import stats
        stats.record_sends("welcome", counts)
    summary.update(sent=counts["sent"], failed=counts["failed"], audience="preview" if args.preview_send else "live")
    return finish("sent" if counts["sent"] else "send failed", 0 if counts["sent"] else 1)


if __name__ == "__main__":
    sys.exit(main())
