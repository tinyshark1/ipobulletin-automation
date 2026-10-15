"""
Autonomous Multi-Source IPO Calendar, GMP & Subscription Intelligence Engine.
IPO Bulletin (ipobulletin.com)

Cross-verifies real exchange data from BSE, NSE, Chittorgarh, IPOWatch,
and live stock feeds. Dynamically builds and updates:
- Page 1693: /ipo-calendar/
- Page 1694: /gmp-tracker/
- Page 1695: /subscription-tracker/

Operates completely autonomously without manual editing.
"""

import os
import re
import sys
import json
import html as html_lib
import urllib.request
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = DATA_DIR / "ipo_calendar_state.json"

from config import WP_URL
from publisher.wp_client import get_auth_header
from research.listed_register import lookup as _lookup_listed_company
from research.market_data import fetch_live_quote
from research import live_tracker_data as LT


def is_already_listed(name: str) -> bool:
    return bool(_lookup_listed_company(name))


# WordPress Page IDs
ABOUT_PAGE_ID = 11
CONTACT_PAGE_ID = 12
INDIAN_INDICES_PAGE_ID = 13
UPCOMING_IPOS_PAGE_ID = 14
OPEN_IPOS_PAGE_ID = 15
GMP_UPDATES_PAGE_ID = 16
LISTED_IPOS_PAGE_ID = 17
CHECK_ALLOTMENT_PAGE_ID = 1235
CALENDAR_PAGE_ID = 1693
GMP_PAGE_ID = 1694
SUBSCRIPTION_PAGE_ID = 1695

def fetch_json(url: str, timeout: int = 12) -> Optional[Any]:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[WARN] Failed fetching {url}: {e}")
        return None

def get_exchange_data() -> List[Dict[str, Any]]:
    """Fetches official BSE/NSE issues feed."""
    url = "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json"
    data = fetch_json(url)
    return data.get("ipos", []) if isinstance(data, dict) else []

NSE_WARM_URL = "https://www.nseindia.com/market-data/all-upcoming-issues-ipo"
NSE_UPCOMING_URL = "https://www.nseindia.com/api/all-upcoming-issues?category=ipo"


def fetch_nse_json(url: str = NSE_UPCOMING_URL, warm: str = NSE_WARM_URL, timeout: int = 20) -> Optional[Any]:
    """NSE answers its API only with the cookies its web page sets, so the page is opened first."""
    import http.cookiejar
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/128.0 Safari/537.36",
           "Accept": "application/json, text/plain, */*", "Accept-Language": "en-IN,en;q=0.9",
           "Referer": "https://www.nseindia.com/"}
    try:
        op.open(urllib.request.Request(warm, headers=hdr), timeout=timeout).read()
        with op.open(urllib.request.Request(url, headers=hdr), timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"[WARN] NSE upcoming issues unavailable ({type(e).__name__})")
        return None


def _band(text: Any) -> Any:
    nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text or ""))]
    if len(nums) >= 2:
        return {"min": min(nums[:2]), "max": max(nums[:2])}
    return {"max": nums[0]} if nums else None


def parse_nse_upcoming(payload: Any) -> List[Dict[str, Any]]:
    """NSE 'all upcoming issues' (official, free) in the exchange-feed shape the calendar renders."""
    rows = payload.get("data", []) if isinstance(payload, dict) else payload
    out = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict):
            continue
        name = (r.get("companyName") or r.get("company") or "").strip()
        if not name:
            continue
        out.append({"companyName": name, "symbol": r.get("symbol", ""),
                    "series": "SME" if str(r.get("series", "")).upper() in ("SME", "ST", "SM") else "EQ",
                    "priceBand": _band(r.get("issuePrice") or r.get("priceBand")),
                    "issueStartDate": r.get("issueStartDate") or "TBA", "issueEndDate": r.get("issueEndDate") or "TBA",
                    "status": "upcoming", "source": "NSE"})
    return out


def _name_key(name: str) -> str:
    k = re.sub(r"[^a-z0-9]", "", (name or "").lower())
    return re.sub(r"(limited|ltd)$", "", k)


def _pipeline_stem(name: str) -> str:
    """Two-token normalized stem to deduplicate short vs full pipeline names (e.g. 'Tonbo Imaging' vs 'Tonbo Imaging India')."""
    s = re.sub(r"\b(limited|ltd|india|private|pvt|technologies|services|upcoming)\b", " ", (name or "").lower())
    s = s.replace("bonfigloli", "bonfiglioli")
    tokens = [t for t in re.findall(r"[a-z0-9]+", s) if len(t) > 1]
    return " ".join(tokens[:2]) if tokens else _name_key(name)


def clean_pipeline_company_name(raw_name: Any) -> Optional[str]:
    """Sanitize raw pipeline company names and reject status/currency scraper artefacts."""
    if not raw_name or not isinstance(raw_name, str):
        return None
    s = raw_name.strip()
    if re.search(r"\b(closed|open)\s*$", s, flags=re.I):
        return None
    s = re.sub(r"\s+upcoming\s*$", "", s, flags=re.I).strip()
    s = re.sub(r"\s*\(u\)\s*$", "", s, flags=re.I).strip()
    if s.startswith("₹") or len(re.findall(r"[A-Za-z]", s)) < 4:
        return None
    if is_already_listed(s):
        return None
    return s


def fetch_api_upcoming_payload() -> Any:
    """Fetch upcoming & pipeline IPOs from api.ipobulletin.com/api/v1/ipos/upcoming."""
    return LT._safe(LT.http_get_json, LT._api_base() + LT.UPCOMING_PATH, LT._api_headers())


def parse_api_upcoming_and_pipeline(
    payload: Any,
    known_issues: Optional[List[Dict[str, Any]]] = None,
    now: Optional[datetime] = None,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Split api.ipobulletin.com `/api/v1/ipos/upcoming` into:
      1. `dated_upcoming`: issues with announced bidding dates (fed into `classify_calendar_issues`)
      2. `pipeline_upcoming`: undated SEBI DRHP/RHP & exchange-approval issues expected in coming months
    """
    now_ist = (now or datetime.now(LT.IST)).astimezone(LT.IST)
    today = now_ist.date()
    rows, _ = LT.records(payload)

    dated_upcoming: List[Dict[str, Any]] = []
    raw_pipeline: List[Dict[str, Any]] = []

    for r in rows:
        raw_status = str(r.get("status") or "").strip().lower()
        if raw_status == "closed":
            continue
        clean_name = clean_pipeline_company_name(
            r.get("ipo_name") or r.get("companyName") or r.get("name")
        )
        if not clean_name:
            continue

        open_d = LT.parse_date(r.get("open_date") or r.get("issueStartDate"))
        close_d = LT.parse_date(r.get("close_date") or r.get("issueEndDate"))
        if close_d and close_d < today:
            continue

        board_raw = str(r.get("issue_type") or r.get("board") or r.get("series") or "").strip().lower()
        series = "SME" if "sme" in board_raw else "EQ"
        band_low = LT.num(r.get("price_band_low"))
        band_high = LT.num(r.get("price_band_high"))
        price_band = None
        if band_low and band_high:
            price_band = {"min": band_low, "max": band_high}
        elif band_high:
            price_band = {"max": band_high}

        entry = {
            "companyName": clean_name,
            "symbol": str(r.get("symbol") or "").strip(),
            "series": series,
            "exchange": str(r.get("exchange") or "NSE / BSE").strip(),
            "priceBand": price_band,
            "issueSizeCr": LT.num(r.get("issue_size_cr")),
            "issueStartDate": open_d.isoformat() if open_d else "TBA",
            "issueEndDate": close_d.isoformat() if close_d else "TBA",
            "listingDate": r.get("listing_date"),
            "status": "open" if (open_d and close_d and open_d <= today <= close_d) else "upcoming",
            "source": "IPO Bulletin API",
        }

        if open_d or close_d:
            dated_upcoming.append(entry)
        else:
            raw_pipeline.append(entry)

    seen_stems = {
        _pipeline_stem(i.get("companyName") or i.get("name", ""))
        for i in list(known_issues or []) + dated_upcoming
        if (i.get("companyName") or i.get("name"))
    }
    seen_keys = {
        _name_key(i.get("companyName") or i.get("name", ""))
        for i in list(known_issues or []) + dated_upcoming
        if (i.get("companyName") or i.get("name"))
    }

    # Prefer longer, more complete official company names when deduplicating undated pipeline rows
    raw_pipeline.sort(key=lambda x: len(x["companyName"]), reverse=True)
    pipeline_upcoming: List[Dict[str, Any]] = []
    for item in raw_pipeline:
        k = _name_key(item["companyName"])
        stem = _pipeline_stem(item["companyName"])
        if not k or k in seen_keys or stem in seen_stems:
            continue
        seen_keys.add(k)
        seen_stems.add(stem)
        pipeline_upcoming.append(item)

    pipeline_upcoming.sort(
        key=lambda x: (0 if x.get("series") != "SME" else 1, x.get("companyName", ""))
    )
    return dated_upcoming, pipeline_upcoming


def _next_months_window(now_ist: datetime) -> str:
    """Return dynamic rolling 3-month window label (e.g. 'October – December 2026' or 'November 2026 – January 2027')."""
    end_month = ((now_ist.month + 1) % 12) + 1
    end_year = now_ist.year + (1 if now_ist.month + 2 > 12 else 0)
    end_dt = now_ist.replace(year=end_year, month=end_month, day=1)
    if end_year == now_ist.year:
        return f"{now_ist.strftime('%B')} – {end_dt.strftime('%B %Y')}"
    return f"{now_ist.strftime('%B %Y')} – {end_dt.strftime('%B %Y')}"


def merge_upcoming(upcoming: List[Dict], nse: List[Dict], known: List[Dict]) -> List[Dict]:
    """Exchange-feed upcoming issues plus NSE ones the feed doesn't have (any status) yet."""
    seen = {_name_key(i.get("companyName") or i.get("name", "")) for i in known}
    extra = [i for i in nse if _name_key(i["companyName"]) not in seen]
    return list(upcoming) + extra


def get_ipoalerts_data(status: str = "open") -> List[Dict[str, Any]]:
    """Fetches secondary BSE API feed."""
    url = f"https://api.ipoalerts.in/ipos?status={status}"
    data = fetch_json(url)
    return data.get("ipos", []) if isinstance(data, dict) else []

def get_ipofetch_gmp_data() -> List[Dict[str, Any]]:
    """Fetches secondary multi-tracker GMP feed."""
    url = "https://raw.githubusercontent.com/awesome-et/IPOFetch/main/data/ipos.json"
    data = fetch_json(url)
    return data.get("ipos", []) if isinstance(data, dict) else []

def format_sub(val: Any) -> str:
    if val is None or val == "":
        return "—"
    if isinstance(val, dict):
        val = val.get("timesSubscribed")
    try:
        num = float(val)
        return f"{num:.2f}x" if num > 0 else "—"
    except (ValueError, TypeError):
        return "—"

def format_price(band: Any, price: Any) -> str:
    if price is not None and str(price).strip() and str(price) != "None":
        try:
            return f"₹{float(price):,.0f}"
        except:
            return f"₹{price}"
    if isinstance(band, dict):
        mn = band.get("min")
        mx = band.get("max")
        if mn and mx:
            return f"₹{mn:,.0f} - ₹{mx:,.0f}"
        elif mx:
            return f"₹{mx:,.0f}"
    elif isinstance(band, str) and band:
        return f"₹{band}"
    return "TBA"


def format_date_short(val: Any) -> str:
    """Format an ISO or raw date string as '13 Oct 2026' (or 'TBA' if missing)."""
    if not val or str(val).strip().upper() in ("TBA", "NONE", "—", "-"):
        return "TBA"
    d = LT.parse_date(val)
    if d:
        return d.strftime("%d %b %Y")
    return str(val).strip()


def format_date_window(open_val: Any, close_val: Any) -> str:
    """Format a start/end date pair compactly, e.g. '05 – 07 Oct 2026' or '29 Sep – 03 Oct 2026'."""
    d1 = LT.parse_date(open_val)
    d2 = LT.parse_date(close_val)
    if d1 and d2:
        if d1.year == d2.year and d1.month == d2.month:
            return f"{d1.strftime('%d')} – {d2.strftime('%d %b %Y')}"
        if d1.year == d2.year:
            return f"{d1.strftime('%d %b')} – {d2.strftime('%d %b %Y')}"
        return f"{d1.strftime('%d %b %Y')} – {d2.strftime('%d %b %Y')}"
    return f"{format_date_short(open_val)} – {format_date_short(close_val)}"


_SITE_TAGLINE_SLOGAN = (
    "Live IPO GMP Today, Upcoming Mainboard & SME IPO Calendar, Subscription & Allotment Status"
)

_RETOUCHED_BRAND_DESC = (
    "India’s independent IPO news and equity research desk — tracking live IPO GMP today, "
    "upcoming Mainboard and SME IPO calendars, QIB, NII and Retail subscription status, "
    "Link Intime and KFintech allotment portals, and NSE/BSE listing gains."
)

_TRACKER_RESPONSIVE_CSS = (
    '<style class="ipob-tracker-responsive-css">'
    '.ipob-post-page{max-width:1240px !important;grid-template-columns:minmax(0,1fr) 320px !important;gap:32px !important;align-items:start !important;}'
    '@media (min-width:1500px){.ipob-post-page{max-width:1400px !important;grid-template-columns:minmax(0,1fr) 340px !important;gap:36px !important;}}'
    '.ipob-post-page .ipob-post-main,.ipob-post-main,.ipob-post-article{max-width:100% !important;width:100% !important;min-width:0 !important;}'
    '.ipob-calendar-container,.ipob-open-ipos-container,.ipob-upcoming-ipos-container,.ipob-gmp-container,.ipob-sub-container{max-width:100% !important;width:100% !important;margin:0 !important;}'
    '.filter-bar .filter-btn,a.filter-btn{min-height:40px !important;min-width:44px !important;display:inline-flex !important;align-items:center !important;justify-content:center !important;padding:10px 18px !important;}'
    '.ipob-kpi-grid{display:grid !important;grid-template-columns:repeat(4,minmax(0,1fr)) !important;gap:14px !important;margin:0 0 28px 0 !important;width:100% !important;}'
    '.ipob-kpi-grid--3{grid-template-columns:repeat(3,minmax(0,1fr)) !important;}'
    '.ipob-kpi-card{border-radius:8px !important;padding:16px 18px !important;min-width:0 !important;display:flex !important;flex-direction:column !important;justify-content:center !important;}'
    '.ipob-kpi-card br,.ipob-sec-heading br,.table-responsive-wrapper br,.table-responsive-wrapper p{display:none !important;}'
    '.ipob-sec-heading{font-size:1.25rem !important;line-height:1.35 !important;margin:30px 0 12px 0 !important;display:flex !important;align-items:center !important;gap:10px !important;flex-wrap:nowrap !important;word-break:normal !important;overflow-wrap:break-word !important;}'
    '.ipob-sec-dot{display:inline-block !important;width:10px !important;height:10px !important;min-width:10px !important;max-width:10px !important;flex:0 0 10px !important;border-radius:50% !important;}'
    '.entry-content .table-responsive-wrapper,.table-responsive-wrapper{width:100% !important;max-width:100% !important;overflow-x:auto !important;-webkit-overflow-scrolling:touch !important;display:block !important;border-radius:8px !important;border:1px solid rgba(148,163,184,0.22) !important;margin:14px 0 24px 0 !important;background:rgba(15,23,42,0.35) !important;}'
    ':root:not([data-theme="dark"]) .entry-content .table-responsive-wrapper,:root:not([data-theme="dark"]) .table-responsive-wrapper{background:#ffffff !important;border-color:#dce1ec !important;}'
    '.entry-content .table-responsive-wrapper table,.table-responsive-wrapper table{display:table !important;width:100% !important;min-width:640px !important;border-collapse:collapse !important;table-layout:auto !important;margin:0 !important;word-break:normal !important;overflow-wrap:normal !important;}'
    '.entry-content .table-responsive-wrapper thead,.table-responsive-wrapper thead{display:table-header-group !important;width:100% !important;}'
    '.entry-content .table-responsive-wrapper tbody,.table-responsive-wrapper tbody{display:table-row-group !important;width:100% !important;}'
    '.entry-content .table-responsive-wrapper tr,.table-responsive-wrapper tr{display:table-row !important;}'
    '.entry-content .table-responsive-wrapper th,.table-responsive-wrapper th,.entry-content .table-responsive-wrapper td,.table-responsive-wrapper td{display:table-cell !important;vertical-align:middle !important;word-break:normal !important;overflow-wrap:normal !important;line-height:1.45 !important;box-sizing:border-box !important;}'
    '.entry-content .table-responsive-wrapper th,.table-responsive-wrapper th{white-space:nowrap !important;font-size:0.78rem !important;text-transform:uppercase !important;letter-spacing:0.04em !important;font-weight:700 !important;padding:12px 14px !important;}'
    '.entry-content .table-responsive-wrapper td,.table-responsive-wrapper td{padding:12px 14px !important;font-size:0.9rem !important;white-space:nowrap !important;}'
    '.entry-content .table-responsive-wrapper td:first-child,.table-responsive-wrapper td:first-child{white-space:normal !important;word-break:normal !important;overflow-wrap:break-word !important;min-width:190px !important;max-width:310px !important;}'
    '.entry-content .table-responsive-wrapper td span,.table-responsive-wrapper td span,.ipob-badge{white-space:nowrap !important;display:inline-block !important;word-break:normal !important;overflow-wrap:normal !important;vertical-align:middle !important;}'
    'main#main-content > .section-head + #allotment-status > .section-head,body.page #allotment-status > .section-head{display:none !important;}'
    '.allotment-box{flex-direction:column !important;align-items:flex-start !important;}.allotment-box p{max-width:100% !important;line-height:1.65 !important;}'
    'footer.site-footer{background:linear-gradient(180deg,#0D172A 0%,#070D19 100%) !important;border-top:1px solid rgba(56,189,248,0.2) !important;color:#CBD5E1 !important;padding:56px 24px 36px !important;}'
    'footer.site-footer .footer-inner{max-width:1240px !important;margin:0 auto !important;}'
    '@media (min-width:1500px){footer.site-footer .footer-inner{max-width:1400px !important;}}'
    'footer.site-footer .footer-grid{display:grid !important;grid-template-columns:1.65fr 1fr 1fr 1.15fr 1.15fr !important;gap:32px !important;padding-bottom:12px !important;border-bottom:none !important;align-items:start !important;}'
    'footer.site-footer .footer-grid > div:first-child h2{font-size:21px !important;font-weight:700 !important;letter-spacing:-0.02em !important;color:#FFFFFF !important;margin:0 0 12px 0 !important;border:none !important;padding:0 !important;text-transform:none !important;}'
    'footer.site-footer .footer-grid > div:first-child p{font-size:13.5px !important;line-height:1.68 !important;color:#CBD5E1 !important;max-width:340px !important;margin:0 0 14px 0 !important;}'
    'footer.site-footer .footer-grid > div:not(:first-child) h2{font-size:12px !important;text-transform:uppercase !important;letter-spacing:0.08em !important;color:#F8FAFC !important;margin:0 0 16px 0 !important;font-weight:700 !important;padding-bottom:8px !important;border-bottom:1px solid rgba(148,163,184,0.16) !important;}'
    'footer.site-footer .footer-grid ul li a{font-size:13.5px !important;color:#94A3B8 !important;margin-bottom:9px !important;transition:color 0.15s ease,transform 0.15s ease !important;display:inline-block !important;text-decoration:none !important;}'
    'footer.site-footer .footer-grid ul li a:hover{color:#38BDF8 !important;transform:translateX(2px) !important;}'
    'footer.site-footer .footer-contacts{grid-column:1 / -1 !important;width:100% !important;margin:16px 0 6px 0 !important;padding:20px 0 !important;border-top:1px solid rgba(148,163,184,0.16) !important;border-bottom:1px solid rgba(148,163,184,0.16) !important;display:grid !important;grid-template-columns:repeat(4,minmax(0,1fr)) !important;gap:14px !important;}'
    'footer.site-footer .footer-contacts > span{background:rgba(255,255,255,0.03) !important;border:1px solid rgba(148,163,184,0.14) !important;border-radius:8px !important;padding:12px 14px !important;display:flex !important;flex-direction:column !important;gap:4px !important;text-align:left !important;}'
    'footer.site-footer .footer-contacts > span strong{font-size:11px !important;text-transform:uppercase !important;letter-spacing:0.06em !important;color:#94A3B8 !important;font-weight:700 !important;}'
    'footer.site-footer .footer-contacts > span a{font-size:13px !important;color:#38BDF8 !important;font-weight:600 !important;text-decoration:none !important;margin:0 !important;}'
    'footer.site-footer .footer-contacts > span a:hover{color:#F8FAFC !important;text-decoration:underline !important;}'
    'footer.site-footer .footer-grid > .disclaimer,footer.site-footer .disclaimer{grid-column:1 / -1 !important;max-width:100% !important;width:100% !important;color:#94A3B8 !important;font-size:12.5px !important;line-height:1.65 !important;padding:8px 0 0 0 !important;margin:0 !important;}'
    '.ipob-footer-badge{display:inline-flex !important;align-items:center !important;gap:7px !important;font-size:11.5px !important;font-weight:600 !important;color:#38BDF8 !important;background:rgba(56,189,248,0.1) !important;border:1px solid rgba(56,189,248,0.25) !important;padding:5px 11px !important;border-radius:999px !important;margin-top:2px !important;}'
    '.ipob-footer-dot{width:7px !important;height:7px !important;border-radius:50% !important;background:#10B981 !important;box-shadow:0 0 6px rgba(16,185,129,0.8) !important;display:inline-block !important;}'
    '.ipob-contact-directory{display:grid !important;grid-template-columns:repeat(2,minmax(0,1fr)) !important;gap:16px !important;margin:20px 0 32px 0 !important;width:100% !important;}'
    '.ipob-contact-card-item{display:flex !important;flex-direction:column !important;justify-content:space-between !important;padding:20px 22px !important;border-radius:10px !important;box-sizing:border-box !important;min-height:142px !important;}'
    ':root:not([data-theme="dark"]) .ipob-contact-card-item{background:#FFFFFF !important;border:1px solid #DCE1EC !important;color:#111A2E !important;box-shadow:0 2px 10px rgba(15,23,42,0.03) !important;}'
    '[data-theme="dark"] .ipob-contact-card-item{background:#141B2E !important;border:1px solid #232B42 !important;color:#F7F6F1 !important;}'
    '.ipob-contact-card-item h3{margin:0 0 8px 0 !important;font-size:1.05rem !important;line-height:1.35 !important;}'
    '.ipob-contact-card-item p{margin:0 0 12px 0 !important;font-size:0.9rem !important;line-height:1.55 !important;}'
    '.ipob-contact-card-item p:last-child,.ipob-contact-card-item .ipob-contact-link{margin:auto 0 0 0 !important;padding-top:6px !important;}'
    '.ipob-contact-card-item a{white-space:nowrap !important;word-break:normal !important;overflow-wrap:normal !important;font-size:0.9rem !important;font-weight:600 !important;display:inline-block !important;text-decoration:none !important;margin-top:auto !important;}'
    '.ipob-contact-card-item a:hover{text-decoration:underline !important;}'
    '.ipob-contact-card{max-width:100% !important;width:100% !important;padding:26px 28px !important;border-radius:10px !important;box-sizing:border-box !important;margin:14px 0 24px 0 !important;}'
    ':root:not([data-theme="dark"]) .ipob-contact-card{background:#FFFFFF !important;border:1px solid #DCE1EC !important;color:#111A2E !important;box-shadow:0 4px 16px rgba(15,23,42,0.04) !important;}'
    '[data-theme="dark"] .ipob-contact-card{background:#141B2E !important;border:1px solid #232B42 !important;color:#F7F6F1 !important;}'
    '.ipob-contact-form{max-width:100% !important;width:100% !important;}'
    ':root:not([data-theme="dark"]) .ipob-form-row label{color:#111A2E !important;font-weight:600 !important;}'
    '[data-theme="dark"] .ipob-form-row label{color:#E2E8F0 !important;font-weight:600 !important;}'
    ':root:not([data-theme="dark"]) .ipob-form-row input,:root:not([data-theme="dark"]) .ipob-form-row textarea{background:#F8FAFC !important;border:1px solid #CBD5E1 !important;color:#0F172A !important;width:100% !important;max-width:100% !important;box-sizing:border-box !important;}'
    '[data-theme="dark"] .ipob-form-row input,[data-theme="dark"] .ipob-form-row textarea{background:#0F172A !important;border:1px solid #2D3748 !important;color:#F8FAFC !important;width:100% !important;max-width:100% !important;box-sizing:border-box !important;}'
    '.breadcrumb .ipob-crumb-sep{margin:0 6px !important;opacity:0.55 !important;}'
    '.breadcrumb .ipob-crumb-current{opacity:0.85 !important;font-weight:500 !important;}'
    '@media (max-width:960px){.ipob-post-page{grid-template-columns:1fr !important;padding:24px 16px 60px !important;gap:28px !important;}.ipob-kpi-grid,.ipob-kpi-grid--3{grid-template-columns:repeat(2,minmax(0,1fr)) !important;}footer.site-footer .footer-grid{grid-template-columns:repeat(2,minmax(0,1fr)) !important;gap:24px !important;}footer.site-footer .footer-grid > div:first-child{grid-column:1 / -1 !important;}footer.site-footer .footer-grid > div:first-child p{max-width:100% !important;}footer.site-footer .footer-contacts{grid-template-columns:repeat(2,minmax(0,1fr)) !important;}}'
    '@media (max-width:640px){.ipob-contact-directory{grid-template-columns:1fr !important;}.ipob-contact-card{padding:20px 18px !important;}}'
    '@media (max-width:560px){.ipob-post-page{padding:18px 12px 48px !important;}.ipob-kpi-grid,.ipob-kpi-grid--3{grid-template-columns:1fr !important;}.ipob-sec-heading{font-size:1.1rem !important;}.entry-content .table-responsive-wrapper th,.entry-content .table-responsive-wrapper td{padding:10px 11px !important;font-size:0.84rem !important;}footer.site-footer{padding:40px 16px 28px !important;}footer.site-footer .footer-grid,footer.site-footer .footer-contacts{grid-template-columns:1fr !important;}}'
    '</style>'
)


def classify_calendar_issues(
    raw_ipos: List[Dict[str, Any]],
    nse_upcoming: List[Dict[str, Any]],
    now: Optional[datetime] = None,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Automatically classify and transition IPOs across Open, Upcoming, Awaiting Listing, and Listed as dates advance."""
    now_ist = (now or datetime.now(LT.IST)).astimezone(LT.IST)
    today = now_ist.date()

    merged_all = merge_upcoming(raw_ipos, nse_upcoming, raw_ipos)
    open_list: List[Dict[str, Any]] = []
    upcoming_list: List[Dict[str, Any]] = []
    awaiting_listing: List[Dict[str, Any]] = []
    already_listed: List[Dict[str, Any]] = []

    for item in merged_all:
        start_d = LT.parse_date(item.get("issueStartDate") or item.get("startDate") or item.get("open_date"))
        end_d = LT.parse_date(item.get("issueEndDate") or item.get("endDate") or item.get("close_date"))
        list_d = LT.parse_date(item.get("listingDate") or item.get("listing_date"))
        raw_status = str(item.get("status") or "").strip().lower()

        if list_d and list_d <= today:
            already_listed.append(item)
        elif start_d and end_d and start_d <= today <= end_d:
            open_list.append(item)
        elif start_d and start_d > today:
            upcoming_list.append(item)
        elif (list_d and list_d > today) or (end_d and 0 < (today - end_d).days <= 7 and not list_d):
            awaiting_listing.append(item)
        elif raw_status == "open" and not (end_d and end_d < today):
            open_list.append(item)
        elif raw_status == "upcoming" and not (end_d and end_d < today):
            upcoming_list.append(item)
        elif raw_status == "listed" or (raw_status == "closed" and item.get("listingDate")):
            already_listed.append(item)

    open_list.sort(key=lambda x: LT.parse_date(x.get("issueEndDate") or x.get("endDate")) or today)
    upcoming_list.sort(key=lambda x: LT.parse_date(x.get("issueStartDate") or x.get("startDate")) or today.replace(year=today.year + 1))
    awaiting_listing.sort(key=lambda x: LT.parse_date(x.get("issueEndDate") or x.get("endDate")) or today, reverse=True)
    already_listed.sort(key=lambda x: LT.parse_date(x.get("listingDate") or x.get("listing_date")) or today, reverse=True)

    return open_list, upcoming_list, awaiting_listing[:8], already_listed[:20]


# ==============================================================================
# 1. GENERATE CALENDAR HTML (/ipo-calendar/)
# ==============================================================================
def build_calendar_html(
    open_ipos: List[Dict],
    upcoming_ipos: List[Dict],
    closed_ipos: List[Dict],
    listed_ipos: List[Dict],
    benchmark_quotes: Dict[str, Any],
    now: Optional[datetime] = None,
) -> str:
    now_ist = (now or datetime.now(LT.IST)).astimezone(LT.IST)
    month_year = now_ist.strftime("%B %Y")
    short_month = now_ist.strftime("%b %Y")
    today_label = now_ist.strftime("%d %b %Y")
    as_of_label = LT.fmt_ist(now_ist)

    html = (
        _TRACKER_RESPONSIVE_CSS
        + f"""<div class="ipob-calendar-container" style="width:100%; margin:0; line-height:1.6; color:inherit; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
  <p class="lead" style="font-size:1.06rem; opacity:0.94; margin:0 0 22px 0; line-height:1.7;">Comprehensive, exchange-verified Indian Initial Public Offerings (Mainboard &amp; SME) timeline for <strong>{month_year}</strong>. Automatically synced and audited against official primary market disclosures from <strong>BSE India, NSE India, and SEBI filings</strong>.</p>
  <div class="ipob-kpi-grid">
    <div class="ipob-kpi-card" style="background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#10b981; letter-spacing:0.05em;">Currently Open</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#10b981;">{len(open_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Bidding active ({today_label})</div></div>
    <div class="ipob-kpi-card" style="background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#38bdf8; letter-spacing:0.05em;">Upcoming Window</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#38bdf8;">{len(upcoming_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Scheduled for {short_month}</div></div>
    <div class="ipob-kpi-card" style="background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#f59e0b; letter-spacing:0.05em;">Awaiting Listing</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#f59e0b;">{len(closed_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Allotment &amp; T+3 debut stage</div></div>
    <div class="ipob-kpi-card" style="background:rgba(168,85,247,0.08); border:1px solid rgba(168,85,247,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#a855f7; letter-spacing:0.05em;">Recent Listings</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#a855f7;">{len(listed_ipos[:15])} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Exchange debuts ({short_month})</div></div>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#10b981;"></span><span>1. Currently Open for Subscription ({month_year})</span></h2>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Open Date</th>
          <th style="text-align:center;">Close Date</th>
          <th style="text-align:right;">Sub (x)</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
    )
    if not open_ipos:
        html += f"""        <tr><td colspan="7" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">No IPOs have an active bidding window today ({today_label}). Issues automatically move here on their opening date — see Upcoming Issues below.</td></tr>\n"""
    for item in open_ipos:
        name = item.get("companyName") or item.get("name", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
        seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
        band = format_price(item.get("priceBand") or item.get("priceRange"), item.get("issuePrice"))
        open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
        close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
        sub_str = format_sub(item.get("subscription"))
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:right; font-weight:700; color:#10b981;">{_esc(sub_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#10b981; color:#fff; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">OPEN</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#38bdf8;"></span><span>2. Upcoming Issues ({month_year} Schedule)</span></h2>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Open Date</th>
          <th style="text-align:center;">Close Date</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
    if not upcoming_ipos:
        html += """        <tr><td colspan="6" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">No new exchange-confirmed upcoming IPO windows are scheduled right now. New issues appear automatically upon NSE/BSE RHP filing.</td></tr>\n"""
    for item in upcoming_ipos:
        name = item.get("companyName") or item.get("name", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
        seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
        band = format_price(item.get("priceBand") or item.get("priceRange"), None)
        open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
        close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#38bdf8; color:#0f172a; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">UPCOMING</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#f59e0b;"></span><span>3. Bidding Completed — Awaiting Allotment &amp; Listing ({month_year})</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">These issues have recently concluded public bidding and are in the SEBI T+3 basis of allotment finalization or exchange listing queue.</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Bidding Window</th>
          <th style="text-align:right;">Final Sub (x)</th>
          <th style="text-align:center;">Expected Listing</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
    if not closed_ipos:
        html += """        <tr><td colspan="6" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">No recently closed IPOs are currently awaiting exchange listing.</td></tr>\n"""
    for item in closed_ipos:
        name = item.get("companyName", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        band = format_price(item.get("priceBand"), item.get("issuePrice"))
        win_str = format_date_window(item.get("issueStartDate"), item.get("issueEndDate"))
        sub_str = format_sub(item.get("subscription"))
        raw_lst = item.get("listingDate")
        lst_d = format_date_short(raw_lst) if raw_lst else "T+3 Window (SEBI)"
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center;">{_esc(win_str)}</td><td style="text-align:right; font-weight:700; color:#f59e0b;">{_esc(sub_str)}</td><td style="text-align:center;">{_esc(lst_d)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:rgba(245,158,11,0.2); color:#f59e0b; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">AWAITING LISTING</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#a855f7;"></span><span>4. Recently Listed Issues (Latest Exchange Debuts — {month_year})</span></h2>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company</th>
          <th style="text-align:center;">Listing Date</th>
          <th style="text-align:right;">Issue Price</th>
          <th style="text-align:right;">Listing Sub (x)</th>
          <th style="text-align:center;">Exchange Status</th>
        </tr>
      </thead>
      <tbody>
"""
    for item in listed_ipos[:15]:
        name = item.get("companyName", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        raw_lst = item.get("listingDate") or item.get("issueEndDate")
        lst_d = format_date_short(raw_lst) if raw_lst else "Listed"
        iprice = format_price(None, item.get("issuePrice"))
        sub_str = format_sub(item.get("subscription"))
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;">{_esc(lst_d)}</td><td style="text-align:right; font-weight:600;">{_esc(iprice)}</td><td style="text-align:right; font-weight:600;">{_esc(sub_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:rgba(148,163,184,0.18); padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:600;">LISTED</span></td></tr>\n"""

    html += """      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#38bdf8;"></span><span>5. Major Benchmark IPO Performance (Live Market Real-Time Sync)</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">Historical landmark IPOs with live stock price quotes updating directly from NSE trading feeds:</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company</th>
          <th style="text-align:right;">Issue Price</th>
          <th style="text-align:right;">Live NSE Price</th>
          <th style="text-align:right;">Net Gain / Return</th>
          <th style="text-align:right;">52W Range</th>
          <th style="text-align:center;">Feed Status</th>
        </tr>
      </thead>
      <tbody>
"""
    benchmarks = [
        {"name": "Bajaj Housing Finance Limited", "ticker": "BAJAJHFL.NS", "issue_price": 70.0},
        {"name": "Premier Energies Limited", "ticker": "PREMIERENE.NS", "issue_price": 450.0},
        {"name": "Ola Electric Mobility Limited", "ticker": "OLAELEC.NS", "issue_price": 76.0},
    ]
    for b in benchmarks:
        sym = b["ticker"]
        q = benchmark_quotes.get(sym)
        issue_p = b["issue_price"]
        if q:
            ltp = q.get("ltp", issue_p)
            gain_val = ltp - issue_p
            gain_pct = (gain_val / issue_p) * 100
            gain_col = "#10b981" if gain_val >= 0 else "#ef4444"
            sign = "+" if gain_val >= 0 else ""
            range_str = f"₹{q.get('l52', 0):,.1f} – ₹{q.get('h52', 0):,.1f}"
            ltp_str = f"₹{ltp:,.2f}"
            gain_str = f"{sign}₹{abs(gain_val):,.2f} ({sign}{gain_pct:.1f}%)"
            feed_label = "● Live NSE"
        else:
            ltp_str = "₹—"
            gain_str = "—"
            range_str = "—"
            gain_col = "inherit"
            feed_label = "Market Closed"

        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{b['name']} <span style="font-size:0.78rem; opacity:0.7;">({sym.replace('.NS','')})</span></td><td style="text-align:right;">₹{issue_p:,.0f}</td><td style="text-align:right; font-weight:700;">{ltp_str}</td><td style="text-align:right; font-weight:700; color:{gain_col};">{gain_str}</td><td style="text-align:right; font-size:0.84rem; opacity:0.85;">{range_str}</td><td style="text-align:center;"><span class="ipob-badge" style="color:#10b981; font-weight:600; font-size:0.8rem;">{feed_label}</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <p class="ipob-data-asof" style="margin:0 0 26px 0; font-size:0.82rem; opacity:0.8;">Data as of {_esc(as_of_label)} - Source: NSE India &amp; BSE India primary market feeds</p>
  <div style="margin-top:32px; padding:18px 22px; background:rgba(56,189,248,0.06); border:1px solid rgba(56,189,248,0.22); border-radius:8px;">
    <h4 style="margin:0 0 8px 0; color:#38bdf8; font-size:1.05rem;">How the Automated SEBI T+3 IPO Calendar Works</h4>
    <ul style="margin:0; padding-left:20px; font-size:0.9rem; line-height:1.7; opacity:0.92;">
      <li><strong>Bidding Window (Day 1 to T)</strong>: Issues appear under <a href="https://ipobulletin.com/open-ipos/">Open IPOs</a> from 10:00 AM IST on opening day until 5:00 PM IST on closing day.</li>
      <li><strong>Basis of Allotment &amp; Refunds (T+1 to T+2)</strong>: Closed issues move automatically to the Awaiting Listing queue while registrars finalize allotment (<a href="https://ipobulletin.com/check-allotment/">Check IPO Allotment Status</a>).</li>
      <li><strong>Exchange Debut (T+3 at 10:00 AM IST)</strong>: On listing day, issues transition automatically to <a href="https://ipobulletin.com/listed-ipos/">Recently Listed Issues</a>. Track unofficial grey-market signals on the <a href="https://ipobulletin.com/gmp-updates/">Live GMP Tracker</a>.</li>
    </ul>
  </div>
  <div class="ipo-regulatory-disclaimer" style="margin-top:32px; padding:16px 20px; background:rgba(234,179,8,0.08); border-left:4px solid #eab308; border-radius:6px; border:1px solid rgba(234,179,8,0.25); border-left-width:4px;">
    <p style="margin:0 0 6px 0; font-size:0.82rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin:0; font-size:0.84rem; opacity:0.88; line-height:1.6;">IPO calendar schedules and price bands are subject to registrar and exchange modifications. Always refer to official BSE and NSE bidding windows before tendering UPI mandates.</p>
  </div>
</div>"""
    return html

# ==============================================================================
# 2. GENERATE GMP TRACKER HTML (/gmp-tracker/)
# ==============================================================================
_TABLE_WRAP = ('<div class="table-responsive-wrapper" style="width:100%; max-width:100%; overflow-x:auto; '
               'margin: 16px 0 8px 0; border-radius: 8px; border: 1px solid rgba(148, 163, 184, 0.22);">'
               '<table style="width:100%; border-collapse: collapse; min-width: 660px; font-size: 0.92rem;">')
_TH = '<th style="padding: 12px 14px; text-align: {a};">{t}</th>'
_TD = '<td style="padding: 10px 14px; text-align: {a};{x}">{v}</td>'
_BADGE = '<span class="ipob-badge" style="background: rgba(148, 163, 184, 0.15); padding: 2px 7px; border-radius: 4px; font-size: 0.78rem;">{}</span>'


def _esc(v: Any) -> str:
    return html_lib.escape(str(v))


def _x(v: float) -> str:
    return f"{v:,.2f}x"


def data_as_of_line(tbl: Dict) -> str:
    """'Data as of <IST timestamp> - Source: <names>' shown under every table."""
    return (f'<p class="ipob-data-asof" style="margin: 0 0 26px 0; font-size: 0.82rem; opacity: 0.8;">'
            f'Data as of {_esc(LT.fmt_ist(tbl["as_of"]))} - Source: {_esc(", ".join(tbl["sources"]))}</p>')


def unavailable_block(what: str) -> str:
    return ('<div class="ipob-data-unavailable" style="margin: 20px 0; padding: 16px 20px; '
            'background: rgba(148, 163, 184, 0.10); border-left: 4px solid #94a3b8; border-radius: 6px;">'
            '<p style="margin: 0 0 6px 0; font-weight: 700;">Data temporarily unavailable</p>'
            f'<p style="margin: 0; font-size: 0.9rem; opacity: 0.88;">We could not get current {_esc(what)} from our '
            'sources just now. We do not show old or estimated figures; this page updates automatically '
            'as soon as live data is available.</p></div>')


def _render_table(headers: List[tuple], rows_html: List[str], tbl: Dict) -> str:
    head = "".join(_TH.format(a=a, t=t) for t, a in headers)
    return (_TABLE_WRAP + f'<thead><tr style="background: #0f172a; color: #f8fafc;">{head}</tr></thead><tbody>'
            + "".join(rows_html) + "</tbody></table></div>" + data_as_of_line(tbl))


def _tr(cells: List[str]) -> str:
    return '<tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">' + "".join(cells) + "</tr>"


def build_gmp_html(gmp_table: Dict) -> str:
    rows = gmp_table.get("rows") or []
    note = (f'<div class="ipob-gmp-unofficial" style="margin: 20px 0; padding: 14px 18px; background: rgba(234, 179, 8, 0.08); '
            f'border-left: 4px solid #eab308; border-radius: 6px;"><strong>Note:</strong> {_esc(LT.GMP_NOTE)}</div>')
    out = [_TRACKER_RESPONSIVE_CSS + '<div class="ipob-gmp-container" style="width: 100%; margin: 0; line-height: 1.6; color: inherit;">',
           '<p class="lead" style="font-size: 1.06rem; opacity: 0.94; margin-bottom: 20px; line-height: 1.7;">'
           'Grey Market Premium (GMP) for current and upcoming Indian IPOs, updated automatically. '
           'Issues without a current GMP quote are not listed.</p>', note,
           '<h2>Grey Market Premium (GMP) for Current IPOs</h2>']
    if not rows:
        out.append(unavailable_block("grey market premium (GMP) figures"))
    else:
        body = []
        for r in rows:
            gain = r["gmp"] / r["price"] * 100 if r["price"] else 0.0
            color = "#10b981" if r["gmp"] > 0 else ("#ef4444" if r["gmp"] < 0 else "#94a3b8")
            body.append(_tr([
                _TD.format(a="left", x=" font-weight: 600;", v=_esc(r["name"])),
                _TD.format(a="center", x="", v=_BADGE.format(_esc(r["board"]))),
                _TD.format(a="right", x="", v=f"₹{r['price']:,.0f}"),
                _TD.format(a="right", x=f" color: {color}; font-weight: 600;", v=f"₹{r['gmp']:,.0f}"),
                _TD.format(a="right", x=" font-weight: 700;", v=f"₹{r['price'] + r['gmp']:,.0f}"),
                _TD.format(a="right", x=f" color: {color}; font-weight: 700;", v=f"{gain:+.1f}%"),
                _TD.format(a="center", x="", v=_esc(r["close_date"].strftime("%d %b %Y")) if r.get("close_date") else "Open"),
            ]))
        out.append(_render_table([("IPO Name", "left"), ("Segment", "center"), ("Upper Price Band", "right"),
                                  ("GMP (unofficial)", "right"), ("Implied Listing Price", "right"),
                                  ("GMP %", "right"), ("Issue Closes", "center")], body, gmp_table))
    out.append("""
  <h2>Understanding Grey Market Terms &amp; Calculations</h2>
  <ul style="line-height: 1.8;">
    <li><strong>Kostak Rate</strong>: The fixed lump-sum amount paid for an IPO application irrespective of allotment status.</li>
    <li><strong>Subject to Sauda (SS)</strong>: The agreed premium payable only if the applicant is allotted shares.</li>
    <li><strong>Implied Listing Price</strong>: <code>Upper Price Band + GMP</code>. It is an indication, not a forecast.</li>
  </ul>
  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Statutory Warning on Grey Market Premiums</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Grey Market Premium (GMP) is an unregulated, unofficial indicator. GMP does not guarantee listing gains. Actual debut pricing depends on demand and market conditions on listing day. This is not investment advice.</p>
  </div>
</div>""")
    return "\n".join(out)


def _sub_cells(r: Dict) -> List[str]:
    return [_TD.format(a="right", x="", v=_x(r["qib"])), _TD.format(a="right", x="", v=_x(r["nii"])),
            _TD.format(a="right", x="", v=_x(r["retail"])),
            _TD.format(a="right", x=" font-weight: 700;", v=_x(r["total"]))]


def build_subscription_html(active: Dict, closed: Dict) -> str:
    out = [_TRACKER_RESPONSIVE_CSS + '<div class="ipob-sub-container" style="width: 100%; margin: 0; line-height: 1.6; color: inherit;">',
           '<p class="lead" style="font-size: 1.06rem; opacity: 0.94; margin-bottom: 20px; line-height: 1.7;">'
           'Subscription status for open and recently closed Indian IPOs by investor category: Qualified '
           'Institutional Buyers (QIB), Non-Institutional Investors (NII/HNI) and Retail Individual Investors (RII). '
           'Issues without a full category breakdown are not listed.</p>']
    if not active["rows"] and not closed["rows"]:
        out.append(unavailable_block("IPO subscription figures"))
    else:
        out.append("<h2>1. Open IPOs: Subscription So Far</h2>")
        if active["rows"]:
            body = [_tr([_TD.format(a="left", x=" font-weight: 600;", v=_esc(r["name"])),
                         _TD.format(a="center", x="", v=_BADGE.format(_esc(r["board"]))),
                         _TD.format(a="center", x="", v=_esc(r["close_date"].strftime("%d %b %Y"))),
                         *_sub_cells(r)]) for r in active["rows"]]
            out.append(_render_table([("Company", "left"), ("Segment", "center"), ("Closes", "center"),
                                      ("QIB (x)", "right"), ("NII / HNI (x)", "right"), ("Retail (x)", "right"),
                                      ("Total (x)", "right")], body, active))
        else:
            out.append('<p style="margin: 0 0 26px 0; opacity: 0.85;">No open IPO has current subscription data right now.</p>')
        out.append("<h2>2. Recently Closed IPOs: Final Subscription (last 3 days)</h2>")
        if closed["rows"]:
            body = [_tr([_TD.format(a="left", x=" font-weight: 600;", v=_esc(r["name"])),
                         _TD.format(a="center", x="", v=_BADGE.format(_esc(r["board"]))),
                         _TD.format(a="center", x="", v=_esc(r["close_date"].strftime("%d %b %Y"))),
                         *_sub_cells(r)]) for r in closed["rows"]]
            out.append(_render_table([("Company", "left"), ("Segment", "center"), ("Closed", "center"),
                                      ("QIB (x)", "right"), ("NII / HNI (x)", "right"), ("Retail (x)", "right"),
                                      ("Final Total (x)", "right")], body, closed))
        else:
            out.append('<p style="margin: 0 0 26px 0; opacity: 0.85;">No IPO closed in the last 3 days with a full category breakdown.</p>')
    out.append("""
  <h2>How Bidding Categories Impact Allotment Odds</h2>
  <ul style="line-height: 1.8;">
    <li><strong>Retail Individual Investors (RII)</strong>: Allotment is computerized via randomized lottery when oversubscribed. Bidding at the cut-off price ensures participation in the lottery.</li>
    <li><strong>Small NII (sNII: ₹2 Lakh to ₹10 Lakh)</strong>: Proportional lottery under SEBI allocation guidelines.</li>
    <li><strong>Big NII (bNII: Above ₹10 Lakh)</strong>: High-ticket competitive bidding window with proportional quota.</li>
    <li><strong>Qualified Institutional Buyers (QIB)</strong>: Proportionate allocation among mutual funds, pension funds, and foreign institutional investors (FIIs).</li>
  </ul>
</div>""")
    return "\n".join(out)

def build_open_ipos_html(
    open_ipos: List[Dict[str, Any]],
    upcoming_ipos: List[Dict[str, Any]],
    pipeline_ipos: List[Dict[str, Any]],
    gmp_table: Optional[Dict[str, Any]] = None,
    now: Optional[datetime] = None,
) -> str:
    """
    Generate automated HTML for /open-ipos/ (WordPress Page 15):
      1. Currently Open IPOs (active bidding window today), or a clear fallback notice if 0 are open today.
      2. Opening Soon — Confirmed Upcoming IPOs (announced bidding dates).
      3. Next-Months IPO Pipeline (SEBI DRHP/RHP & Exchange Approval Queue for the coming months).
    """
    now_ist = (now or datetime.now(LT.IST)).astimezone(LT.IST)
    month_year = now_ist.strftime("%B %Y")
    short_month = now_ist.strftime("%b %Y")
    today_label = now_ist.strftime("%d %b %Y")
    next_months_label = _next_months_window(now_ist)
    as_of_label = LT.fmt_ist(now_ist)

    gmp_by_key: Dict[str, float] = {}
    if isinstance(gmp_table, dict):
        for r in gmp_table.get("rows") or []:
            k = _name_key(r.get("name") or "")
            if k and r.get("gmp") is not None:
                gmp_by_key[k] = float(r["gmp"])

    html = (
        _TRACKER_RESPONSIVE_CSS
        + f"""<div class="ipob-open-ipos-container" style="width:100%; margin:0; line-height:1.6; color:inherit; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
  <p class="lead" style="font-size:1.06rem; opacity:0.94; margin:0 0 22px 0; line-height:1.7;">Live tracker for <strong>Currently Open Indian IPOs</strong> ({month_year}), confirmed issues <strong>opening next</strong>, and the <strong>upcoming IPO pipeline for {next_months_label}</strong> across NSE and BSE (Mainboard &amp; SME). Automatically updated as bidding windows open and close.</p>
  <div class="ipob-kpi-grid ipob-kpi-grid--3">
    <div class="ipob-kpi-card" style="background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#10b981; letter-spacing:0.05em;">Currently Open</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#10b981;">{len(open_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Active bidding today ({today_label})</div></div>
    <div class="ipob-kpi-card" style="background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#38bdf8; letter-spacing:0.05em;">Opening Next</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#38bdf8;">{len(upcoming_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Confirmed {short_month} schedule</div></div>
    <div class="ipob-kpi-card" style="background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#f59e0b; letter-spacing:0.05em;">Coming Months Pipeline</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#f59e0b;">{len(pipeline_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Expected in {next_months_label}</div></div>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#10b981;"></span><span>1. IPOs Currently Open for Subscription ({today_label})</span></h2>
"""
    )
    if not open_ipos:
        html += f"""  <div style="margin:14px 0 26px 0; padding:18px 20px; background:rgba(56,189,248,0.07); border:1px solid rgba(56,189,248,0.25); border-left:4px solid #38bdf8; border-radius:8px;">
    <p style="margin:0 0 6px 0; font-weight:700; font-size:1rem;">No IPOs have an active bidding window today ({today_label}).</p>
    <p style="margin:0; font-size:0.92rem; opacity:0.9;">Bidding windows open on exchange working days at 10:00 AM IST. As soon as an issue reaches its opening date, it moves into this table automatically. Review the <strong>confirmed IPOs opening next</strong> and the <strong>{next_months_label} IPO pipeline</strong> below.</p>
  </div>
"""
    else:
        html += """  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Opens</th>
          <th style="text-align:center;">Closes</th>
          <th style="text-align:right;">Sub (x)</th>
          <th style="text-align:right;">GMP (Unofficial)</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
        for item in open_ipos:
            name = item.get("companyName") or item.get("name", "Unnamed")
            sym = item.get("symbol", "")
            sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
            series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
            seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
            band = format_price(item.get("priceBand") or item.get("priceRange"), item.get("issuePrice"))
            open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
            close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
            sub_str = format_sub(item.get("subscription"))
            gmp_val = gmp_by_key.get(_name_key(name))
            gmp_str = f"₹{gmp_val:,.0f}" if gmp_val is not None else "—"
            html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:right; font-weight:700; color:#10b981;">{_esc(sub_str)}</td><td style="text-align:right; font-weight:600;">{_esc(gmp_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#10b981; color:#fff; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">OPEN</span></td></tr>\n"""
        html += """      </tbody>
    </table>
  </div>
"""

    # SECTION 2: OPENING NEXT (CONFIRMED UPCOMING SCHEDULE)
    html += f"""  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#38bdf8;"></span><span>2. Opening Next — Confirmed Upcoming IPOs ({month_year})</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">Exchange-announced IPOs with confirmed bidding dates and price bands. These issues automatically transition to <strong>Currently Open</strong> at 10:00 AM IST on their opening date.</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Open Date</th>
          <th style="text-align:center;">Close Date</th>
          <th style="text-align:right;">GMP (Unofficial)</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
    if not upcoming_ipos:
        html += """        <tr><td colspan="7" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">No dated exchange bidding windows are confirmed right now — see the upcoming pipeline for the coming months below.</td></tr>\n"""
    for item in upcoming_ipos:
        name = item.get("companyName") or item.get("name", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
        seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
        band = format_price(item.get("priceBand") or item.get("priceRange"), item.get("issuePrice"))
        open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
        close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
        gmp_val = gmp_by_key.get(_name_key(name))
        gmp_str = f"₹{gmp_val:,.0f}" if gmp_val is not None else "—"
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center; font-weight:600;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:right; font-weight:600;">{_esc(gmp_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#38bdf8; color:#0f172a; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">OPENING SOON</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#f59e0b;"></span><span>3. IPOs Expected in Coming Months ({next_months_label} Pipeline)</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">Mainboard and SME companies in the SEBI DRHP/RHP review or NSE/BSE in-principle approval queue expected to launch bidding windows in <strong>{next_months_label}</strong>. Already-listed companies are automatically excluded.</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Prospective Issuer</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:center;">Exchange</th>
          <th style="text-align:center;">Expected Window</th>
          <th style="text-align:center;">Filing Stage</th>
        </tr>
      </thead>
      <tbody>
"""
    if not pipeline_ipos:
        html += """        <tr><td colspan="5" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">Pipeline data is refreshing — check back shortly.</td></tr>\n"""
    for item in pipeline_ipos[:28]:
        name = item.get("companyName") or item.get("name", "Unnamed")
        series = "SME" if item.get("series") == "SME" else "Mainboard"
        seg_style = (
            "background:rgba(56,189,248,0.16); color:#38bdf8;"
            if series == "Mainboard"
            else "background:rgba(148,163,184,0.16);"
        )
        exch = item.get("exchange") or "NSE / BSE"
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:center;">{_esc(exch)}</td><td style="text-align:center;">{_esc(next_months_label)} (RHP TBA)</td><td style="text-align:center;"><span class="ipob-badge" style="background:rgba(245,158,11,0.18); color:#f59e0b; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">DRHP / APPROVAL QUEUE</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <p class="ipob-data-asof" style="margin:0 0 26px 0; font-size:0.82rem; opacity:0.8;">Data as of {_esc(as_of_label)} - Source: NSE India, BSE India &amp; IPO Bulletin API</p>
  <div class="ipo-regulatory-disclaimer" style="margin-top:28px; padding:16px 20px; background:rgba(234,179,8,0.08); border-left:4px solid #eab308; border-radius:6px; border:1px solid rgba(234,179,8,0.25); border-left-width:4px;">
    <p style="margin:0 0 6px 0; font-size:0.82rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin:0; font-size:0.84rem; opacity:0.88; line-height:1.6;">Bidding windows, price bands, and pipeline timelines are subject to SEBI observation letters, Registrar of Companies (RoC) Red Herring Prospectus (RHP) filings, and NSE/BSE circulars. Grey Market Premium (GMP) is an unofficial, unregulated indicator and is not investment advice.</p>
  </div>
</div>"""
    return html


def build_upcoming_ipos_html(
    open_ipos: List[Dict[str, Any]],
    upcoming_ipos: List[Dict[str, Any]],
    pipeline_ipos: List[Dict[str, Any]],
    listed_ipos: List[Dict[str, Any]],
    gmp_table: Optional[Dict[str, Any]] = None,
    now: Optional[datetime] = None,
) -> str:
    """
    Generate automated HTML for /upcoming-ipos/ (WordPress Page 14) per Claude's specification:
      Never empty. Sections, in order:
        1. Open now (active bidding window today)
        2. Opening soon (confirmed upcoming dates announced)
        3. SEBI-approved / DRHP filed pipeline (expected in coming months, no dates yet)
        4. Recently listed IPOs (latest exchange debuts & listing performance)
    """
    now_ist = (now or datetime.now(LT.IST)).astimezone(LT.IST)
    month_year = now_ist.strftime("%B %Y")
    short_month = now_ist.strftime("%b %Y")
    today_label = now_ist.strftime("%d %b %Y")
    next_months_label = _next_months_window(now_ist)
    as_of_label = LT.fmt_ist(now_ist)

    gmp_by_key: Dict[str, float] = {}
    if isinstance(gmp_table, dict):
        for r in gmp_table.get("rows") or []:
            k = _name_key(r.get("name") or "")
            if k and r.get("gmp") is not None:
                gmp_by_key[k] = float(r["gmp"])

    html = (
        _TRACKER_RESPONSIVE_CSS
        + f"""<div class="ipob-upcoming-ipos-container" style="width:100%; margin:0; line-height:1.6; color:inherit; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
  <p class="lead" style="font-size:1.06rem; opacity:0.94; margin:0 0 22px 0; line-height:1.7;">Complete, exchange-synchronized tracker for <strong>Upcoming IPOs in India</strong> ({month_year}) across NSE and BSE (Mainboard &amp; SME). Track issues currently <strong>open for subscription</strong>, confirmed issues <strong>opening next</strong>, the <strong>{next_months_label} SEBI approval pipeline</strong>, and <strong>recent exchange listings</strong>.</p>
  <div class="ipob-kpi-grid">
    <div class="ipob-kpi-card" style="background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#10b981; letter-spacing:0.05em;">Currently Open</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#10b981;">{len(open_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Active bidding today ({today_label})</div></div>
    <div class="ipob-kpi-card" style="background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#38bdf8; letter-spacing:0.05em;">Opening Soon</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#38bdf8;">{len(upcoming_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Confirmed dates announced</div></div>
    <div class="ipob-kpi-card" style="background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#f59e0b; letter-spacing:0.05em;">DRHP Pipeline</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#f59e0b;">{len(pipeline_ipos)} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Expected in {next_months_label}</div></div>
    <div class="ipob-kpi-card" style="background:rgba(168,85,247,0.08); border:1px solid rgba(168,85,247,0.28);"><div style="font-size:0.74rem; text-transform:uppercase; font-weight:700; color:#a855f7; letter-spacing:0.05em;">Recent Listings</div><div style="font-size:1.7rem; font-weight:800; margin:4px 0; color:#a855f7;">{len(listed_ipos[:15])} Issues</div><div style="font-size:0.8rem; opacity:0.85;">Exchange debuts ({short_month})</div></div>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#10b981;"></span><span>1. Currently Open for Subscription ({today_label})</span></h2>
"""
    )
    if not open_ipos:
        html += f"""  <div style="margin:14px 0 26px 0; padding:18px 20px; background:rgba(56,189,248,0.07); border:1px solid rgba(56,189,248,0.25); border-left:4px solid #38bdf8; border-radius:8px;">
    <p style="margin:0 0 6px 0; font-weight:700; font-size:1rem;">No IPOs have an active bidding window today ({today_label}).</p>
    <p style="margin:0; font-size:0.92rem; opacity:0.9;">Bidding windows open on exchange working days at 10:00 AM IST. As soon as an issue reaches its opening date, it moves into this table automatically. Review the <strong>confirmed IPOs opening next</strong> and the <strong>{next_months_label} IPO pipeline</strong> below.</p>
  </div>
"""
    else:
        html += """  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Opens</th>
          <th style="text-align:center;">Closes</th>
          <th style="text-align:right;">Sub (x)</th>
          <th style="text-align:right;">GMP (Unofficial)</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
        for item in open_ipos:
            name = item.get("companyName") or item.get("name", "Unnamed")
            sym = item.get("symbol", "")
            sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
            series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
            seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
            band = format_price(item.get("priceBand") or item.get("priceRange"), item.get("issuePrice"))
            open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
            close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
            sub_str = format_sub(item.get("subscription"))
            gmp_val = gmp_by_key.get(_name_key(name))
            gmp_str = f"₹{gmp_val:,.0f}" if gmp_val is not None else "—"
            html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:right; font-weight:700; color:#10b981;">{_esc(sub_str)}</td><td style="text-align:right; font-weight:600;">{_esc(gmp_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#10b981; color:#fff; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">OPEN</span></td></tr>\n"""
        html += """      </tbody>
    </table>
  </div>
"""

    # SECTION 2: OPENING SOON (CONFIRMED UPCOMING DATES ANNOUNCED)
    html += f"""  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#38bdf8;"></span><span>2. Opening Soon — Confirmed Upcoming IPO Dates ({month_year})</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">Exchange-announced IPOs with confirmed issue dates and price bands. These issues automatically transition to <strong>Currently Open</strong> at 10:00 AM IST on their opening date.</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Issue</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:right;">Price Band</th>
          <th style="text-align:center;">Open Date</th>
          <th style="text-align:center;">Close Date</th>
          <th style="text-align:right;">GMP (Unofficial)</th>
          <th style="text-align:center;">Status</th>
        </tr>
      </thead>
      <tbody>
"""
    if not upcoming_ipos:
        html += """        <tr><td colspan="7" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">No dated exchange bidding windows are confirmed right now — see the upcoming pipeline for the coming months below.</td></tr>\n"""
    for item in upcoming_ipos:
        name = item.get("companyName") or item.get("name", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        series = "SME" if (item.get("series") == "SME" or item.get("type") == "SME") else "Mainboard"
        seg_style = "background:rgba(56,189,248,0.16); color:#38bdf8;" if series == "Mainboard" else "background:rgba(148,163,184,0.16);"
        band = format_price(item.get("priceBand") or item.get("priceRange"), item.get("issuePrice"))
        open_d = format_date_short(item.get("issueStartDate") or item.get("startDate", "TBA"))
        close_d = format_date_short(item.get("issueEndDate") or item.get("endDate", "TBA"))
        gmp_val = gmp_by_key.get(_name_key(name))
        gmp_str = f"₹{gmp_val:,.0f}" if gmp_val is not None else "—"
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:right; font-weight:600;">{_esc(band)}</td><td style="text-align:center; font-weight:600;">{_esc(open_d)}</td><td style="text-align:center;">{_esc(close_d)}</td><td style="text-align:right; font-weight:600;">{_esc(gmp_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:#38bdf8; color:#0f172a; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">OPENING SOON</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#f59e0b;"></span><span>3. SEBI-Approved &amp; DRHP Filings Pipeline ({next_months_label})</span></h2>
  <p style="font-size:0.92rem; opacity:0.88; margin:0 0 12px 0;">Mainboard and SME prospective issuers in the SEBI observation review, DRHP/RHP filing, or exchange in-principle approval queue expected to launch bidding windows in <strong>{next_months_label}</strong>. Already-listed companies are strictly filtered out.</p>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company / Prospective Issuer</th>
          <th style="text-align:center;">Segment</th>
          <th style="text-align:center;">Exchange</th>
          <th style="text-align:center;">Expected Window</th>
          <th style="text-align:center;">Filing Stage</th>
        </tr>
      </thead>
      <tbody>
"""
    if not pipeline_ipos:
        html += """        <tr><td colspan="5" style="padding:14px; text-align:center; opacity:0.85; white-space:normal !important;">Pipeline data is refreshing — check back shortly.</td></tr>\n"""
    for item in pipeline_ipos[:28]:
        name = item.get("companyName") or item.get("name", "Unnamed")
        series = "SME" if item.get("series") == "SME" else "Mainboard"
        seg_style = (
            "background:rgba(56,189,248,0.16); color:#38bdf8;"
            if series == "Mainboard"
            else "background:rgba(148,163,184,0.16);"
        )
        exch = item.get("exchange") or "NSE / BSE"
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}</td><td style="text-align:center;"><span class="ipob-badge" style="{seg_style} padding:3px 8px; border-radius:4px; font-size:0.76rem; font-weight:600;">{series}</span></td><td style="text-align:center;">{_esc(exch)}</td><td style="text-align:center;">{_esc(next_months_label)} (RHP TBA)</td><td style="text-align:center;"><span class="ipob-badge" style="background:rgba(245,158,11,0.18); color:#f59e0b; padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:700;">DRHP / APPROVAL QUEUE</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <h2 class="ipob-sec-heading"><span class="ipob-sec-dot" style="background:#a855f7;"></span><span>4. Recently Listed Issues (Latest Exchange Debuts — {month_year})</span></h2>
  <div class="table-responsive-wrapper">
    <table>
      <thead>
        <tr style="background:#0f172a; color:#f8fafc;">
          <th style="text-align:left;">Company</th>
          <th style="text-align:center;">Listing Date</th>
          <th style="text-align:right;">Issue Price</th>
          <th style="text-align:right;">Listing Sub (x)</th>
          <th style="text-align:center;">Exchange Status</th>
        </tr>
      </thead>
      <tbody>
"""
    for item in (listed_ipos or [])[:15]:
        name = item.get("companyName", "Unnamed")
        sym = item.get("symbol", "")
        sym_html = f' <span style="font-size:0.78rem; opacity:0.7;">({_esc(sym)})</span>' if sym else ""
        raw_lst = item.get("listingDate") or item.get("issueEndDate")
        lst_d = format_date_short(raw_lst) if raw_lst else "Listed"
        iprice = format_price(None, item.get("issuePrice"))
        sub_str = format_sub(item.get("subscription"))
        html += f"""        <tr style="border-bottom:1px solid rgba(148,163,184,0.15);"><td style="font-weight:600;">{_esc(name)}{sym_html}</td><td style="text-align:center;">{_esc(lst_d)}</td><td style="text-align:right; font-weight:600;">{_esc(iprice)}</td><td style="text-align:right; font-weight:600;">{_esc(sub_str)}</td><td style="text-align:center;"><span class="ipob-badge" style="background:rgba(148,163,184,0.18); padding:3px 9px; border-radius:4px; font-size:0.75rem; font-weight:600;">LISTED</span></td></tr>\n"""

    html += f"""      </tbody>
    </table>
  </div>
  <p class="ipob-data-asof" style="margin:0 0 26px 0; font-size:0.82rem; opacity:0.8;">Data as of {_esc(as_of_label)} - Source: NSE India, BSE India &amp; IPO Bulletin API</p>
  <div class="ipo-regulatory-disclaimer" style="margin-top:28px; padding:16px 20px; background:rgba(234,179,8,0.08); border-left:4px solid #eab308; border-radius:6px; border:1px solid rgba(234,179,8,0.25); border-left-width:4px;">
    <p style="margin:0 0 6px 0; font-size:0.82rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin:0; font-size:0.84rem; opacity:0.88; line-height:1.6;">Bidding windows, price bands, and pipeline timelines are subject to SEBI observation letters, Registrar of Companies (RoC) Red Herring Prospectus (RHP) filings, and NSE/BSE circulars. Grey Market Premium (GMP) is an unofficial, unregulated indicator and is not investment advice.</p>
  </div>
</div>"""
    return html


def build_contact_us_html() -> str:
    """
    Generate clean, structured HTML for /contact-us/ (WordPress Page 12) with 4 distinct official desks
    matching the site footer (contact, editor, compliance, grievance), properly closed paragraph tags,
    and the [ipob_contact_form] shortcode.
    """
    return (
        "<p>Have a question, feedback, partnership inquiry, or spotted a data correction? "
        "Reach the appropriate desk directly:</p>\n"
        '<div class="ipob-contact-directory">'
        '<div class="ipob-contact-card-item">'
        "<h3>General Inquiries &amp; Press</h3>"
        "<p>Partnerships, media inquiries, and general correspondence.</p>"
        '<p class="ipob-contact-link"><a href="mailto:contact@ipobulletin.com">contact@ipobulletin.com</a></p>'
        "</div>"
        '<div class="ipob-contact-card-item">'
        "<h3>Editorial &amp; Corrections</h3>"
        "<p>Report a data discrepancy, dates update, or prospectus query.</p>"
        '<p class="ipob-contact-link"><a href="mailto:editor@ipobulletin.com">editor@ipobulletin.com</a></p>'
        "</div>"
        '<div class="ipob-contact-card-item">'
        "<h3>Legal &amp; Compliance</h3>"
        "<p>Regulatory matters, disclaimers, and data protection inquiries.</p>"
        '<p class="ipob-contact-link"><a href="mailto:compliance@ipobulletin.com">compliance@ipobulletin.com</a></p>'
        "</div>"
        '<div class="ipob-contact-card-item">'
        "<h3>Grievance &amp; Investor Redressal</h3>"
        "<p>Formal grievance escalation, investor protection queries, and statutory notices.</p>"
        '<p class="ipob-contact-link"><a href="mailto:grievance@ipobulletin.com">grievance@ipobulletin.com</a></p>'
        "</div>"
        "</div>\n"
        "<h2>Send a Message</h2>\n"
        "<p>You can also use the form below to reach our team immediately:</p>\n"
        "[ipob_contact_form]"
    )


def build_about_us_html() -> str:
    """
    Generate keyword-engineered, E-E-A-T compliant HTML for /about-us/ (WordPress Page 11)
    with primary-market keyword clusters, clean semantic tags, pillar hub links, and [ipob_contact_form].
    """
    return (
        '<div class="ipob-about-container" style="max-width: 860px; margin: 0 auto; line-height: 1.8; color: inherit; font-size: 1rem;">\n'
        '  <p class="lead ipo-direct-answer" style="font-size: 1.12rem; opacity: 0.94; margin-bottom: 24px;">\n'
        '    <strong>IPO Bulletin (ipobulletin.com)</strong> is India’s independent primary-market news and equity research platform, '
        'providing retail, HNI (sNII/bNII), and institutional (QIB) investors with exchange-verified data on '
        '<a href="https://ipobulletin.com/open-ipos/">Open Mainboard &amp; SME IPOs</a>, '
        '<a href="https://ipobulletin.com/upcoming-ipos/">Upcoming IPOs in India</a>, '
        '<a href="https://ipobulletin.com/ipo-calendar/">Live IPO Calendar schedules</a>, '
        'SEBI DRHP/RHP prospectus teardowns, <a href="https://ipobulletin.com/gmp-updates/">IPO GMP Today (Grey Market Premium)</a>, '
        '<a href="https://ipobulletin.com/check-allotment/">Link Intime &amp; KFintech IPO Allotment Status</a>, and '
        '<a href="https://ipobulletin.com/listed-ipos/">NSE/BSE Listing Gains</a>.\n'
        '  </p>\n'
        '  <div style="margin: 28px 0; padding: 20px 24px; background: rgba(56, 189, 248, 0.08); border-left: 4px solid #38bdf8; border-radius: 8px; border: 1px solid rgba(56, 189, 248, 0.25);">\n'
        '    <h3 style="margin: 0 0 8px 0; color: #38bdf8; font-size: 1.08rem; text-transform: uppercase; letter-spacing: 0.05em;">Editorial Leadership &amp; Masthead</h3>\n'
        '    <p style="margin: 0 0 6px 0; font-size: 1rem;">\n'
        '      <strong>Team IPO Bulletin</strong> — <em>Primary Markets &amp; Equity Research Desk</em> (<a href="https://ipobulletin.com/about-us/" style="color: #38bdf8; text-decoration: underline;">Editorial Standards &amp; Methodology</a>)\n'
        '    </p>\n'
        '    <p style="margin: 0; font-size: 0.92rem; opacity: 0.9;">\n'
        '      Our research desk audits SEBI Draft Red Herring Prospectus (DRHP) and Red Herring Prospectus (RHP) filings, NSE and BSE book-building disclosures, anchor investor allocations, sector P/E valuation multiples, and quarterly corporate earnings under SEBI LODR disclosure standards.\n'
        '    </p>\n'
        '  </div>\n'
        '  <h2 style="margin-top: 34px;">Primary Market Coverage: Mainboard IPOs, SME IPOs &amp; SEBI Filings</h2>\n'
        '  <p>\n'
        '    Every IPO article and tracker on IPO Bulletin is anchored to official regulatory and exchange disclosures from <strong>SEBI (sebi.gov.in)</strong>, <strong>NSE India (nseindia.com)</strong>, and <strong>BSE India (bseindia.com)</strong>. We break down complex offer documents into clear, actionable data tables covering <strong>IPO issue dates, price bands, minimum lot size, retail and HNI application outlay, Fresh Issue vs. Offer for Sale (OFS) splits, Return on Net Worth (RoNW), and listed peer P/E comparisons</strong>.\n'
        '  </p>\n'
        '  <h2 style="margin-top: 34px;">Multi-Source IPO GMP Today &amp; Subscription Status Protocol</h2>\n'
        '  <p>\n'
        '    Grey Market Premium (GMP) is an unofficial, unregulated indicator of pre-listing demand. Because single-source grey market quotes can be skewed, IPO Bulletin enforces a strict <strong>Multi-Source GMP Verification Protocol</strong> alongside live exchange bidding data:\n'
        '  </p>\n'
        '  <ul style="margin-left: 20px; margin-bottom: 24px;">\n'
        '    <li><strong>Cross-Verified GMP Ranges:</strong> We compare daily GMP figures in ₹ and implied listing gain percentages across multiple primary-market benchmarks (including Chittorgarh and IPOWatch) relative to the upper price band.</li>\n'
        '    <li><strong>Live QIB, NII &amp; Retail Subscription Multiples:</strong> During active bidding windows, we track category-wise subscription demand across Qualified Institutional Buyers (QIB), Non-Institutional Investors (sNII and bNII), and Retail Individual Investors (RII).</li>\n'
        '    <li><strong>Direct Registrar Allotment Verification:</strong> Our <a href="https://ipobulletin.com/check-allotment/">IPO Allotment Status Hub</a> links applicants directly to official SEBI-registered registrars including <strong>Link Intime (MUFG Intime), KFintech, Bigshare Services, Purva Sharegistry, Skyline, and KFin</strong> alongside BSE and NSE PAN verification portals.</li>\n'
        '  </ul>\n'
        '  <h2 style="margin-top: 34px;">Zero Commercial Bias &amp; Editorial Independence</h2>\n'
        '  <p>\n'
        '    IPO Bulletin does not accept paid coverage, sponsored IPO ratings, or promotional placements from issuers, merchant bankers, or book-running lead managers (BRLMs). We never issue buy, sell, subscribe, or avoid verdicts—empowering investors with unvarnished financial data, cash-flow metrics, and RHP risk factors.\n'
        '  </p>\n'
        '  <h2 style="margin-top: 34px;">Contact the Editorial &amp; Research Desk</h2>\n'
        '  <p>\n'
        '    Have a data correction, DRHP/RHP filing update, or press inquiry? Send a message directly to our editorial desk below:\n'
        '  </p>\n'
        '  [ipob_contact_form]\n'
        '  <p style="margin-top: 20px; font-size: 0.92rem; opacity: 0.88;">\n'
        '    • <strong>Dedicated Contact &amp; Grievance Portal</strong>: <a href="https://ipobulletin.com/contact-us/" style="color: inherit; text-decoration: underline;">ipobulletin.com/contact-us/</a><br />\n'
        '    • <strong>Editorial Corrections &amp; Fact-Checking Policy</strong>: <a href="https://ipobulletin.com/corrections-policy/" style="color: inherit; text-decoration: underline;">ipobulletin.com/corrections-policy/</a><br />\n'
        '    • <strong>Newsroom Desk</strong>: Mumbai / New Delhi, India\n'
        '  </p>\n'
        '  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">\n'
        '    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>\n'
        '    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">IPO Bulletin (ipobulletin.com) is an informational and financial journalism publication. We are not SEBI-registered investment advisers or research analysts. Nothing published on this website constitutes investment advice or a recommendation to subscribe, buy, or sell any security. Please read the official Red Herring Prospectus (RHP) and consult a SEBI-registered financial advisor before investing.</p>\n'
        '  </div>\n'
        '</div>'
    )


def _fetch_sidebar_52w_quotes() -> Dict[str, Dict[str, float]]:
    """
    Fetch real-time NSE quotes for stocks displayed in the sidebar '52-Week High / Low' widget
    so that the theme's $h['perChange'] undefined-key bug ('0.00%') is replaced with live exchange data.
    """
    symbols = [
        "KOTAKBANK", "DIVISLAB", "ADANIPORTS",
        "RELIANCE", "TATACONSUM", "NTPC",
        "APOLLOHOSP", "ITC", "EICHERMOT", "TCS",
        "JSWSTEEL", "CIPLA", "INDUSINDBK",
    ]
    try:
        req = urllib.request.Request(
            f"{WP_URL}/contact-us/",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            page_html = resp.read().decode("utf-8", errors="ignore")
        for sym in re.findall(r'<div class="mover-mini-row">\s*<span>([A-Z0-9&-]+)</span>', page_html):
            if sym not in symbols:
                symbols.append(sym)
    except Exception:
        pass

    out: Dict[str, Dict[str, float]] = {}
    for sym in symbols[:16]:
        q = fetch_live_quote(f"{sym}.NS")
        if q and q.get("ltp"):
            out[sym] = {
                "ltp": round(float(q.get("ltp", 0.0)), 2),
                "pct": round(float(q.get("pct_change", 0.0)), 2),
                "h52": round(float(q.get("h52", 0.0)), 2),
                "l52": round(float(q.get("l52", 0.0)), 2),
            }
    return out


def sync_global_layout_widget() -> bool:
    """
    Syncs the footer-1 Custom HTML widget and site description via WordPress REST API so that:
      1. Footer layout, brand tagline under 'IPO Bulletin', full-width contact desk cards, and statutory disclaimer look institutional and balanced.
      2. Duplicate 'Check your IPO allotment status' heading on /check-allotment/ is hidden/removed immediately.
      3. Utility tracker tables (/ipo-calendar/, /open-ipos/, /gmp-tracker/, /subscription-tracker/) render at full column width without mid-word wrapping.
      4. /open-ipos/ automatically hydrates from Page 15 REST content if the theme template renders .watch-empty.
      5. /contact-us/ 2x2 desk cards, light/dark mode form contrast, full-width form card, breadcrumb trail, and sidebar 52-Week High/Low live percentages are enforced.
      6. Site Title ('IPO Bulletin') and high-intent SEO Tagline (_SITE_TAGLINE_SLOGAN) are synced to WordPress settings.
    """
    if os.getenv("PYTEST_CURRENT_TEST"):
        return True
    sb_quotes = _fetch_sidebar_52w_quotes()
    from seo.ai_schema_builder import build_brand_authority_jsonld_tag
    brand_schema_tag = build_brand_authority_jsonld_tag()
    widget_content = (
        '<h2>Stay updated</h2>\n'
        '<p style="font-size:13px; color:#94A3B8; line-height:1.55; margin:0 0 12px 0;">Real-time primary market alerts on live IPO GMP today, opening dates, RHP price bands, subscription status, and T+3 listing debuts.</p>\n'
        '<ul>\n'
        '  <li><a href="https://ipobulletin.com/#subscribe">Email Digest &rarr;</a></li>\n'
        '  <li><a href="https://ipobulletin.com/feed/">RSS Syndication Feed</a></li>\n'
        '  <li><a href="https://ipobulletin.com/ipo-calendar/">Live IPO Calendar</a></li>\n'
        '  <li><a href="https://ipobulletin.com/open-ipos/">Open &amp; Upcoming IPOs</a></li>\n'
        '</ul>\n'
        + _TRACKER_RESPONSIVE_CSS
        + '\n'
        + brand_schema_tag
        + '\n<script>\n'
        '(function(){\n'
        '  var sbQuotes = ' + json.dumps(sb_quotes) + ';\n'
        '  function enhanceLayout(){\n'
        '    var brandCol = document.querySelector("footer.site-footer .footer-grid > div:first-child");\n'
        '    if (brandCol) {\n'
        '      var bh = brandCol.querySelector("h2");\n'
        '      if (bh && !bh.querySelector("span")) {\n'
        '        bh.innerHTML = \'IPO <span style="color:#E8A020;">Bulletin</span>\';\n'
        '      }\n'
        '      var bp = brandCol.querySelector("p");\n'
        '      if (bp) {\n'
        '        bp.textContent = ' + json.dumps(_RETOUCHED_BRAND_DESC) + ';\n'
        '      }\n'
        '      if (!brandCol.querySelector(".ipob-footer-badge")) {\n'
        '        var badge = document.createElement("div");\n'
        '        badge.className = "ipob-footer-badge";\n'
        '        badge.innerHTML = \'<span class="ipob-footer-dot"></span>NSE &middot; BSE &middot; SEBI Filings Synced\';\n'
        '        brandCol.appendChild(badge);\n'
        '      }\n'
        '    }\n'
        '    var fContacts = document.querySelector("footer.site-footer .footer-contacts");\n'
        '    if (fContacts && fContacts.innerHTML.indexOf("grievance@ipobulletin.com") === -1) {\n'
        '      var gSpan = document.createElement("span");\n'
        '      gSpan.innerHTML = \'<strong>Grievance Officer:</strong> <a href="mailto:grievance@ipobulletin.com">grievance@ipobulletin.com</a>\';\n'
        '      fContacts.appendChild(gSpan);\n'
        '    }\n'
        '    var dupHead = document.querySelector("main#main-content > .section-head + #allotment-status > .section-head");\n'
        '    if (dupHead && dupHead.parentNode) { dupHead.parentNode.removeChild(dupHead); }\n'
        '    var pageH1 = document.querySelector("main#main-content h1, .ipob-post-article h1");\n'
        '    if (pageH1) {\n'
        '      var h1Map = {\n'
        '        "Open IPOs": "Open IPOs in India: Live Mainboard & SME Bidding, Upcoming Dates & SEBI Pipeline",\n'
        '        "Upcoming IPOs": "Upcoming IPOs in India: Mainboard & SME Issue Dates, Price Bands & SEBI Filings",\n'
        '        "IPO GMP updates": "IPO GMP Today: Live Grey Market Premium, Implied Listing Price & Gains",\n'
        '        "Recently listed IPOs": "Recently Listed IPOs in India: NSE & BSE Listing Price, Gains % & Live Returns",\n'
        '        "Check IPO Allotment Status": "Check IPO Allotment Status Online: Link Intime, KFintech, Bigshare, BSE & NSE",\n'
        '        "Indian indices": "Live Indian Stock Market Indices: NIFTY 50, BSE SENSEX, Bank Nifty & Sector Performance"\n'
        '      };\n'
        '      var curH1 = (pageH1.textContent || "").trim();\n'
        '      if (h1Map[curH1]) { pageH1.textContent = h1Map[curH1]; }\n'
        '    }\n'
        '    var crumb = document.querySelector("p.breadcrumb");\n'
        '    if (crumb && pageH1 && !crumb.querySelector(".ipob-crumb-current") && crumb.textContent.replace(/\\s+/g, " ").trim() === "Home") {\n'
        '      var h1Text = (pageH1.textContent || "").trim();\n'
        '      if (h1Text) {\n'
        '        var sep = document.createElement("span");\n'
        '        sep.className = "ipob-crumb-sep";\n'
        '        sep.setAttribute("aria-hidden", "true");\n'
        '        sep.textContent = "/";\n'
        '        var cur = document.createElement("span");\n'
        '        cur.className = "ipob-crumb-current";\n'
        '        cur.setAttribute("aria-current", "page");\n'
        '        cur.textContent = h1Text;\n'
        '        crumb.appendChild(sep);\n'
        '        crumb.appendChild(cur);\n'
        '      }\n'
        '    }\n'
        '    var fourthCard = document.querySelector(".ipob-contact-directory .ipob-contact-card-item:nth-child(4)");\n'
        '    if (fourthCard) {\n'
        '      var fcH3 = fourthCard.querySelector("h3");\n'
        '      var fcA = fourthCard.querySelector("a[href^=\'mailto:\']");\n'
        '      if (fcA && fcA.getAttribute("href") === "mailto:compliance@ipobulletin.com") {\n'
        '        if (fcH3) { fcH3.textContent = "Grievance & Investor Redressal"; }\n'
        '        var fcP = fourthCard.querySelector("p");\n'
        '        if (fcP && !fcP.querySelector("a")) {\n'
        '          fcP.textContent = "Formal grievance escalation, investor protection queries, and statutory notices.";\n'
        '        }\n'
        '        fcA.setAttribute("href", "mailto:grievance@ipobulletin.com");\n'
        '        fcA.textContent = "grievance@ipobulletin.com";\n'
        '      }\n'
        '    }\n'
        '    var moverRows = document.querySelectorAll(".sidebar .widget-movers .mover-mini-row");\n'
        '    for (var i = 0; i < moverRows.length; i++) {\n'
        '      var row = moverRows[i];\n'
        '      var spans = row.querySelectorAll("span");\n'
        '      if (spans.length >= 2) {\n'
        '        var sym = (spans[0].textContent || "").trim();\n'
        '        var numEl = spans[1];\n'
        '        var numTxt = (numEl.textContent || "").trim();\n'
        '        var q = sbQuotes[sym];\n'
        '        if (q && numTxt.indexOf("0.00%") !== -1) {\n'
        '          var pct = typeof q.pct === "number" ? q.pct : 0;\n'
        '          if (pct === 0 && q.ltp && q.h52) {\n'
        '            pct = ((q.ltp - q.h52) / q.h52) * 100;\n'
        '          }\n'
        '          var isUp = pct >= 0;\n'
        '          numEl.className = "num " + (isUp ? "up" : "down");\n'
        '          numEl.textContent = (isUp ? "\\u25b2 " : "\\u25bc ") + Math.abs(pct).toFixed(2) + "%";\n'
        '          row.title = sym + " \\u2014 LTP: \\u20b9" + q.ltp + " | 52W Range: \\u20b9" + q.l52 + " \\u2013 \\u20b9" + q.h52;\n'
        '        }\n'
        '      }\n'
        '    }\n'
        '    if (window.location.pathname.indexOf("/open-ipos") === 0) {\n'
        '      var emptyEl = document.querySelector("main#main-content .watch-empty");\n'
        '      if (emptyEl && !document.querySelector(".ipob-open-ipos-container")) {\n'
        '        var metaEl = document.querySelector("main#main-content > .section-head .meta");\n'
        '        if (metaEl) { metaEl.textContent = "Live open issues, confirmed upcoming schedule & next-months IPO pipeline"; }\n'
        '        fetch("/wp-json/wp/v2/pages/15?_fields=content")\n'
        '          .then(function(r){ return r.ok ? r.json() : null; })\n'
        '          .then(function(d){\n'
        '            if (d && d.content && d.content.rendered && emptyEl.parentNode) {\n'
        '              var wrap = document.createElement("div");\n'
        '              wrap.className = "entry-content ipob-open-ipos-auto";\n'
        '              wrap.innerHTML = d.content.rendered;\n'
        '              emptyEl.parentNode.replaceChild(wrap, emptyEl);\n'
        '            }\n'
        '          }).catch(function(){});\n'
        '      }\n'
        '    }\n'
        '  }\n'
        '  if (document.readyState === "loading") {\n'
        '    document.addEventListener("DOMContentLoaded", enhanceLayout);\n'
        '  } else {\n'
        '    enhanceLayout();\n'
        '  }\n'
        '})();\n'
        '</script>'
    )
    headers = get_auth_header()
    headers["Content-Type"] = "application/json"
    try:
        s_payload = json.dumps({"title": "IPO Bulletin", "description": _SITE_TAGLINE_SLOGAN}).encode("utf-8")
        req0 = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/settings",
            data=s_payload,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req0, timeout=20):
            pass
        w_payload = json.dumps({
            "sidebar": "footer-1",
            "instance": {"raw": {"title": "", "content": widget_content}},
        }).encode("utf-8")
        req1 = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/widgets/custom_html-4",
            data=w_payload,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req1, timeout=20):
            pass
        sb_payload = json.dumps({"widgets": ["custom_html-4"]}).encode("utf-8")
        req2 = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/sidebars/footer-1",
            data=sb_payload,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req2, timeout=20):
            pass
        print("[OK] Global layout, footer redesign & allotment deduplication widget synced to footer-1")
        return True
    except Exception as e:
        print(f"[WARN] Could not sync footer-1 widget: {e}")
        return False


def push_page_update(
    page_id: int,
    title: str,
    content: Optional[str] = None,
    excerpt: Optional[str] = None,
) -> bool:
    url = f"{WP_URL}/wp-json/wp/v2/pages/{page_id}"
    body: Dict[str, Any] = {"title": title}
    if content is not None:
        body["content"] = content
    if excerpt is not None:
        body["excerpt"] = excerpt
    payload = json.dumps(body).encode("utf-8")
    headers = get_auth_header()
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] Page {page_id} updated: {data.get('link')}")
            return True
    except Exception as e:
        print(f"[ERROR] Failed updating Page {page_id}: {e}")
        return False

def update_all_utility_trackers():
    print("\n" + "=" * 70)
    print("  AUTONOMOUS IPO CALENDAR, OPEN IPOS, GMP & SUBSCRIPTION SYNC")
    print("=" * 70)

    now_ist = datetime.now(LT.IST)
    yr = now_ist.year

    # 1. Fetch Exchange Data, NSE Upcoming & First-Party API Upcoming/Pipeline
    raw_ipos = get_exchange_data()
    print(f"[1/4] Ingested {len(raw_ipos)} issues from primary exchange feed.")

    nse_upcoming = parse_nse_upcoming(fetch_nse_json())
    api_dated, pipeline_list = parse_api_upcoming_and_pipeline(
        fetch_api_upcoming_payload(), known_issues=list(raw_ipos) + list(nse_upcoming), now=now_ist
    )
    combined_upcoming_sources = merge_upcoming(nse_upcoming, api_dated, nse_upcoming)
    open_list, upcoming_list, awaiting_listing, already_listed = classify_calendar_issues(
        raw_ipos, combined_upcoming_sources, now=now_ist
    )
    print(
        f"      classified for {now_ist.strftime('%Y-%m-%d')}: "
        f"open={len(open_list)}, upcoming={len(upcoming_list)} (NSE={len(nse_upcoming)}, API={len(api_dated)}), "
        f"pipeline={len(pipeline_list)}, awaiting_listing={len(awaiting_listing)}, listed={len(already_listed)}"
    )

    # 2. Fetch Live Stock Quotes for Benchmark Listed IPOs
    print("[2/4] Fetching real-time exchange quotes for listed benchmark IPOs...")
    benchmark_tickers = ["BAJAJHFL.NS", "PREMIERENE.NS", "OLAELEC.NS"]
    benchmark_quotes = {}
    for t in benchmark_tickers:
        q = fetch_live_quote(t)
        if q:
            benchmark_quotes[t] = q
            print(f"  {t} -> LTP: ₹{q['ltp']} ({q['pct_change']:+.2f}%)")

    # 3. Live GMP and subscription data (api.ipobulletin.com first, then the exchange / IPOFetch feeds).
    #    Rows missing a field or older than 3 days are dropped; nothing is hard-coded.
    live = LT.collect()
    print(f"  GMP rows: {len(live['gmp']['rows'])}, open: {len(live['active']['rows'])}, "
          f"recently closed: {len(live['closed']['rows'])}")

    # 4. Build and Deploy Pages
    print("[3/4] Generating responsive HTML and structured data...")
    calendar_html = build_calendar_html(
        open_list, upcoming_list, awaiting_listing, already_listed, benchmark_quotes, now=now_ist
    )
    open_ipos_html = build_open_ipos_html(
        open_list, upcoming_list, pipeline_list, gmp_table=live["gmp"], now=now_ist
    )
    upcoming_ipos_html = build_upcoming_ipos_html(
        open_list, upcoming_list, pipeline_list, already_listed, gmp_table=live["gmp"], now=now_ist
    )
    gmp_html = build_gmp_html(live["gmp"])
    sub_html = build_subscription_html(live["active"], live["closed"])
    contact_html = build_contact_us_html()
    about_html = build_about_us_html()

    print("[4/4] Pushing live updates to WordPress...")
    sync_global_layout_widget()
    cal_title = f"IPO Calendar {yr}: Live, Upcoming Mainboard & SME IPO Dates, Price Band & Listing Schedule"
    cal_excerpt = (
        f"Live Indian IPO Calendar {yr} for Mainboard and SME IPOs on NSE and BSE. "
        "Track confirmed IPO open and close dates, price bands, lot size, allotment dates, and T+3 listing schedule."
    )
    c_ok = push_page_update(CALENDAR_PAGE_ID, cal_title, calendar_html, excerpt=cal_excerpt)

    open_excerpt = (
        "Live list of currently open Mainboard and SME IPOs in India, IPOs opening next, "
        "price bands, minimum lot size, live GMP today, and the upcoming SEBI DRHP/RHP IPO pipeline."
    )
    o_ok = push_page_update(
        OPEN_IPOS_PAGE_ID,
        "Open IPOs in India: Live Mainboard & SME Bidding, Upcoming Dates & SEBI Pipeline",
        open_ipos_html,
        excerpt=open_excerpt,
    )

    gmp_excerpt = (
        "Real-time IPO Grey Market Premium (GMP) tracker for active and upcoming Indian Mainboard "
        "and SME IPOs, showing issue price band, GMP in ₹, and implied listing gain %."
    )
    g_ok = push_page_update(
        GMP_PAGE_ID,
        f"Live IPO GMP Tracker {yr}: Grey Market Premium Today, Price Band & Implied Listing Price",
        gmp_html,
        excerpt=gmp_excerpt,
    )

    sub_excerpt = (
        "Track live IPO subscription status today across Qualified Institutional Buyers (QIB), "
        "Non-Institutional Investors (sNII/bNII), and Retail categories on NSE and BSE."
    )
    s_ok = push_page_update(
        SUBSCRIPTION_PAGE_ID,
        "IPO Subscription Status Live: QIB, NII (HNI) & Retail Bidding Multiples Today",
        sub_html,
        excerpt=sub_excerpt,
    )

    contact_excerpt = (
        "Contact the IPO Bulletin editorial, research, compliance, and grievance redressal desks "
        "for Mainboard & SME IPO data corrections, SEBI RHP/DRHP updates, and media inquiries."
    )
    push_page_update(
        CONTACT_PAGE_ID,
        "Contact IPO Bulletin: Editorial Desk, IPO Data Corrections & Grievance Redressal",
        contact_html,
        excerpt=contact_excerpt,
    )

    about_excerpt = (
        "Learn about IPO Bulletin (ipobulletin.com), India's independent platform for Mainboard & SME IPO news, "
        "SEBI DRHP/RHP analysis, live Grey Market Premium (GMP) tracking, subscription data, and NSE/BSE equity research."
    )
    push_page_update(
        ABOUT_PAGE_ID,
        "About IPO Bulletin: India's Mainboard & SME IPO News, Live GMP & Equity Research Desk",
        about_html,
        excerpt=about_excerpt,
    )

    # Sync SEO excerpts, titles & automated content on theme-template hub pages (IDs 13, 14, 16, 17, 1235)
    upcoming_excerpt = (
        f"Complete list of upcoming IPOs in India for {yr} across NSE and BSE. "
        "Check Mainboard and SME IPO issue dates, price bands, issue size in ₹ Crore, lot sizes, and SEBI DRHP/RHP approvals."
    )
    u_ok = push_page_update(
        UPCOMING_IPOS_PAGE_ID,
        f"Upcoming IPOs in India {yr}: Mainboard & SME Issue Dates, Price Bands & SEBI Filings",
        upcoming_ipos_html,
        excerpt=upcoming_excerpt,
    )
    push_page_update(
        GMP_UPDATES_PAGE_ID,
        "IPO GMP Today: Live Grey Market Premium, Implied Listing Price & Estimated Gains",
        excerpt="Check live IPO GMP today (Grey Market Premium) for all open and upcoming Mainboard and SME IPOs in India. Compare daily GMP trends, upper price bands, and estimated listing gains.",
    )
    push_page_update(
        LISTED_IPOS_PAGE_ID,
        f"Recently Listed IPOs in India {yr}: NSE & BSE Listing Price, Issue Price & Gains %",
        excerpt="Track recently listed Mainboard and SME IPOs on NSE and BSE. Compare IPO issue price vs. listing day open price, listing gains percentage, 52-week high/low, and live stock price.",
    )
    push_page_update(
        CHECK_ALLOTMENT_PAGE_ID,
        "Check IPO Allotment Status Online: Link Intime (MUFG), KFintech, Bigshare, BSE & NSE",
        excerpt="Check Mainboard and SME IPO allotment status online by PAN, Application Number, or DP Client ID on Link Intime (MUFG Intime), KFintech, Bigshare, Purva Sharegistry, BSE, and NSE.",
    )
    push_page_update(
        INDIAN_INDICES_PAGE_ID,
        "Live Indian Stock Market Indices: NIFTY 50, BSE SENSEX, Bank Nifty & Sector Performance",
        excerpt="Track live Indian stock market indices today including NIFTY 50, BSE SENSEX, Nifty Bank, Nifty IT, Nifty Midcap 100, Smallcap, and India VIX with real-time point and % changes.",
    )

    if not os.getenv("PYTEST_CURRENT_TEST"):
        try:
            from seo.indexnow_client import submit_to_indexnow
            from seo.search_engine_pinger import ping_websub_hubs
            hub_urls = [
                f"{WP_URL}/",
                f"{WP_URL}/ipo-calendar/",
                f"{WP_URL}/open-ipos/",
                f"{WP_URL}/upcoming-ipos/",
                f"{WP_URL}/gmp-updates/",
                f"{WP_URL}/listed-ipos/",
                f"{WP_URL}/check-allotment/",
                f"{WP_URL}/indian-indices/",
                f"{WP_URL}/gmp-tracker/",
                f"{WP_URL}/subscription-tracker/",
                f"{WP_URL}/about-us/",
                f"{WP_URL}/contact-us/",
            ]
            in_res = submit_to_indexnow(hub_urls)
            ping_websub_hubs()
            print(f"[IndexNow] Submitted {len(hub_urls)} core brand & sitelink hubs to Bing/IndexNow (ok={in_res.get('success')})")
        except Exception as e:
            print(f"[WARN] IndexNow/WebSub ping skipped: {e}")

    # Save state
    state = {
        "last_updated": now_ist.isoformat(),
        "open_count": len(open_list),
        "upcoming_count": len(upcoming_list),
        "pipeline_count": len(pipeline_list),
        "awaiting_listing_count": len(awaiting_listing),
        "benchmark_quotes": {k: v.get("ltp") for k, v in benchmark_quotes.items()},
        "gmp_rows": len(live["gmp"]["rows"]),
        "subscription_rows": len(live["active"]["rows"]) + len(live["closed"]["rows"]),
        "success": c_ok and o_ok and g_ok and s_ok
    }
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    print("\n[OK] Autonomous utility sync complete! State cached to", STATE_FILE)
    return state["success"]


if __name__ == "__main__":
    update_all_utility_trackers()

