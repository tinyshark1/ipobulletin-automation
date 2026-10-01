"""
Bounce (non-delivery report) parsing for tools/process_bounces.py.

Two formats are understood:
  * RFC 3464 delivery status notifications: multipart/report with a message/delivery-status part, one block per
    recipient with Final-Recipient, Action and Status. Status 5.x.x = hard, 4.x.x = soft.
  * Exim-style plain-text reports, which is what IONOS sends ("Mail delivery failed: returning message to
    sender", "Warning: message ... delayed"): the failed addresses are listed on their own indented lines, with
    the remote server's reply (e.g. "550 5.1.1 ... User unknown") below each.

Backscatter guard: when the returned original message (or its headers) is included and was not sent From our
own domain, the report is ignored. Recipients at our own domain are ignored too.
Addresses are returned to the caller only, never printed.
"""
from __future__ import annotations

import email
import email.policy
import hashlib
import re
from email.message import Message
from email.utils import parseaddr, parsedate_to_datetime

OWN_DOMAIN = "ipobulletin.com"

_ADDR = r"[A-Za-z0-9._%+'=-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
_ADDR_RE = re.compile(_ADDR)
_ENHANCED = re.compile(r"\b([245])\.\d{1,3}\.\d{1,3}\b")
_BASIC = re.compile(r"(?:^|\s)([245])\d\d(?:[\s-]|$)")
_SUBJECT = re.compile(r"(mail delivery failed|undeliver|delivery status notification|returned mail|"
                      r"delivery failure|failure notice|non-delivery|warning: message .* delayed|"
                      r"delivery has failed|could not be delivered)", re.I)
_SENDER = re.compile(r"(mailer-daemon|postmaster|mail delivery)", re.I)


def is_candidate(from_header: str, subject: str, content_type: str) -> bool:
    """Cheap check on headers before the full message is fetched."""
    return bool(_SENDER.search(from_header or "") or _SUBJECT.search(subject or "")
                or "multipart/report" in (content_type or "").lower())


def classify(status: str = "", text: str = "", default: str = "") -> str:
    """'hard' | 'soft' | '' from a DSN Status value or an SMTP reply text."""
    m = _ENHANCED.search(status or "") or _ENHANCED.search(text or "")
    if m:
        return {"5": "hard", "4": "soft"}.get(m.group(1), "")
    m = _BASIC.search(text or "")
    if m:
        return {"5": "hard", "4": "soft"}.get(m.group(1), "")
    return default


def _domain(addr: str) -> str:
    return addr.rsplit("@", 1)[-1].lower() if "@" in addr else ""


def _own(addr: str) -> bool:
    d = _domain(addr)
    return d == OWN_DOMAIN or d.endswith("." + OWN_DOMAIN)


def _text(part: Message) -> str:
    try:
        payload = part.get_payload(decode=True)
        if payload is None:
            return str(part.get_payload())
        return payload.decode(part.get_content_charset() or "utf-8", "replace")
    except Exception:
        return ""


def _original_from(msg: Message, body: str) -> str | None:
    """From address of the returned original, or None when it isn't included."""
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype == "message/rfc822":
            inner = part.get_payload()
            inner = inner[0] if isinstance(inner, list) and inner else inner
            if isinstance(inner, Message) and inner.get("From"):
                return parseaddr(str(inner.get("From")))[1]
        if ctype == "text/rfc822-headers":
            m = re.search(r"^From:\s*(.+)$", _text(part), re.M | re.I)
            if m:
                return parseaddr(m.group(1))[1]
    m = re.search(r"-{3,}\s*This is a copy of the message.*?$(.*)", body, re.S | re.I | re.M)
    if m:
        f = re.search(r"^From:\s*(.+)$", m.group(1), re.M | re.I)
        if f:
            return parseaddr(f.group(1))[1]
    return None


def _from_dsn(msg: Message) -> list:
    out = []
    for part in msg.walk():
        if part.get_content_type() != "message/delivery-status":
            continue
        blocks = part.get_payload()
        if not isinstance(blocks, list):          # some servers send it unparsed: split on blank lines
            blocks = [email.message_from_string(b) for b in re.split(r"\n\s*\n", _text(part)) if b.strip()]
        for block in blocks:
            rcpt = block.get("Final-Recipient") or block.get("Original-Recipient")
            if not rcpt:
                continue
            addr = _ADDR_RE.search(str(rcpt).split(";", 1)[-1])
            action = str(block.get("Action") or "").strip().lower()
            if not addr or action in ("delivered", "relayed", "expanded"):
                continue
            kind = classify(str(block.get("Status") or ""), str(block.get("Diagnostic-Code") or ""),
                            default="soft" if action == "delayed" else "")
            if action == "delayed":
                kind = "soft"                      # a delay is never a hard bounce, whatever the code
            if kind:
                out.append((addr.group(0), kind))
    return out


def _from_text(body: str) -> list:
    """Exim / IONOS plain-text report."""
    body = body.replace("\r\n", "\n")
    body = re.split(r"\n-{3,}\s*(?:This is a copy of the message|The header of the original message)", body, 1, re.I)[0]
    permanent = re.search(r"permanent error", body, re.I) is not None
    delayed = re.search(r"has not yet been delivered|delivery attempts will continue|temporary error", body, re.I) is not None
    m = re.search(r"(following address(?:\(es\))? failed:|address(?:es)? to which the message has not yet been "
                  r"delivered (?:is|are):|could not be delivered to the following recipients?:?)\s*\n", body, re.I)
    if not m:
        return []
    section = body[m.end():]
    out, current, reply = [], None, []

    def flush():
        if current:
            default = "soft" if delayed and not permanent else ("hard" if permanent else "")
            kind = "soft" if delayed and not permanent else classify("", " ".join(reply), default=default)
            if kind:
                out.append((current, kind))

    for line in section.split("\n"):
        stripped = line.strip()
        alone = re.fullmatch(r"<?(" + _ADDR + r")>?(?:\s*\(.*\))?:?", stripped)
        if alone and (line.startswith("  ") and not line.startswith("    ") or not line.startswith(" ")):
            flush()
            current, reply = alone.group(1), []
        elif current and stripped:
            reply.append(stripped)
    flush()
    return out


def parse(raw: bytes) -> dict:
    """{'bounce': bool, 'recipients': [(address, 'hard'|'soft')], 'foreign': bool, 'at': unix time | None,
    'message_id': str}. 'bounce' is False for ordinary mail."""
    msg = email.message_from_bytes(raw, policy=email.policy.compat32)
    subject, sender = str(msg.get("Subject") or ""), str(msg.get("From") or "")
    result = {"bounce": False, "recipients": [], "foreign": False, "at": None,
              "message_id": str(msg.get("Message-ID") or "").strip()}
    try:
        result["at"] = int(parsedate_to_datetime(str(msg.get("Date"))).timestamp()) if msg.get("Date") else None
    except Exception:
        result["at"] = None
    if not is_candidate(sender, subject, msg.get_content_type()):
        return result
    body = "\n".join(_text(p) for p in msg.walk() if p.get_content_type() == "text/plain")
    recips = _from_dsn(msg) or _from_text(body)
    result["bounce"] = bool(recips) or msg.get_content_type() == "multipart/report"
    orig = _original_from(msg, body)
    if orig and not _own(orig):
        result["foreign"] = True
        return result
    seen, clean = set(), []
    for addr, kind in recips:
        a = addr.strip().lower()
        if _own(a) or (a, kind) in seen:
            continue
        seen.add((a, kind))
        clean.append((a, kind))
    # one verdict per address: hard wins over soft within the same report
    hard = {a for a, k in clean if k == "hard"}
    result["recipients"] = [(a, k) for a, k in clean if k == "hard" or a not in hard]
    return result


def report_id(mailbox: str, message_id: str, fallback: str, address: str) -> str:
    """Stable id per (bounce message, recipient) so a re-read message is never counted twice."""
    key = f"{mailbox.lower()}|{message_id or fallback}|{address.lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]
