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
import time
import urllib.error
import urllib.request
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



def parse_time_str(val: str) -> tuple:
    if not val or not isinstance(val, str):
        return None
    val = val.strip()
    if not val:
        return None
    parts = val.split(":")
    if len(parts) != 2:
        return None
    try:
        h, m = int(parts[0]), int(parts[1])
        if 0 <= h <= 23 and 0 <= m <= 59:
            return (h, m)
    except ValueError:
        return None
    return None


def check_window(now_ist: _dt.datetime, weekly: bool = False, force: bool = False) -> tuple:
    """Morning Brief window: 07:25 to 08:30 IST; Sunday Roundup: 08:55 to 10:00 IST."""
    if force or truthy(os.getenv("FORCE")):
        return True, "forced"

    if weekly:
        def_start, def_end = (8, 55), (10, 0)
        start_raw = os.getenv("BRIEF_WEEKLY_WINDOW_START_IST")
        end_raw = os.getenv("BRIEF_WEEKLY_WINDOW_END_IST")
    else:
        def_start, def_end = (7, 25), (8, 30)
        start_raw = os.getenv("BRIEF_WINDOW_START_IST")
        end_raw = os.getenv("BRIEF_WINDOW_END_IST")

    cutoff_raw = os.getenv("BRIEF_LATE_CUTOFF_IST")

    is_invalid = False

    start_t = def_start
    if start_raw and start_raw.strip():
        parsed = parse_time_str(start_raw)
        if parsed is None:
            is_invalid = True
        else:
            start_t = parsed

    end_t = def_end
    if end_raw and end_raw.strip():
        parsed = parse_time_str(end_raw)
        if parsed is None:
            is_invalid = True
        else:
            end_t = parsed

    if end_t < start_t:
        is_invalid = True

    cutoff_t = None
    if cutoff_raw and cutoff_raw.strip():
        parsed = parse_time_str(cutoff_raw)
        if parsed is None:
            is_invalid = True
        else:
            cutoff_t = parsed

    if cutoff_t is not None:
        valid_end_t = def_end if is_invalid else end_t
        if cutoff_t < valid_end_t:
            is_invalid = True

    if is_invalid:
        print("[BRIEF] warning: invalid window environment variables, falling back to defaults")
        start_t, end_t = def_start, def_end
        cutoff_t = None

    t = (now_ist.hour, now_ist.minute)
    win_str = f"{start_t[0]:02d}:{start_t[1]:02d}-{end_t[0]:02d}:{end_t[1]:02d} IST"

    if start_t <= t <= end_t:
        return True, "in_window"

    if cutoff_t is not None and end_t < t <= cutoff_t:
        now_str = now_ist.strftime("%H:%M")
        cutoff_str = f"{cutoff_t[0]:02d}:{cutoff_t[1]:02d}"
        print(f"[BRIEF] late send allowed ({now_str} IST, cutoff {cutoff_str})")
        return True, f"late send allowed ({now_str} IST, cutoff {cutoff_str})"

    return False, f"outside window ({now_ist.strftime('%H:%M')} IST, need {win_str})"


def get_sent_log(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}



def check_remote_sent(kind: str, ist_date: str) -> tuple:
    """Check ipob-mail stats endpoint (GET /wp-json/ipob/v1/mail-stats) for prior sends today."""
    url = f"{settings.SITE_URL}/wp-json/ipob/v1/mail-stats"
    headers = {"Accept": "application/json", **settings.wp_auth_header()}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        days = data.get("days") or {}
        day_stats = days.get(ist_date, {}) if isinstance(days, dict) else {}
        sends = day_stats.get("sends", {}) if isinstance(day_stats, dict) else {}
        count = int(sends.get(kind, 0) or 0)
        if count > 0:
            return True, f"remote stats shows {count} '{kind}' sends for {ist_date}"
        return False, f"remote stats shows 0 '{kind}' sends for {ist_date}"
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except Exception as e:
        return None, f"{type(e).__name__}"


def wait_until_ist(target_time_str: str, now_provider=None, sleep_fn=time.sleep) -> bool:
    """Sleep until target IST time (HH:MM), checking every 15 s, max 20 minutes total."""
    if not target_time_str or not str(target_time_str).strip():
        return False
    target = parse_time_str(str(target_time_str))
    if target is None:
        print(f"[BRIEF] wait: invalid target time '{target_time_str}', skipping wait")
        return False

    if now_provider is None:
        now_provider = lambda: _dt.datetime.now(mb.IST)

    # GitHub Actions scheduled (`on: schedule`) runs for this workflow have been observed starting
    # 3-6.5h later than their nominal cron time, so the runner can land anywhere from ~05:00 to
    # ~08:15 IST. A short cap here (previously 20 min) left most early starts unable to reach the
    # 07:30 IST send target, which combined with check_window() running *before* this wait (see
    # main()) caused most days to skip sending entirely. Default to 3h of headroom; override via
    # BRIEF_MAX_WAIT_SECONDS if needed. Pair with a matching `timeout-minutes` in the workflow.
    max_wait_seconds = int(os.getenv("BRIEF_MAX_WAIT_SECONDS", str(3 * 60 * 60)))
    start_monotonic = time.monotonic()

    while True:
        cur_ist = now_provider()
        cur_time = (cur_ist.hour, cur_ist.minute, cur_ist.second)
        target_tuple = (target[0], target[1], 0)

        if cur_time >= target_tuple:
            print(f"[BRIEF] wait: target {target[0]:02d}:{target[1]:02d} IST reached ({cur_ist.strftime('%H:%M:%S')} IST)")
            return True

        elapsed = time.monotonic() - start_monotonic
        if elapsed >= max_wait_seconds:
            print(f"[BRIEF] wait: maximum wait time of 20 minutes reached ({cur_ist.strftime('%H:%M:%S')} IST), proceeding")
            return True

        remaining = (target[0] * 3600 + target[1] * 60) - (cur_time[0] * 3600 + cur_time[1] * 60 + cur_time[2])
        step = min(15, max(1, remaining))
        sleep_fn(step)


def ensure_fresh_post_first(brief: dict, now_ist: _dt.datetime, fetch=None) -> None:
    """Read the latest published post date from /wp-json/wp/v2/posts?per_page=1&orderby=date.
    If a post from today (IST) exists, put it first in brief['stories'].
    Fails open on any error or missing post.
    """
    if brief.get("weekly"):
        return
    url = f"{settings.SITE_URL}/wp-json/wp/v2/posts?per_page=1&orderby=date"
    try:
        if fetch is not None:
            posts = fetch(url, {})
        else:
            req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "IPO-Bulletin-Brief/1.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                posts = json.loads(resp.read().decode("utf-8"))
        if not isinstance(posts, list) or not posts:
            print("[BRIEF] fresh content: no posts returned from WP API")
            return
        p = posts[0]
        post_date_str = p.get("date_gmt") or p.get("date") or ""
        if not post_date_str:
            print("[BRIEF] fresh content: latest post missing date")
            return
        post_dt = None
        if p.get("date_gmt"):
            try:
                post_dt = _dt.datetime.fromisoformat(p["date_gmt"]).replace(tzinfo=_dt.timezone.utc).astimezone(mb.IST)
            except Exception:
                pass
        if post_dt is None and p.get("date"):
            try:
                post_dt = _dt.datetime.fromisoformat(p["date"]).replace(tzinfo=mb.IST)
            except Exception:
                pass

        today_ist = now_ist.date()
        if post_dt and post_dt.date() == today_ist:
            post_id = p.get("id")
            stories = brief.get("stories", [])
            existing_idx = None
            for idx, s in enumerate(stories):
                if s.get("id") == post_id or s.get("url") == p.get("link"):
                    existing_idx = idx
                    break
            if existing_idx is not None:
                if existing_idx > 0:
                    moved = stories.pop(existing_idx)
                    stories.insert(0, moved)
                    print(f"[BRIEF] fresh content: moved today's post '{p.get('slug')}' to top")
                else:
                    print(f"[BRIEF] fresh content: today's post '{p.get('slug')}' is already at top")
            else:
                new_story = mb.story(p, brief.get("campaign", ""))
                new_story["day"] = str(p.get("date") or "")[:10]
                stories.insert(0, new_story)
                print(f"[BRIEF] fresh content: prepended today's post '{p.get('slug')}' to top")
        else:
            p_day = post_dt.date().isoformat() if post_dt else post_date_str[:10]
            print(f"[BRIEF] fresh content: latest post is from {p_day} (not today {today_ist.isoformat()} IST)")
    except Exception as e:
        print(f"[BRIEF] fresh content: check failed ({type(e).__name__}), keeping existing stories")

def is_already_sent(kind: str, ist_date: str, sent_file: Path, force: bool = False) -> bool:
    if force:
        return False
    remote_sent, remote_msg = check_remote_sent(kind, ist_date)
    if remote_sent is True:
        print(f"[BRIEF] guard: {remote_msg}; skipping send")
        return True
    elif remote_sent is False:
        print(f"[BRIEF] guard: {remote_msg}")
    else:
        print(f"[BRIEF] guard: warning: remote stats unavailable ({remote_msg}); falling back to local file guard")

    data = get_sent_log(sent_file)
    if ist_date in data.get(kind, []):
        print(f"[BRIEF] guard: local file shows '{kind}' already sent for {ist_date} IST")
        return True
    return False


def record_sent(kind: str, ist_date: str, sent_file: Path):
    data = get_sent_log(sent_file)
    data.setdefault(kind, [])
    if ist_date not in data[kind]:
        data[kind].append(ist_date)
    sent_file.parent.mkdir(parents=True, exist_ok=True)
    sent_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="out/morning-brief")
    ap.add_argument("--send", action="store_true", help="send per DIGEST_LIVE / DIGEST_PREVIEW_TO")
    ap.add_argument("--now", help="ISO time (IST if naive), for tests and back-dated previews")
    ap.add_argument("--weekly", action="store_true", help="Sunday Roundup instead of the Morning Brief")
    ap.add_argument("--force", action="store_true", help="bypass send window and idempotency checks")
    ap.add_argument("--wait-until-ist", help="HH:MM in IST; sleeps checking every 15s until this time before sending (max 20 min)")
    args = ap.parse_args(argv)

    explicit_now = bool(args.now) or bool(os.getenv('MORNING_BRIEF_NOW'))
    if args.now:
        now = _dt.datetime.fromisoformat(args.now)
    elif os.getenv('MORNING_BRIEF_NOW'):
        now = _dt.datetime.fromisoformat(os.environ['MORNING_BRIEF_NOW'])
    else:
        now = _dt.datetime.now(mb.IST)
    now = now if now.tzinfo else now.replace(tzinfo=mb.IST)
    now = now.astimezone(mb.IST)

    force = args.force or truthy(os.getenv("FORCE"))

    # Wait for the target send time BEFORE collecting content / checking the send window, not after.
    # Previously this wait happened only after check_window() had already passed, so a run that
    # started before the window (e.g. GitHub's scheduled trigger firing hours early) was rejected
    # as "outside window" immediately and never got a chance to wait for 07:30 IST at all. Skipped
    # for explicit --now/MORNING_BRIEF_NOW (tests, backdated previews) so those stay deterministic.
    target_send_ist = args.wait_until_ist or os.getenv("BRIEF_SEND_AT_IST")
    if args.send and target_send_ist and not force and not explicit_now:
        wait_until_ist(target_send_ist)
        now = _dt.datetime.now(mb.IST)

    brief = mb.collect(now, weekly=args.weekly)
    ensure_fresh_post_first(brief, now)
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

    sent_file = Path(os.getenv("BRIEF_SENT_LOG") or (out / ".sent_dates.json"))
    ist_date = now.date().isoformat()

    if args.send:
        ok_win, win_msg = check_window(now, weekly=args.weekly, force=force)
        if not ok_win:
            return finish(f"skipped: {win_msg}")
        if is_already_sent(kind, ist_date, sent_file, force=force):
            return finish(f"skipped: already sent for {ist_date} IST")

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
    if counts["sent"] > 0:
        record_sent(kind, ist_date, sent_file)
    if live:
        from mailer import stats
        stats.record_sends(kind, counts, date=ist_date)
    summary.update(sent=counts["sent"], failed=counts["failed"], audience="live" if live else "preview")
    return finish("sent" if counts["sent"] else "send failed", 0 if counts["sent"] or not messages else 1)


if __name__ == "__main__":
    sys.exit(main())
