"""Bounce parsing (mailer/bounces.py) and IMAP processing (tools/process_bounces.py) with a fake IMAP server."""
import datetime as _dt
import io
import urllib.error

from mailer import bounces, links
from tools import process_bounces as pb

NOW = _dt.datetime(2026, 10, 1, 1, 17, tzinfo=_dt.timezone.utc)
SUB_HARD, SUB_SOFT, SUB_FULL = "gone.reader@example.com", "slow.reader@example.net", "full.box@example.org"


def dsn(rcpt, status, action="failed", sender="news@ipobulletin.com", date="Sat, 26 Sep 2026 10:00:00 +0000", mid="<d1@mx>"):
    return (
        f"From: Mail Delivery System <MAILER-DAEMON@mx.example.com>\r\nTo: {sender}\r\n"
        f"Subject: Delivery Status Notification (Failure)\r\nDate: {date}\r\nMessage-ID: {mid}\r\nMIME-Version: 1.0\r\n"
        'Content-Type: multipart/report; report-type=delivery-status; boundary="B"\r\n\r\n'
        "--B\r\nContent-Type: text/plain\r\n\r\nYour message could not be delivered.\r\n"
        "--B\r\nContent-Type: message/delivery-status\r\n\r\n"
        "Reporting-MTA: dns; mx.example.com\r\n\r\n"
        f"Final-Recipient: rfc822; {rcpt}\r\nAction: {action}\r\nStatus: {status}\r\n"
        f"Diagnostic-Code: smtp; {status[0]}50 {status} mailbox problem\r\n\r\n"
        f"--B\r\nContent-Type: text/rfc822-headers\r\n\r\nFrom: IPO Bulletin <{sender}>\r\nSubject: Morning Brief\r\n\r\n"
        "--B--\r\n"
    ).encode()


def ionos(lines, sender="alerts@ipobulletin.com", permanent=True, mid="<i1@kundenserver>",
          date="Fri, 25 Sep 2026 18:00:00 +0200"):
    kind = "This is a permanent error." if permanent else "This is a temporary error."
    return (
        "From: Mail Delivery System <MAILER-DAEMON@mout.kundenserver.de>\r\nTo: alerts@ipobulletin.com\r\n"
        f"Subject: Mail delivery failed: returning message to sender\r\nDate: {date}\r\nMessage-ID: {mid}\r\n"
        "Content-Type: text/plain; charset=us-ascii\r\n\r\n"
        "This message was created automatically by mail delivery software.\r\n\r\n"
        "A message that you sent could not be delivered to one or more of its\r\n"
        f"recipients. {kind} The following address(es) failed:\r\n\r\n"
        + "".join(lines)
        + "\r\n------ This is a copy of the message, including all the headers. ------\r\n"
        f"From: IPO Bulletin Alert <{sender}>\r\nSubject: [IPO Bulletin Alert] New post\r\n\r\nHello\r\n"
    ).encode()


IONOS_TWO = ionos([
    f"  {SUB_HARD}\r\n    host mx.example.com [192.0.2.1]\r\n    SMTP error from remote mail server after RCPT TO:<{SUB_HARD}>:\r\n"
    "    550 5.1.1 <gone.reader@example.com>: Recipient address rejected: User unknown\r\n",
    f"  {SUB_FULL}\r\n    host mx.example.org [192.0.2.2]\r\n    452 4.2.2 Mailbox full\r\n",
])
DELAY = (
    "From: Mail Delivery System <MAILER-DAEMON@mout.kundenserver.de>\r\nSubject: Warning: message 1abcDE-000 delayed 24 hours\r\n"
    "Date: Sat, 26 Sep 2026 18:00:00 +0200\r\nMessage-ID: <w1@kundenserver>\r\nContent-Type: text/plain\r\n\r\n"
    "This message was created automatically by mail delivery software.\r\n"
    "A message that you sent has not yet been delivered to one or more of its\r\nrecipients after more than 24 hours on the queue.\r\n\r\n"
    "The address to which the message has not yet been delivered is:\r\n\r\n"
    f"  {SUB_SOFT}\r\n    host mx.example.net: 421 4.7.0 Try again later\r\n\r\n"
    "No action is required on your part. Delivery attempts will continue for some time.\r\n"
).encode()
BACKSCATTER = ionos([f"  {SUB_HARD}\r\n    550 5.1.1 User unknown\r\n"], sender="spammer@elsewhere.example", mid="<x@kundenserver>")
ORDINARY = b"From: A Reader <reader@example.com>\r\nSubject: Thanks for the brief\r\nContent-Type: text/plain\r\n\r\nGreat email!\r\n"


# ---- parsing --------------------------------------------------------------------------------------------
def test_rfc3464_hard_and_soft():
    p = bounces.parse(dsn(SUB_HARD, "5.1.1"))
    assert p["bounce"] and p["recipients"] == [(SUB_HARD, "hard")] and not p["foreign"]
    assert p["at"] == int(_dt.datetime(2026, 9, 26, 10, tzinfo=_dt.timezone.utc).timestamp())
    assert bounces.parse(dsn(SUB_SOFT, "4.2.2"))["recipients"] == [(SUB_SOFT, "soft")]
    assert bounces.parse(dsn(SUB_SOFT, "4.4.7", action="delayed"))["recipients"] == [(SUB_SOFT, "soft")]
    assert bounces.parse(dsn(SUB_SOFT, "2.0.0", action="delivered"))["recipients"] == []


def test_ionos_plain_text_report_uses_each_reply_code():
    p = bounces.parse(IONOS_TWO)
    assert p["bounce"] and sorted(p["recipients"]) == [(SUB_FULL, "soft"), (SUB_HARD, "hard")]


def test_ionos_permanent_without_code_is_hard_and_delay_is_soft():
    p = bounces.parse(ionos([f"  {SUB_HARD}\r\n    all relevant MX records point to non-existent hosts\r\n"]))
    assert p["recipients"] == [(SUB_HARD, "hard")]
    assert bounces.parse(DELAY)["recipients"] == [(SUB_SOFT, "soft")]


def test_backscatter_ordinary_mail_and_own_domain_are_ignored():
    assert bounces.parse(BACKSCATTER)["foreign"]
    assert bounces.parse(ORDINARY) == {**bounces.parse(ORDINARY), "bounce": False, "recipients": []}
    assert bounces.parse(dsn("contact@ipobulletin.com", "5.1.1"))["recipients"] == []


def test_report_id_is_stable_per_message_and_recipient():
    a = bounces.report_id("news", "<m1>", "uid:1", SUB_HARD)
    assert a == bounces.report_id("NEWS", "<m1>", "uid:9", SUB_HARD.upper()) and len(a) == 32
    assert a != bounces.report_id("news", "<m2>", "uid:1", SUB_HARD)


# ---- verdict: hard at once, soft after 3 in 30 days ------------------------------------------------------
def rep(addr, kind, days_ago):
    return {"foreign": False, "recipients": [(addr, kind)], "at": NOW.timestamp() - days_ago * 86400}


def test_verdict_rules():
    v = pb.verdict([rep(SUB_HARD, "hard", 60), rep(SUB_SOFT, "soft", 1), rep(SUB_SOFT, "soft", 5), rep(SUB_SOFT, "soft", 29),
                    rep(SUB_FULL, "soft", 1), rep(SUB_FULL, "soft", 2), rep(SUB_FULL, "soft", 45)], NOW)
    assert v == {SUB_HARD: "hard", SUB_SOFT: "soft"}


# ---- end to end with a fake IMAP server -------------------------------------------------------------------
class FakeIMAP:
    def __init__(self, messages, move=True, folders=(b'(\\HasNoChildren) "/" "INBOX"', b'(\\HasNoChildren) "/" "Sent"')):
        self.messages = dict(messages)          # uid -> raw
        self.capabilities = ("IMAP4REV1", "MOVE") if move else ("IMAP4REV1",)
        self.folders, self.created, self.moved, self.copied, self.flagged = list(folders), [], [], [], []
        self.readonly = None

    def select(self, box, readonly=False):
        self.readonly = readonly
        return "OK", [b"1"]

    def list(self):
        return "OK", self.folders

    def create(self, name):
        self.created.append(name)
        return "OK", [b""]

    def logout(self):
        return "BYE", []

    def uid(self, cmd, *args):
        cmd = cmd.upper()
        if cmd == "SEARCH":
            return "OK", [" ".join(sorted(self.messages, key=int)).encode()]
        if cmd == "FETCH":
            out = []
            for u in args[0].split(","):
                raw = self.messages[u]
                part = raw.split(b"\r\n\r\n", 1)[0] + b"\r\n\r\n" if "HEADER" in args[1] else raw
                out += [(f"{u} (UID {u} RFC822.SIZE {len(raw)} BODY[] {{{len(part)}}}".encode(), part), b")"]
            return "OK", out
        if self.readonly:
            raise AssertionError("write command on a read-only mailbox")
        if cmd == "MOVE":
            self.moved += args[0].split(",")
            return "OK", [b""]
        if cmd == "COPY":
            self.copied += args[0].split(",")
            return "OK", [b""]
        if cmd == "STORE":
            self.flagged += args[0].split(",")
            return "OK", [b""]
        raise AssertionError(cmd)


def env(monkeypatch):
    monkeypatch.setenv("NEWS_SMTP_PASSWORD", "x-news")
    monkeypatch.setenv("SMTP_USER", "alerts@ipobulletin.com")
    monkeypatch.setenv("SMTP_PASSWORD", "x-alerts")
    monkeypatch.delenv("NEWS_SMTP_USER", raising=False)


def run(monkeypatch, capsys, argv, boxes, post=None, subs=None):
    env(monkeypatch)
    posted = []

    def post_fn(path, body):
        posted.append((path, body))
        if post:
            return post(path, body)
        return {"received": len(body["bounces"]), "duplicates": 0, "newly_inactive": 2, "inactive_total": 2}

    rc = pb.main(argv, connect_fn=lambda user, pw: boxes[user], post_fn=post_fn,
                 subs_fn=subs or (lambda: ({links.email_hash(SUB_HARD), links.email_hash("other@example.com")}, set())), now=NOW)
    return rc, posted, capsys.readouterr().out


def mailboxes(move=True):
    """news@ is the only mailbox read (alerts@ is never used, even when its old secrets are still set)."""
    folders = (b'(\\HasChildren) "." "INBOX"', b'(\\HasNoChildren) "." "INBOX.Sent"') if not move else None
    kw = {"move": False, "folders": folders} if not move else {}
    news = FakeIMAP({"1": dsn(SUB_HARD, "5.1.1"), "2": ORDINARY, "3": DELAY, "7": IONOS_TWO, "8": BACKSCATTER,
                     "9": dsn(SUB_SOFT, "4.2.2", mid="<s2>", date="Mon, 28 Sep 2026 10:00:00 +0000"),
                     "10": dsn(SUB_SOFT, "4.2.2", mid="<s3>", date="Tue, 29 Sep 2026 10:00:00 +0000")}, **kw)
    return {"news@ipobulletin.com": news}


def test_dry_run_reads_only_and_counts(monkeypatch, capsys):
    boxes = mailboxes()
    rc, posted, out = run(monkeypatch, capsys, ["--dry-run"], boxes)
    assert rc == 0 and all(b.readonly for b in boxes.values())
    assert not any(b.moved or b.copied or b.created for b in boxes.values())
    assert posted and posted[0][1]["dry_run"] is True
    # hard: SUB_HARD; soft: SUB_SOFT 3x (delay + 2 DSNs) -> inactive; SUB_FULL 1x soft -> counted only
    assert "2 address(es) to mark inactive (1 hard bounce, 1 with 3+ soft bounces in 30 days)" in out
    assert "of these, 1 are on the subscriber list (0 already inactive, 1 would stop receiving emails)" in out
    for secret_or_address in (SUB_HARD, SUB_SOFT, SUB_FULL, "x-news", "x-alerts", "@ipobulletin.com"):
        assert secret_or_address not in out


def test_apply_posts_hashes_then_moves_processed_reports(monkeypatch, capsys):
    boxes = mailboxes()
    rc, posted, out = run(monkeypatch, capsys, [], boxes)
    body = posted[0][1]
    assert rc == 0 and body["dry_run"] is False
    assert {r["hash"] for r in body["bounces"]} == {links.email_hash(a) for a in (SUB_HARD, SUB_SOFT, SUB_FULL)}
    assert all(set(r) == {"hash", "type", "at", "id"} for r in body["bounces"])
    news = boxes["news@ipobulletin.com"]
    assert news.moved == ["1", "3", "7", "8", "9", "10"] and news.created == ['"Processed-bounces"']  # ordinary mail stays
    assert "moved 6 processed report(s)" in out


def test_server_without_move_copies_and_flags_never_deletes(monkeypatch, capsys):
    boxes = mailboxes(move=False)
    rc, _, out = run(monkeypatch, capsys, [], boxes)
    news = boxes["news@ipobulletin.com"]
    assert rc == 0 and news.copied == ["1", "3", "7", "8", "9", "10"] and news.flagged == news.copied
    assert news.created == ['"INBOX.Processed-bounces"']


def test_alerts_mailbox_is_never_read(monkeypatch, capsys):
    boxes = mailboxes()
    logins = []

    def connect(user, pw):
        logins.append(user)
        return boxes[user]
    env(monkeypatch)
    pb.main(["--dry-run"], connect_fn=connect, post_fn=lambda *a: {"received": 0}, now=NOW,
            subs_fn=lambda: (set(), set()))
    assert logins == ["news@ipobulletin.com"]


def test_plugin_missing_means_nothing_moved(monkeypatch, capsys):
    boxes = mailboxes()

    def refuse(path, body):
        raise urllib.error.HTTPError(path, 404, "Not Found", {}, io.BytesIO(b""))
    rc, _, out = run(monkeypatch, capsys, [], boxes, post=refuse)
    assert rc == 0 and "is ipob-mail 1.2.1 active?" in out
    news = boxes["news@ipobulletin.com"]
    assert news.moved == ["8"]                                   # only the backscatter (not ours) is filed away


def test_unreachable_mailboxes_fail_the_run_without_leaking(monkeypatch, capsys):
    env(monkeypatch)

    def boom(user, pw):
        raise OSError(f"cannot log in as {user} with {pw}")
    rc = pb.main(["--dry-run"], connect_fn=boom, post_fn=lambda *a: {}, subs_fn=lambda: (None, None), now=NOW)
    out = capsys.readouterr().out
    assert rc == 1 and "mailbox unavailable (OSError)" in out and "x-news" not in out and "alerts@" not in out


def test_workflow_is_daily_pinned_and_dry_run_by_default_on_manual_runs():
    wf = (pb.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "bounces.yml").read_text(encoding="utf-8")
    assert "ubuntu-24.04" in wf and "cron:" in wf and "timeout-minutes:" in wf
    assert "default: true" in wf and "--dry-run" in wf
    assert "run: pip" not in wf and "setup-python" not in wf     # stdlib only: keeps Actions minutes low
