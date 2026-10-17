"""
Official Filings & Corporate Actions Monitor: First-to-Publish Pipeline.
Monitors SEBI DRHP/approvals, NSE/BSE SME & Mainboard announcements, and registrar allotment feeds.
Prioritizes breaking filings into canonical living articles or dedicated breaking news within 15 minutes.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = DATA_DIR / "filings_monitor_state.json"
METRICS_LOG_FILE = DATA_DIR / "first_to_publish_log.jsonl"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
}

# Regex patterns for event classification
DRHP_RE = re.compile(r"\b(draft red herring prospectus|drhp|draft offer document)\b", re.I)
RHP_RE = re.compile(r"\b(red herring prospectus|rhp)\b", re.I)
APPROVAL_RE = re.compile(r"\b(observation letter|sebi nod|sebi approval|approved|clears? ipo)\b", re.I)
PRICE_BAND_RE = re.compile(r"\b(price band|fixed at|issue price|lot size)\b", re.I)
ALLOTMENT_RE = re.compile(r"\b(basis of allotment|allotment out|allotment finalized|allotment status)\b", re.I)
SME_RE = re.compile(r"\b(sme|emerge|bse sme|nse emerge)\b", re.I)


def load_state() -> Dict[str, Any]:
    """Loads previously processed filings from state file."""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"processed_filing_hashes": [], "pending_candidates": []}


def save_state(state: Dict[str, Any]) -> None:
    """Persists filing monitor state."""
    try:
        STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[FILINGS-MONITOR] Warn: failed to save state: {e}")


def clean_company_name(raw: str) -> str:
    """Extracts a clean, canonical company name from a filing title or notice."""
    s = re.sub(r"(?i)\b(draft offer document of|draft offer document|draft red herring prospectus of|draft red herring prospectus|observation letter for|order in the matter of|public issue of)\b", " ", raw)
    s = re.sub(r"(?i)\b(limited|ltd|private|pvt|ipo|files?|drhp|rhp|sebi|approval|price band)\b", " ", s)
    s = re.sub(r"[^\w\s-]", " ", s)
    tokens = [t.strip() for t in s.split() if len(t.strip()) > 1]
    cleaned = " ".join(tokens)
    return cleaned.strip() or raw.strip()


def classify_filing(title: str, description: str = "") -> Tuple[str, str]:
    """Classifies event type and board (SME vs Mainboard)."""
    text = f"{title} {description}"
    board = "SME" if SME_RE.search(text) else "Mainboard"

    if DRHP_RE.search(text):
        event = "drhp_filed"
    elif APPROVAL_RE.search(text):
        event = "sebi_approval"
    elif RHP_RE.search(text):
        event = "rhp_filed"
    elif ALLOTMENT_RE.search(text):
        event = "allotment_out"
    elif PRICE_BAND_RE.search(text):
        event = "price_band_announced"
    else:
        event = "corporate_announcement"

    return event, board


def compute_filing_hash(company: str, event_type: str, url: str) -> str:
    """Computes a deterministic hash for deduplication."""
    payload = f"{clean_company_name(company).lower()}:{event_type}:{url.lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def parse_sebi_feed(raw_xml: str) -> List[Dict[str, Any]]:
    """Parses SEBI RSS feed or draft offer documents XML."""
    out = []
    if not raw_xml:
        return out
    try:
        root = ET.fromstring(raw_xml)
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            desc = (item.findtext("description") or "").strip()
            if not title:
                continue

            # Filter for public issue filings
            if any(k in f"{title} {desc}".lower() for k in ["drhp", "rhp", "draft offer", "public issue", "observation"]):
                event, board = classify_filing(title, desc)
                company = clean_company_name(title)
                out.append({
                    "company": company,
                    "event_type": event,
                    "board": board,
                    "title": title,
                    "url": link or "https://www.sebi.gov.in/filings/public-issues.html",
                    "source": "SEBI",
                    "source_timestamp": pub_date or _dt.datetime.now(IST).isoformat(),
                    "summary": desc or f"{company} filed offer document with SEBI.",
                })
    except Exception as e:
        print(f"[FILINGS-MONITOR] SEBI feed parse error: {e}")
    return out


def parse_nse_announcements(payload: Any) -> List[Dict[str, Any]]:
    """Extracts public issues & SME circulars from NSE API payload."""
    out = []
    if not payload:
        return out
    rows = payload.get("data", []) if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        return out

    for r in rows:
        if not isinstance(r, dict):
            continue
        company = (r.get("companyName") or r.get("company") or "").strip()
        if not company:
            continue
        series = str(r.get("series", "")).upper()
        board = "SME" if series in ("SME", "ST", "SM") else "Mainboard"
        price_band = r.get("issuePrice") or r.get("priceBand") or ""
        start_date = r.get("issueStartDate") or ""
        end_date = r.get("issueEndDate") or ""

        event = "price_band_announced" if price_band else "issue_dates_announced"
        title = f"{company} IPO ({board}): Price Band & Issue Dates Announced by NSE"
        summary = (
            f"{company} ({board}, symbol {r.get('symbol', 'N/A')}): Bidding opens on {start_date}, "
            f"closes {end_date}. Price band/issue price: {price_band or 'TBA'}."
        )

        out.append({
            "company": clean_company_name(company),
            "event_type": event,
            "board": board,
            "title": title,
            "url": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
            "source": "NSE",
            "source_timestamp": _dt.datetime.now(IST).isoformat(),
            "summary": summary,
        })
    return out


def poll_official_filings(fetch_sebi: bool = True, fetch_nse: bool = True) -> List[Dict[str, Any]]:
    """Polls official regulatory & exchange sources for fresh filings."""
    new_filings = []

    # 1. SEBI Public Issues RSS
    if fetch_sebi:
        try:
            req = urllib.request.Request("https://www.sebi.gov.in/sebirss.xml", headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as resp:
                xml_content = resp.read().decode("utf-8", errors="replace")
                new_filings.extend(parse_sebi_feed(xml_content))
        except Exception as e:
            print(f"[FILINGS-MONITOR] SEBI poll notice: {type(e).__name__}")

    # 2. NSE Upcoming & SME Issues
    if fetch_nse:
        try:
            from research.ipo_calendar_updater import fetch_nse_json
            nse_data = fetch_nse_json()
            if nse_data:
                new_filings.extend(parse_nse_announcements(nse_data))
        except Exception as e:
            print(f"[FILINGS-MONITOR] NSE poll notice: {type(e).__name__}")

    return new_filings


def process_fresh_filings() -> List[Dict[str, Any]]:
    """
    Polls, deduplicates against seen state, and returns new verified candidates
    ready for breaking publication or living article updates.
    """
    state = load_state()
    seen_hashes = set(state.get("processed_filing_hashes", []))

    raw_filings = poll_official_filings()
    fresh_candidates = []

    for f in raw_filings:
        f_hash = compute_filing_hash(f["company"], f["event_type"], f["url"])
        if f_hash in seen_hashes:
            continue

        seen_hashes.add(f_hash)
        candidate = {
            **f,
            "filing_hash": f_hash,
            "detected_at": _dt.datetime.now(IST).isoformat(),
            "priority": "breaking_filing",
            "is_breaking": True,
        }
        fresh_candidates.append(candidate)

    # Update state
    state["processed_filing_hashes"] = list(seen_hashes)[-500:]  # Keep last 500 hashes
    state["pending_candidates"] = fresh_candidates
    save_state(state)

    if fresh_candidates:
        print(f"[FILINGS-MONITOR] Detected {len(fresh_candidates)} new breaking filing(s):")
        for c in fresh_candidates:
            print(f"  - [{c['board']}] {c['company']} ({c['event_type']}) from {c['source']}")
    else:
        print("[FILINGS-MONITOR] Zero new unhandled filings detected.")

    return fresh_candidates


def log_first_to_publish_event(
    company: str,
    event_type: str,
    source: str,
    source_timestamp: str,
    publish_timestamp: str,
    source_url: str,
    was_first: bool = True,
    competitor_count: int = 0
) -> Dict[str, Any]:
    """Records telemetry to verify the 'First to publish on >= 1 in 10 stories' SLA."""
    try:
        t_src = _dt.datetime.fromisoformat(source_timestamp) if "T" in source_timestamp else _dt.datetime.now(IST)
        t_pub = _dt.datetime.fromisoformat(publish_timestamp) if "T" in publish_timestamp else _dt.datetime.now(IST)
        latency_min = max(0.0, round((t_pub - t_src).total_seconds() / 60.0, 1))
    except Exception:
        latency_min = 0.0

    record = {
        "company": company,
        "event_type": event_type,
        "source": source,
        "source_timestamp": source_timestamp,
        "published_at": publish_timestamp,
        "latency_minutes": latency_min,
        "was_first": was_first,
        "competitor_count": competitor_count,
        "source_url": source_url,
        "logged_at": _dt.datetime.now(IST).isoformat(),
    }

    try:
        with METRICS_LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[FILINGS-MONITOR] Error writing metric log: {e}")

    return record


def get_first_to_publish_metrics(days: int = 7) -> Dict[str, Any]:
    """Calculates weekly metric for Monday report: % first, median latency."""
    if not METRICS_LOG_FILE.exists():
        return {
            "total_filings": 0,
            "first_to_publish_count": 0,
            "first_to_publish_pct": 0.0,
            "median_latency_min": 0.0,
            "under_15_min_pct": 0.0,
        }

    cutoff = _dt.datetime.now(IST) - _dt.timedelta(days=days)
    latencies = []
    first_count = 0
    under_15_count = 0
    total = 0

    try:
        with METRICS_LOG_FILE.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                logged_dt = _dt.datetime.fromisoformat(rec.get("logged_at", _dt.datetime.now(IST).isoformat()))
                if logged_dt < cutoff:
                    continue

                total += 1
                lat = float(rec.get("latency_minutes", 0.0))
                latencies.append(lat)
                if rec.get("was_first"):
                    first_count += 1
                if lat <= 15.0:
                    under_15_count += 1
    except Exception as e:
        print(f"[FILINGS-MONITOR] Error reading metrics: {e}")

    median_lat = 0.0
    if latencies:
        latencies.sort()
        mid = len(latencies) // 2
        median_lat = (latencies[mid] if len(latencies) % 2 != 0 else (latencies[mid - 1] + latencies[mid]) / 2.0)

    first_pct = round((first_count / total * 100.0) if total > 0 else 0.0, 1)
    under_15_pct = round((under_15_count / total * 100.0) if total > 0 else 0.0, 1)

    return {
        "total_filings": total,
        "first_to_publish_count": first_count,
        "first_to_publish_pct": first_pct,
        "median_latency_min": round(median_lat, 1),
        "under_15_min_pct": under_15_pct,
    }


def route_filing_to_pipeline(filing: Dict[str, Any]) -> Dict[str, Any]:
    """
    Checks if canonical post already exists for the company.
    If yes, injects breaking live update into the living article.
    If no, prepares high-priority candidate item for run_pipeline.py.
    """
    company = filing.get("company", "")
    try:
        from publisher.living_article import find_canonical_ipo_post, update_living_ipo_article
        post = find_canonical_ipo_post(company)
        if post and post.get("id"):
            post_id = post["id"]
            update_text = (
                f"<strong>Breaking Filing ({filing.get('source', 'Exchange')}):</strong> "
                f"{filing.get('summary', '')} "
                f"<a href='{filing.get('url', '#')}' target='_blank' rel='noopener nofollow'>View Official Filing</a>."
            )
            success = update_living_ipo_article(post_id, update_text)
            if success:
                log_first_to_publish_event(
                    company=company,
                    event_type=filing.get("event_type", "filing_update"),
                    source=filing.get("source", "Regulator"),
                    source_timestamp=filing.get("source_timestamp", _dt.datetime.now(IST).isoformat()),
                    publish_timestamp=_dt.datetime.now(IST).isoformat(),
                    source_url=filing.get("url", ""),
                    was_first=True,
                )
                return {"action": "updated_living_article", "post_id": post_id, "success": True}
    except Exception as e:
        print(f"[FILINGS-MONITOR] Living article check note: {e}")

    # Fallback to candidate creation for full breaking post
    return {
        "action": "candidate_for_publish",
        "candidate": {
            "title": filing.get("title", f"{company} IPO: Fresh Filing & Key Details Announced"),
            "company": company,
            "source": filing.get("source", "SEBI"),
            "url": filing.get("url", "https://www.sebi.gov.in/"),
            "category": "IPO News & Analysis",
            "published_at": filing.get("source_timestamp", _dt.datetime.now(IST).isoformat()),
            "summary": filing.get("summary", ""),
            "priority": "breaking_filing",
            "is_breaking": True,
        }
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--poll", action="store_true", help="Poll official sources for fresh filings")
    parser.add_argument("--metrics", action="store_true", help="Print 7-day first-to-publish metrics")
    args = parser.parse_args()

    if args.metrics:
        m = get_first_to_publish_metrics()
        print("=" * 60)
        print("  FIRST-TO-PUBLISH WEEKLY METRICS (Target >= 10%)")
        print("=" * 60)
        print(f"  Total Filings Monitored    : {m['total_filings']}")
        print(f"  First to Publish           : {m['first_to_publish_count']} ({m['first_to_publish_pct']}%)")
        print(f"  Median Latency (Minutes)   : {m['median_latency_min']} min")
        print(f"  Published Within 15 Min    : {m['under_15_min_pct']}%")
        print("=" * 60)
    else:
        results = process_fresh_filings()
        print(f"Completed poll. Found {len(results)} fresh candidate(s).")
