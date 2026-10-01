"""
Sending. Transports:
  * SMTP (IONOS): SMTP_HOST (default smtp.ionos.com), SMTP_PORT (587, STARTTLS; 465 = SSL).
    Primary login: the From mailbox (EMAIL_FROM, default news@ipobulletin.com) with NEWS_SMTP_PASSWORD.
    Fallback: SMTP_USER / SMTP_PASSWORD (the older alerts@ mailbox), used when NEWS_SMTP_PASSWORD is missing
    or its login fails; the From address then switches to that mailbox (IONOS only sends as the login).
  * Brevo transactional API (free tier 300/day): BREVO_API_KEY.
MAIL_TRANSPORT = auto (Brevo if BREVO_API_KEY is set, else SMTP if SMTP_USER/SMTP_PASSWORD are set) | smtp | brevo.

send_all() throttles (1 message per MAIL_THROTTLE_SECONDS, default 2 s) and logs counts only: never an
address, never a credential, and errors are reported by exception type only (SMTP errors can echo addresses).
"""
import json
import os
import smtplib
import ssl
import time
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from mailer import settings


@dataclass
class Message:
    to: str
    subject: str
    html: str
    text: str
    headers: dict = field(default_factory=dict)


def build_mime(msg: Message, from_address: str = None) -> EmailMessage:
    from_address = from_address or settings.FROM_ADDRESS
    m = EmailMessage()
    m["From"] = formataddr((settings.FROM_NAME, from_address))
    m["To"] = msg.to
    m["Subject"] = msg.subject
    m["Reply-To"] = settings.REPLY_TO
    m["Date"] = formatdate(localtime=False)
    m["Message-ID"] = make_msgid(domain=from_address.split("@")[-1])
    for k, v in msg.headers.items():
        m[k] = v
    m.set_content(msg.text, cte="quoted-printable")
    m.add_alternative(msg.html, subtype="html", cte="quoted-printable")
    return m


class SmtpSender:
    name = "smtp"

    def __init__(self):
        self.host = (os.getenv("SMTP_HOST") or "smtp.ionos.com")
        self.port = int((os.getenv("SMTP_PORT") or "587"))
        self._logins = self.logins()
        self.from_address = self._logins[0][0] if self._logins else settings.FROM_ADDRESS
        self._conn = None

    @staticmethod
    def logins() -> list:
        """[(user, password)] in order of preference: news@ (NEWS_SMTP_PASSWORD), then the alerts@ fallback."""
        out = []
        if os.getenv("NEWS_SMTP_PASSWORD"):
            out.append((os.getenv("NEWS_SMTP_USER") or settings.FROM_ADDRESS, os.getenv("NEWS_SMTP_PASSWORD")))
        if os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"):
            out.append((os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD")))
        return out

    @staticmethod
    def configured() -> bool:
        return bool(SmtpSender.logins())

    def _connect(self):
        ctx = ssl.create_default_context()
        if self.port == 465:
            return smtplib.SMTP_SSL(self.host, self.port, timeout=30, context=ctx)
        conn = smtplib.SMTP(self.host, self.port, timeout=30)
        conn.starttls(context=ctx)
        return conn

    def open(self):
        if not os.getenv("NEWS_SMTP_PASSWORD"):
            print("[MAIL] WARNING: NEWS_SMTP_PASSWORD not set; sending from the fallback mailbox")
        last = None
        for i, (user, password) in enumerate(self._logins):
            conn = self._connect()
            try:
                conn.login(user, password)
            except smtplib.SMTPAuthenticationError as e:
                last = e
                try:
                    conn.quit()
                except Exception:
                    pass
                if i + 1 < len(self._logins):
                    print("[MAIL] WARNING: SMTP login for the primary sender failed; trying the fallback mailbox")
                continue
            self._conn = conn
            self.from_address = user if "@" in user else settings.FROM_ADDRESS
            if i:
                print(f"[MAIL] WARNING: using fallback sender {self.from_address}")
            print(f"[MAIL] SMTP login OK ({self.host}:{self.port}); sending as {settings.FROM_NAME} <{self.from_address}>")
            return
        raise last or RuntimeError("no SMTP credentials")

    def send(self, msg: Message):
        if self._conn is None:
            self.open()
        self._conn.send_message(build_mime(msg, self.from_address))

    def close(self):
        if self._conn is not None:
            try:
                self._conn.quit()
            except Exception:
                pass
            self._conn = None


class BrevoSender:
    name = "brevo"
    API = "https://api.brevo.com/v3/smtp/email"

    def __init__(self):
        self._key = (os.getenv("BREVO_API_KEY") or "")

    @staticmethod
    def configured() -> bool:
        return bool(os.getenv("BREVO_API_KEY"))

    def payload(self, msg: Message) -> dict:
        return {
            "sender": {"name": settings.FROM_NAME, "email": settings.FROM_ADDRESS},
            "to": [{"email": msg.to}],
            "replyTo": {"email": settings.REPLY_TO},
            "subject": msg.subject,
            "htmlContent": msg.html,
            "textContent": msg.text,
            "headers": dict(msg.headers),
        }

    def open(self):
        pass

    def send(self, msg: Message):
        req = urllib.request.Request(
            self.API, data=json.dumps(self.payload(msg)).encode("utf-8"), method="POST",
            headers={"api-key": self._key, "Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status >= 300:
                raise RuntimeError(f"brevo status {resp.status}")

    def close(self):
        pass


class OutboxSender:
    """Collects messages instead of sending (tests, previews)."""
    name = "outbox"

    def __init__(self):
        self.sent = []

    def open(self):
        pass

    def send(self, msg: Message):
        self.sent.append(msg)

    def close(self):
        pass


def get_sender():
    """Configured transport, or None when no credentials are set (callers then send nothing)."""
    choice = (os.getenv("MAIL_TRANSPORT") or "auto").strip().lower()
    if choice == "brevo" or (choice == "auto" and BrevoSender.configured()):
        return BrevoSender() if BrevoSender.configured() else None
    if choice in ("smtp", "auto") and SmtpSender.configured():
        return SmtpSender()
    return None


def send_all(messages, sender, throttle: float = None, sleep=time.sleep, label: str = "email", on_sent=None) -> dict:
    """Sends each message with a pause between them. Returns and logs counts only.
    on_sent(message) is called after each successful send (e.g. to record who got an alert)."""
    throttle = settings.THROTTLE_SECONDS if throttle is None else throttle
    counts = {"sent": 0, "failed": 0, "errors": {}}
    messages = list(messages)
    if not messages:
        print(f"[MAIL] {label}: nothing to send")
        return counts
    try:
        sender.open()
    except Exception as e:
        counts["failed"] = len(messages)
        counts["errors"][type(e).__name__] = len(messages)
        code = f" {e.smtp_code}" if isinstance(e, smtplib.SMTPResponseException) else ""
        print(f"[MAIL] {label}: transport {sender.name} unavailable ({type(e).__name__}{code}); sent 0 of {len(messages)}")
        return counts
    try:
        for i, msg in enumerate(messages):
            if i:
                sleep(throttle)
            try:
                sender.send(msg)
                counts["sent"] += 1
                if on_sent:
                    on_sent(msg)
            except Exception as e:
                counts["failed"] += 1
                name = type(e).__name__
                counts["errors"][name] = counts["errors"].get(name, 0) + 1
                if isinstance(e, (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError)) and hasattr(sender, "_conn"):
                    sender._conn = None   # reconnect on the next message
    finally:
        sender.close()
    errs = ", ".join(f"{k}={v}" for k, v in sorted(counts["errors"].items()))
    print(f"[MAIL] {label}: sent {counts['sent']}, failed {counts['failed']} via {sender.name}"
          + (f" ({errs})" if errs else ""))
    return counts
