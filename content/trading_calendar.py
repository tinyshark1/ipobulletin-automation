"""
Trading calendar and market holiday logic for Indian primary and secondary markets (NSE/BSE).
Used by article_generator.py and writing_engine_v2.py to prevent false claims of trading
occurring on weekends (Saturday/Sunday) or national exchange trading holidays.
"""
from __future__ import annotations

import datetime
from typing import Optional, Set

# Official NSE/BSE Trading Holidays for 2026 (Cash / Equity Segment)
NSE_TRADING_HOLIDAYS_2026: Set[datetime.date] = {
    datetime.date(2026, 1, 26),  # Republic Day
    datetime.date(2026, 3, 3),   # Holi
    datetime.date(2026, 3, 24),  # Ram Navami
    datetime.date(2026, 4, 3),   # Good Friday
    datetime.date(2026, 4, 14),  # Dr. Baba Saheb Ambedkar Jayanti
    datetime.date(2026, 5, 1),   # Maharashtra Day
    datetime.date(2026, 6, 17),  # Bakri Eid / Eid ul-Adha
    datetime.date(2026, 8, 15),  # Independence Day (Saturday)
    datetime.date(2026, 9, 14),  # Ganesh Chaturthi
    datetime.date(2026, 10, 2),  # Mahatma Gandhi Jayanti (Friday)
    datetime.date(2026, 10, 20), # Dussehra (Tuesday)
    datetime.date(2026, 11, 8),  # Diwali Laxmi Pujan (Sunday)
    datetime.date(2026, 11, 9),  # Diwali Balipratipada (Monday)
    datetime.date(2026, 11, 24), # Guru Nanak Jayanti (Tuesday)
    datetime.date(2026, 12, 25), # Christmas (Friday)
}


def is_trading_day(dt: Optional[datetime.datetime | datetime.date] = None) -> bool:
    """
    Returns True if the given date is an active NSE/BSE trading day (Monday-Friday, non-holiday).
    Returns False for weekends (Saturday/Sunday) and official exchange holidays.
    """
    if dt is None:
        dt = datetime.datetime.now()
    d = dt.date() if isinstance(dt, datetime.datetime) else dt

    # Check weekend (5 = Saturday, 6 = Sunday)
    if d.weekday() in (5, 6):
        return False

    # Check exchange holiday
    if d in NSE_TRADING_HOLIDAYS_2026:
        return False

    return True


def get_last_trading_date(dt: Optional[datetime.datetime | datetime.date] = None) -> datetime.date:
    """
    Returns the most recent previous date that was an active NSE/BSE trading day.
    If dt is a trading day, this returns the *previous* trading day or dt depending on context.
    For non-trading days, it steps backward until finding the last active trading session.
    """
    if dt is None:
        dt = datetime.datetime.now()
    d = dt.date() if isinstance(dt, datetime.datetime) else dt

    # Always step back at least one day if on a non-trading day, or to find the last closed session
    step = datetime.timedelta(days=1)
    target = d - step if not is_trading_day(d) else d - step

    while not is_trading_day(target):
        target -= step

    return target


def get_dateline_trading_phrase(dt: Optional[datetime.datetime | datetime.date] = None) -> str:
    """
    Returns the appropriate dateline phrase for journalistic attribution:
    - On an active trading day: 'During trading on <Weekday>'
    - On a weekend or holiday: 'As of <Last Trading Date>' (e.g. 'As of Friday, October 16, 2026')
    """
    if dt is None:
        dt = datetime.datetime.now()
    d = dt.date() if isinstance(dt, datetime.datetime) else dt

    if is_trading_day(d):
        weekday_name = dt.strftime("%A") if isinstance(dt, datetime.datetime) else dt.strftime("%A")
        return f"During trading on {weekday_name}"
    else:
        last_trading = get_last_trading_date(d)
        formatted_date = last_trading.strftime("%A, %B %d, %Y")
        return f"As of {formatted_date}"
