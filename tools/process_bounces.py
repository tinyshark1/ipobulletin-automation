"""
Bounce processing: reads non-delivery reports from the news@ and alerts@ IONOS mailboxes over IMAP and marks
bounced subscribers inactive in WordPress (ipob-mail >= 1.2.1, POST /wp-json/ipob/v1/mail-bounces).

  * Hard bounce (DSN Status 5.x.x, or "This is a permanent error" in IONOS / Exim reports): inactive at once.
  * Soft bounce (4.x.x, delays): only counted; 3 within 30 days make the address inactive (decided by ipob-mail,
    which keeps the counts).
  * Inactive addresses are part of /mail-suppressions, so the Morning Brief, IPO alerts and Sunday roundup skip them.

Only SHA-256 hashes of addresses leave this script. Logs show counts only: never addresses, never credentials.
Processed reports are moved to the IMAP folder "Processed-bounces" after WordPress has accepted them (never
deleted). With --dry-run the mailboxes are opened read-only, nothing is moved and nothing is saved.

    python3 tools/process_bounces.py --dry-run      # counts only
    python3 tools/process_bounces.py                # apply + move processed reports

Env: NEWS_SMTP_PASSWORD (+ optional NEWS_SMTP_USER / EMAIL_FROM), SMTP_USER / SMTP_PASSWORD (alerts@),
IMAP_HOST (imap.ionos.com), IMAP_PORT (993), WORDPRESS_URL / WORDPRESS_USERNAME / WORDPRESS_APP_PASSWORD.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import imaplib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mailer import bounces, links, settings, subscribers  # noqa: E402

FOLDER = "Processed-bounces"
DONE_KEYWORD = "$IpobBounceDone"          # used only when the server has no MOVE: copied, flagged, never deleted
SOFT_LIMIT, SOFT_DAYS = 3, 30
MAX_MESSAGES = 3000
MAX_SIZE = 2_000_000
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def mailboxes() -> list:
    """[(label, user, password)] for the configured mailboxes, without duplicates."""
    out = []
    if os.getenv("NEWS_SMTP_PASSWORD"):
        out.append(("news", os.getenv("NEWS_SMTP_USER") or settings.FROM_ADDRESS, os.getenv("NEWS_SMTP_PASSWORD")))
    if os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"):
        out.append(("alerts", os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD")))
    seen, uniq = set(), []
    for label, user, pw in out:
        if user.lower() not in seen:
            seen.add(user.lower())
            uniq.append((label, user, pw))
    return uniq


def connect(user: str, password: str):
    host = os.getenv("IMAP_HOST") or "imap.ionos.com"
    port = int(os.getenv("IMAP_PORT") or "993")
    conn = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=60)
    conn.login(user, password)
    return conn


def _imap_date(d: _dt.datetime) -> str:
    return f"{d.day:02d}-{_MONTHS[d.month - 1]}-{d.year}"


def _uid_of(meta: bytes) -> str:
    m = re.search(rb"UID (\d+)", meta)
    return m.group(1).decode() if m else ""


def _size_of(meta: bytes) -> int:
    m = re.search(rb"RFC822\.SIZE (\d+)", meta)
    return int(m.group(1)) if m else 0


def _headers(raw: bytes) -> tuple:
    import email
    h = email.message_from_bytes(raw)
    return str(h.get("From") or ""), str(h.get("Subject") or ""), str(h.get("Content-Type") or "")


def scan(conn, label: str, days: int, now: _dt.datetime, readonly: bool) -> list:
    """Bounce reports in INBOX from the last `days` days: [{'uid', 'recipients', 'at', 'foreign', 'ids'}]."""
    typ, _ = conn.select("INBOX", readonly=readonly)
    if typ != "OK":
        raise RuntimeError("INBOX not selectable")
    since = _imap_date(now - _dt.timedelta(days=days))
    typ, data = conn.uid("SEARCH", None, "SINCE", since, "UNKEYWORD", DONE_KEYWORD)
    uids = (data[0] or b"").split()[-MAX_MESSAGES:] if typ == "OK" and data else []
    candidates = []
    for i in range(0, len(uids), 200):
        chunk = b",".join(uids[i:i + 200]).decode()
        typ, data = conn.uid("FETCH", chunk, "(RFC822.SIZE BODY.PEEK[HEADER.FIELDS (FROM SUBJECT CONTENT-TYPE)])")
        for item in data or []:
            if isinstance(item, tuple) and len(item) >= 2:
                frm, subj, ctype = _headers(item[1])
                if bounces.is_candidate(frm, subj, ctype) and _size_of(item[0]) <= MAX_SIZE:
                    candidates.append(_uid_of(item[0]))
    reports = []
    for uid in filter(None, candidates):
        typ, data = conn.uid("FETCH", uid, "(BODY.PEEK[])")
        raw = next((it[1] for it in data or [] if isinstance(it, tuple) and len(it) >= 2), None)
        if not raw:
            continue
        p = bounces.parse(raw)
        p["uid"] = uid
        p["mailbox"] = label
        p["ids"] = {addr: bounces.report_id(label, p["message_id"], f"uid:{uid}:{p['at']}", addr)
                    for addr, _ in p["recipients"]}
        reports.append(p)
    return reports


def verdict(reports: list, now: _dt.datetime) -> dict:
    """What the rules decide for these reports alone: {address: 'hard'|'soft'} for inactive addresses."""
    floor = now.timestamp() - SOFT_DAYS * 86400
    hard, soft = set(), {}
    for r in reports:
        if r["foreign"]:
            continue
        for addr, kind in r["recipients"]:
            if kind == "hard":
                hard.add(addr)
            elif (r["at"] or now.timestamp()) >= floor:
                soft[addr] = soft.get(addr, 0) + 1
    out = {a: "hard" for a in hard}
    out.update({a: "soft" for a, n in soft.items() if n >= SOFT_LIMIT and a not in hard})
    return out


def payload(reports: list, now: _dt.datetime) -> list:
    return [{"hash": links.email_hash(addr), "type": kind, "at": int(r["at"] or now.timestamp()), "id": r["ids"][addr]}
            for r in reports if not r["foreign"] for addr, kind in r["recipients"]]


def wp_post(path: str, body: dict):
    headers = {"Content-Type": "application/json", "Accept": "application/json", **settings.wp_auth_header()}
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}", data=json.dumps(body).encode(),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def target_folder(conn) -> str:
    """Processed-bounces, under INBOX when the server keeps every folder there (e.g. INBOX.Sent)."""
    typ, data = conn.list()
    names, delim = [], "/"
    for line in data or []:
        if not isinstance(line, bytes):
            continue
        m = re.match(rb'\((?P<flags>[^)]*)\) (?:"(?P<d>[^"]*)"|NIL) (?P<name>.+)$', line)
        if not m:
            continue
        delim = (m.group("d") or b"/").decode() or delim
        names.append(m.group("name").decode(errors="replace").strip().strip('"'))
    others = [n for n in names if n.upper() != "INBOX"]
    prefix = "INBOX" + delim if others and all(n.upper().startswith("INBOX" + delim) for n in others) else ""
    target = prefix + FOLDER
    if target not in names:
        conn.create(f'"{target}"')
    return target


def move(conn, uids: list, folder: str) -> int:
    if not uids:
        return 0
    uidset = ",".join(uids)
    caps = getattr(conn, "capabilities", ()) or ()
    if "MOVE" in caps or b"MOVE" in caps:
        typ, _ = conn.uid("MOVE", uidset, f'"{folder}"')
    else:
        typ, _ = conn.uid("COPY", uidset, f'"{folder}"')
        if typ == "OK":
            conn.uid("STORE", uidset, "+FLAGS", f"({DONE_KEYWORD})")
    return len(uids) if typ == "OK" else 0


def subscriber_hashes():
    """(active subscriber hashes, already-inactive hashes) or (None, None) when WordPress can't be read."""
    try:
        emails = subscribers.parse_subscribers(subscribers._get_json("ipob/v1/subscribers"))
        suppressed = subscribers.parse_suppressions(subscribers._get_json("ipob/v1/mail-suppressions"))
    except Exception as e:
        print(f"[BOUNCES] subscriber list unavailable ({type(e).__name__}); subscriber overlap not counted")
        return None, None
    return {links.email_hash(e) for e in emails}, suppressed


def main(argv=None, connect_fn=connect, post_fn=wp_post, subs_fn=subscriber_hashes, now=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="read-only: count, do not save or move anything")
    ap.add_argument("--days", type=int, default=90, help="look at reports from the last N days (default 90)")
    ap.add_argument("--no-move", action="store_true", help="apply but leave the reports in INBOX")
    args = ap.parse_args(argv)
    now = now or _dt.datetime.now(_dt.timezone.utc)
    boxes = mailboxes()
    if not boxes:
        print("[BOUNCES] no mailbox credentials (NEWS_SMTP_PASSWORD / SMTP_USER + SMTP_PASSWORD); nothing to do")
        return 0
    mode = "DRY RUN (read-only)" if args.dry_run else "apply"
    print(f"[BOUNCES] {mode}: {len(boxes)} mailbox(es), reports from the last {args.days} days")

    conns, all_reports, failed = {}, [], 0
    for label, user, pw in boxes:
        try:
            conn = connect_fn(user, pw)
            reports = scan(conn, label, args.days, now, readonly=args.dry_run)
        except Exception as e:
            failed += 1
            print(f"[BOUNCES] {label}: mailbox unavailable ({type(e).__name__})")
            continue
        conns[label] = conn
        all_reports += reports
        n_rcpt = sum(len(r["recipients"]) for r in reports if not r["foreign"])
        hard = sum(1 for r in reports if not r["foreign"] for _, k in r["recipients"] if k == "hard")
        print(f"[BOUNCES] {label}: {len(reports)} bounce report(s): {n_rcpt} failed recipient(s) "
              f"({hard} hard, {n_rcpt - hard} soft), "
              f"{sum(1 for r in reports if r['foreign'])} ignored (not sent by us), "
              f"{sum(1 for r in reports if not r['foreign'] and not r['recipients'])} unrecognised")

    decided = verdict(all_reports, now)
    n_hard = sum(1 for k in decided.values() if k == "hard")
    print(f"[BOUNCES] from these reports: {len(decided)} address(es) to mark inactive "
          f"({n_hard} hard bounce, {len(decided) - n_hard} with {SOFT_LIMIT}+ soft bounces in {SOFT_DAYS} days)")
    active, inactive = subs_fn()
    if active is not None:
        hashes = {links.email_hash(a) for a in decided}
        current = hashes & active
        print(f"[BOUNCES] of these, {len(current)} are on the subscriber list "
              f"({len(current & inactive)} already inactive, {len(current - inactive)} would stop receiving emails)")

    reports = payload(all_reports, now)
    applied = False
    if reports:
        try:
            res = post_fn("ipob/v1/mail-bounces", {"bounces": reports, "dry_run": bool(args.dry_run)})
            applied = not args.dry_run
            print(f"[BOUNCES] WordPress{' (dry run)' if args.dry_run else ''}: {res.get('received', 0)} report(s), "
                  f"{res.get('duplicates', 0)} already processed, {res.get('newly_inactive', 0)} newly inactive, "
                  f"{res.get('inactive_total', 0)} inactive in total")
        except urllib.error.HTTPError as e:
            hint = " (is ipob-mail 1.2.1 active?)" if e.code == 404 else ""
            print(f"[BOUNCES] WordPress refused the reports: HTTP {e.code}{hint}; nothing moved")
            if not args.dry_run:
                print("::warning::Bounce reports were not applied; see the log")
        except Exception as e:
            print(f"[BOUNCES] WordPress unavailable ({type(e).__name__}); nothing moved")
    else:
        print("[BOUNCES] nothing to report to WordPress")

    moved = 0
    if not args.dry_run and not args.no_move:
        for label, conn in conns.items():
            done = [r["uid"] for r in all_reports if r["mailbox"] == label and (r["foreign"] or (applied and r["recipients"]))]
            if not done:
                continue
            try:
                moved += move(conn, done, target_folder(conn))
            except Exception as e:
                print(f"[BOUNCES] {label}: could not move processed reports ({type(e).__name__})")
        print(f"[BOUNCES] moved {moved} processed report(s) to {FOLDER}")
    for conn in conns.values():
        try:
            conn.logout()
        except Exception:
            pass
    return 1 if failed == len(boxes) else 0


if __name__ == "__main__":
    sys.exit(main())
