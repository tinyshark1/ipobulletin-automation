"""
Trading calendar and market holiday logic for Indian primary and secondary markets (NSE/BSE).
Official Exchange Trading Holiday Circular Reference:
NSE: https://www.nseindia.com/resources/exchange-communication-trading-holidays
BSE: https://www.bseindia.com/static/markets/equity/EQReports/Tra_Holidays.aspx

Used by article_generator.py and writing_engine_v2.py to prevent false claims of trading
occurring on weekends (Saturday/Sunday) or national exchange trading holidays, and to accurately
phrase time-of-day datelines (Ahead of market open, During trading, At market close).
"""
from __future__ import annotations

import datetime
import logging
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

# Mandatory time zone for Indian equity markets
IST = ZoneInfo("Asia/Kolkata")

# Market hours (IST)
MARKET_OPEN_TIME = datetime.time(9, 15)
MARKET_CLOSE_TIME = datetime.time(15, 30)

# Official NSE/BSE Trading Holidays by Year (Cash / Equity Segment)
# Official NSE Circular Reference: Ref No: NSE/CMTR/65542 / Exchange Communication Trading Holidays
# URL: https://www.nseindia.com/resources/exchange-communication-trading-holidays
# Summary: https://cleartax.in/s/stock-market-holidays
# Exact 16 Official Trading Holidays for 2026 (Excluding weekends like Independence Day 15 Aug on Saturday):
NSE_TRADING_HOLIDAYS_BY_YEAR: Dict[int, Dict[datetime.date, str]] = {
    2026: {
        datetime.date(2026, 1, 15): "Maharashtra Municipal / Local Elections",
        datetime.date(2026, 1, 26): "Republic Day",
        datetime.date(2026, 3, 3): "Holi",
        datetime.date(2026, 3, 26): "Ram Navami",
        datetime.date(2026, 3, 31): "Mahavir Jayanti",
        datetime.date(2026, 4, 3): "Good Friday",
        datetime.date(2026, 4, 14): "Dr. Baba Saheb Ambedkar Jayanti",
        datetime.date(2026, 5, 1): "Maharashtra Day",
        datetime.date(2026, 5, 28): "Bakri Id / Id-Ul-Zuha",
        datetime.date(2026, 6, 26): "Muharram",
        datetime.date(2026, 9, 14): "Ganesh Chaturthi",
        datetime.date(2026, 10, 2): "Mahatma Gandhi Jayanti",
        datetime.date(2026, 10, 20): "Dussehra",
        datetime.date(2026, 11, 10): "Diwali Balipratipada",
        datetime.date(2026, 11, 24): "Guru Nanak Jayanti",
        datetime.date(2026, 12, 25): "Christmas",
    }
}


def is_trading_holiday(d: datetime.date) -> Tuple[bool, Optional[str]]:
    """
    Checks if a given date is an official exchange trading holiday.
    If the year has no holiday list in NSE_TRADING_HOLIDAYS_BY_YEAR (e.g. 2027),
    logs a warning and safely falls back to weekend-only logic without crashing.
    Returns (is_holiday, holiday_name).
    """
    year_holidays = NSE_TRADING_HOLIDAYS_BY_YEAR.get(d.year)
    if year_holidays is None:
        logger.warning(
            f"No official exchange holiday calendar registered for year {d.year}. "
            "Falling back to weekend-only trading day detection without crashing."
        )
        return False, None
    if d in year_holidays:
        return True, year_holidays[d]
    return False, None


def is_trading_day(dt: Optional[datetime.datetime | datetime.date] = None) -> bool:
    """
    Returns True if the given date is an active NSE/BSE regular trading day (Monday-Friday, non-holiday).
    Returns False for weekends (Saturday/Sunday) and official exchange holidays.
    """
    if dt is None:
        dt = datetime.datetime.now(IST)
    elif isinstance(dt, datetime.datetime) and dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    d = dt.date() if isinstance(dt, datetime.datetime) else dt

    # Check weekend (5 = Saturday, 6 = Sunday)
    if d.weekday() in (5, 6):
        return False

    # Check exchange holiday
    holiday, _ = is_trading_holiday(d)
    if holiday:
        return False

    return True


def get_last_trading_date(dt: Optional[datetime.datetime | datetime.date] = None) -> datetime.date:
    """
    Returns the most recent previous date that was an active NSE/BSE trading day.
    """
    if dt is None:
        dt = datetime.datetime.now(IST)
    elif isinstance(dt, datetime.datetime) and dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    d = dt.date() if isinstance(dt, datetime.datetime) else dt

    step = datetime.timedelta(days=1)
    target = d - step
    while not is_trading_day(target):
        target -= step

    return target


def get_dateline_trading_phrase(dt: Optional[datetime.datetime | datetime.date] = None) -> str:
    """
    Returns the appropriate dateline phrase for journalistic attribution:
    - On weekends or holidays: 'As of <Last Trading Date>' (e.g. 'As of Friday, October 16, 2026')
    - On an active trading day:
      - Before 09:15 IST (e.g. 07:07 morning slot): 'Ahead of <Weekday>'s session'
      - Between 09:15 and 15:30 IST: 'During trading on <Weekday>'
      - After 15:30 IST: 'At <Weekday>'s close'
    Ensures timestamp is evaluated strictly in IST (Asia/Kolkata).
    """
    if dt is None:
        now_ist = datetime.datetime.now(IST)
    elif isinstance(dt, datetime.datetime):
        if dt.tzinfo is None:
            now_ist = dt.replace(tzinfo=IST)
        else:
            now_ist = dt.astimezone(IST)
    else:  # Date only -> treat as midday
        now_ist = datetime.datetime.combine(dt, datetime.time(12, 0), tzinfo=IST)

    d = now_ist.date()

    if not is_trading_day(d):
        last_trading = get_last_trading_date(d)
        formatted_date = last_trading.strftime("%A, %B %d, %Y")
        return f"As of {formatted_date}"

    weekday_name = now_ist.strftime("%A")
    t = now_ist.time()

    if t < MARKET_OPEN_TIME:
        return f"Ahead of {weekday_name}'s session"
    elif t <= MARKET_CLOSE_TIME:
        return f"During trading on {weekday_name}"
    else:
        return f"At {weekday_name}'s close"
