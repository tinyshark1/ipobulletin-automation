"""Part 11: the one "open today / closing soon" line, shared by the Morning Brief and the welcome email.

This partial renders the line from the SAME status function the site uses, so the email and the page can never
disagree. It is a pure function over rows; it does not touch any mailer send logic.
"""
from __future__ import annotations

def open_line(rows: list[dict], today: str | None = None) -> str:
    """Return 'Open today: X, Y · Closing soon: Z' or '' when nothing is relevant."""
    from datetime import date, timedelta
    today_d = date.fromisoformat(today) if today else date.today()
    open_now, closing_soon = [], []
    for r in rows:
        try:
            close = date.fromisoformat(str(r.get("close_date", ""))[:10])
        except ValueError:
            continue
        if close < today_d:
            continue
        days = (close - today_d).days
        name = (r.get("name") or "").strip()
        if not name:
            continue
        if days <= 0:
            open_now.append(name)
        elif days <= 3:
            closing_soon.append(f"{name} ({close.strftime('%d %b')})")
    parts = []
    if open_now:
        parts.append("Open today: " + ", ".join(open_now))
    if closing_soon:
        parts.append("Closing soon: " + ", ".join(closing_soon))
    return " · ".join(parts)
