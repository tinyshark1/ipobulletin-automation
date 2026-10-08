"""
Official listed-company register (work order A, 8 Oct 2026): every company listed on NSE (main board + Emerge SME)
and BSE (equity + SME), with symbol and listing date, refreshed once a day and cached in
data/listed_register.json. The publishing pipeline uses it so an already-listed company is never published as an
"upcoming IPO / DRHP" story, and "listing day" stories only run in the 7 days after the real listing date.

Sources (official exchange files):
  NSE  https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv            (symbol, name, listing date)
  NSE  https://nsearchives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv
  BSE  api.bseindia.com ListofScripData (Equity / SME, active scrips; no listing date: the first day a scrip is
       seen in the daily refresh is kept as an approximate listing date, so new BSE-only listings get one)

When a download fails the last good copy is kept (per source); `stale_days()` reports its age so the refresh job
can alert after 3 days. Names are matched fuzzily on a normalised company name (rapidfuzz).
"""
from __future__ import annotations

import csv
import datetime as _dt
import io
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "listed_register.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
SOURCES = {
    "nse_main": "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
    "nse_sme": "https://nsearchives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv",
    "bse_equity": "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w?Group=&Scripcode=&industry=&segment=Equity&status=Active",
    "bse_sme": "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w?Group=&Scripcode=&industry=&segment=SME&status=Active",
}
STALE_ALERT_DAYS = 3
# Second route for BSE: the CSV behind bseindia.com "List of Scrips" (Download). Last resort: a copy saved by hand
# from that page into data/bse_scrips_<segment>.csv (BSE blocks some cloud IPs), used until a download works.
BSE_CSV_URLS = {
    "bse_equity": "https://api.bseindia.com/BseIndiaAPI/api/LitsOfScripCSVDownload/w?segment=Equity&status=Active&industry=&Group=&Scripcode=",
    "bse_sme": "https://api.bseindia.com/BseIndiaAPI/api/LitsOfScripCSVDownload/w?segment=SME&status=Active&industry=&Group=&Scripcode=",
}
SEGMENTS = {"main": ("nse_main", "bse_equity"), "sme": ("nse_sme", "bse_sme")}
NOISE = re.compile(r"\b(limited|ltd|the|pvt|private|co|company|corporation|corp|inc|india|ipo|sme|of|and)\b")
_SOFT_NOISE = re.compile(r"\b(limited|ltd|the|pvt|private|co|company|corporation|corp|inc|ipo|sme|of|and)\b")   # keeps "india"
FUZZY_MIN = 93


def norm(name: str) -> str:
    """'Ather Energy Limited' -> 'ather energy'; '&' -> 'and'; punctuation dropped."""
    s = (name or "").lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", NOISE.sub(" ", s)).strip()


def _date(s: str) -> Optional[str]:
    s = (s or "").strip()
    for fmt in ("%d-%b-%Y", "%d-%B-%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"):
        try:
            return _dt.datetime.strptime(s.title() if "%b" in fmt or "%B" in fmt else s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _headers(url: str) -> Dict[str, str]:
    """Browser-like headers; BSE's API refuses requests without its own Referer / Origin."""
    site = "https://www.bseindia.com" if "bseindia" in url else "https://www.nseindia.com"
    return {"User-Agent": UA, "Accept": "application/json, text/plain, text/csv, */*", "Accept-Language": "en-IN,en;q=0.9",
            "Referer": site + "/", "Origin": site}


def _get(url: str, tries: int = 3, sleep=time.sleep) -> bytes:
    """GET with retries and backoff (2 s, 4 s)."""
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=_headers(url)), timeout=40) as r:
                return r.read()
        except Exception:
            if n == tries - 1:
                raise
            sleep(2 ** (n + 1))


def parse_nse_csv(raw: bytes, board: str) -> List[Dict]:
    text = raw.decode("utf-8-sig", "replace")
    rows = list(csv.DictReader(io.StringIO(text)))
    out = []
    for row in rows:
        r = {re.sub(r"[^A-Z]", "", (k or "").upper()): (v or "").strip() for k, v in row.items()}
        name = r.get("NAMEOFCOMPANY") or r.get("COMPANYNAME") or ""
        if not name:
            continue
        out.append({"name": name, "symbol": r.get("SYMBOL", ""), "exchange": "NSE", "board": board,
                    "listed": _date(r.get("DATEOFLISTING", ""))})
    return out


def parse_bse(raw: bytes, board: str) -> List[Dict]:
    """BSE list of scrips, either the API's JSON or the "List of Scrips" CSV download."""
    text = raw.decode("utf-8-sig", "replace").lstrip()
    if text[:1] in "[{":
        return parse_bse_json(raw, board)
    out = []
    for row in csv.DictReader(io.StringIO(text)):
        r = {re.sub(r"[^A-Z]", "", (k or "").upper()): (v or "").strip() for k, v in row.items()}
        name = r.get("ISSUERNAME") or r.get("SECURITYNAME") or r.get("COMPANYNAME") or ""
        if name and r.get("STATUS", "Active").lower().startswith("active"):
            out.append({"name": name, "symbol": r.get("SECURITYID") or r.get("SCRIPID") or r.get("SECURITYCODE", ""),
                        "exchange": "BSE", "board": board, "listed": None})
    return out


def parse_bse_json(raw: bytes, board: str) -> List[Dict]:
    data = json.loads(raw.decode("utf-8", "replace") or "[]")
    if isinstance(data, dict):
        data = data.get("Table") or data.get("data") or []
    out = []
    for row in data if isinstance(data, list) else []:
        name = row.get("Issuer_Name") or row.get("Scrip_Name") or row.get("scrip_name") or ""
        if name and str(row.get("Status", "Active")).lower().startswith("active"):
            out.append({"name": name, "symbol": str(row.get("scrip_id") or row.get("SCRIP_CD") or ""),
                        "exchange": "BSE", "board": board, "listed": _date(str(row.get("LISTING_DATE", "")))})
    return out


def load(path: Path = None) -> Dict:
    try:
        return json.loads((path or CACHE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"sources": {}, "companies": []}


def refresh(path: Path = None, get: Callable[[str], bytes] = None, today: _dt.date = None) -> Dict:
    """Downloads every source; a failed one keeps its last good rows. Returns the saved register."""
    path, get, today = path or CACHE, get or _get, today or _dt.date.today()
    old = load(path)
    old_by_src: Dict[str, List[Dict]] = {}
    for c in old.get("companies", []):
        old_by_src.setdefault(c.get("source", ""), []).append(c)
    first_seen = {(c["exchange"], c["symbol"] or norm(c["name"])): c.get("first_seen") for c in old.get("companies", [])}
    had_bse = {k for k in first_seen if k[0] == "BSE"}
    sources, companies = dict(old.get("sources", {})), []
    for src, url in SOURCES.items():
        board = "main" if src.endswith("equity") else src.split("_")[1]
        urls = [url] + ([BSE_CSV_URLS[src]] if src in BSE_CSV_URLS else [])
        rows, err = [], None
        for u in urls:
            try:
                raw = get(u)
                rows = parse_nse_csv(raw, board) if src.startswith("nse") else parse_bse(raw, board)
                if len(rows) < 10:
                    raise ValueError(f"only {len(rows)} rows")
                break
            except Exception as e:
                rows, err = [], e
        if rows:
            sources[src] = {"ok": True, "fetched": today.isoformat(), "rows": len(rows)}
        else:
            rows = old_by_src.get(src, [])
            prev = sources.get(src, {})
            via = "cached"
            saved = (path.parent if path else CACHE.parent) / f"bse_scrips_{src.split('_')[1]}.csv"
            if not rows and src.startswith("bse") and saved.exists():          # never downloaded: hand-saved copy
                rows = parse_bse(saved.read_bytes(), board)
                via = f"saved copy {saved.name}"
            sources[src] = {"ok": False, "error": type(err).__name__ if err else "Error", "fetched": prev.get("fetched"),
                            "rows": len(rows)}
            print(f"[REGISTER] {src}: download failed ({type(err).__name__ if err else 'Error'}); keeping {len(rows)} {via} row(s)")
        for r in rows:
            key = (r["exchange"], r["symbol"] or norm(r["name"]))
            fs = first_seen.get(key)
            if fs is None and r["exchange"] == "BSE" and had_bse and key not in had_bse:
                fs = today.isoformat()               # new BSE scrip since the last refresh: listed about now
            companies.append({**r, "source": src, "first_seen": fs})
    companies.sort(key=lambda c: (c["exchange"], c["board"], c["symbol"], c["name"]))
    reg = {"updated": today.isoformat(), "sources": sources, "companies": companies}
    save(reg, path)
    _INDEX.clear()
    return reg


def save(reg: Dict, path: Path = None) -> None:
    """One company per line, sorted, so the daily commit is a small diff."""
    path = path or CACHE
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in reg["companies"])
    head = json.dumps({"updated": reg["updated"], "sources": reg["sources"]}, separators=(",", ":"))[:-1]
    path.write_text(head + ',"companies":[\n' + lines + "\n]}\n", encoding="utf-8")


def source_ages(reg: Dict = None, today: _dt.date = None) -> Dict[str, Optional[int]]:
    """Days since each source's last good download (None = never downloaded)."""
    reg, today = reg or load(), today or _dt.date.today()
    return {src: ((today - _dt.date.fromisoformat(s["fetched"])).days if s.get("fetched") else None)
            for src, s in reg.get("sources", {}).items()}


def staleness(reg: Dict = None, today: _dt.date = None) -> Dict:
    """{"alert": bool, "message": str, "ages": {...}}. Alert when NSE is stale, or when every source of a segment is.
    BSE alone failing is reported, not alerted: NSE still covers the segment."""
    ages = source_ages(reg, today)
    old = lambda a: a is None or a > STALE_ALERT_DAYS      # noqa: E731
    say = lambda src: f"{src} {'never downloaded' if ages.get(src) is None else str(ages[src]) + ' day(s) old'}"  # noqa: E731
    nse_stale = [s for s in ("nse_main", "nse_sme") if old(ages.get(s))]
    seg_stale = [seg for seg, srcs in SEGMENTS.items() if all(old(ages.get(s)) for s in srcs)]
    bse_stale = [s for s in ("bse_equity", "bse_sme") if old(ages.get(s))]
    if nse_stale or seg_stale:
        parts = [say(s) for s in sorted(set(nse_stale) | {x for seg in seg_stale for x in SEGMENTS[seg]})]
        return {"alert": True, "ages": ages, "message": "Register stale: " + "; ".join(parts) + "."}
    if bse_stale:
        return {"alert": False, "ages": ages,
                "message": "Only the BSE lists are not refreshed (" + "; ".join(say(s) for s in bse_stale)
                           + "); NSE lists are current, so the gate still works. BSE-only companies rely on the last "
                             "good BSE copy and the hand-kept list of known listings."}
    return {"alert": False, "ages": ages, "message": "All sources current."}


def stale_days(reg: Dict = None, today: _dt.date = None) -> Optional[int]:
    """Age in days of the oldest successful source download (None when never downloaded)."""
    reg, today = reg or load(), today or _dt.date.today()
    dates = [s.get("fetched") for s in reg.get("sources", {}).values()]
    if not dates or not all(dates):
        return None
    return (today - _dt.date.fromisoformat(min(dates))).days


# ---- lookup -------------------------------------------------------------------------------------------------------
_INDEX: Dict[str, object] = {}


def _index(companies: Iterable[Dict]) -> Dict:
    by_norm, by_first, by_symbol = {}, {}, {}
    for c in companies:
        n = norm(c.get("name", ""))
        if not n:
            continue
        cur = by_norm.get(n)
        listed = c.get("listed") or c.get("first_seen")
        if cur is None or (listed and (not cur.get("date") or listed < cur["date"])):
            by_norm[n] = {"name": c["name"], "symbol": c.get("symbol", ""), "exchange": c.get("exchange", ""),
                          "date": listed, "exact_date": bool(c.get("listed"))}
        by_first.setdefault(n.split()[0], set()).add(n)
        sym = (c.get("symbol") or "").upper()
        if sym and not sym.isdigit():
            by_symbol.setdefault(sym, n)
    return {"by_norm": by_norm, "by_first": by_first, "by_symbol": by_symbol}


def lookup(name: str, reg: Dict = None) -> Optional[Dict]:
    """Best register match for a company name: {name, symbol, exchange, date (ISO or None), exact_date}."""
    n = norm(name)
    if len(n) < 3:
        return None
    if reg is not None:
        idx = _index(reg.get("companies", []))
    else:
        if not _INDEX:
            _INDEX.update(_index(load().get("companies", [])))
        idx = _INDEX
    by_norm, by_first = idx["by_norm"], idx["by_first"]
    if n in by_norm:
        return by_norm[n]
    sym = re.sub(r"[^A-Z0-9]", "", (name or "").upper())
    if " " not in (name or "").strip() and sym in idx["by_symbol"]:        # "NSDL", "SWIGGY"
        return by_norm[idx["by_symbol"][sym]]
    first = n.split()[0]
    cands = by_first.get(first, set())
    if not cands:
        return None
    # "ntpc green" vs "ntpc green energy": the name is the start of a register name, with 2+ words, or a single word
    # that names only one company ("Ather"). A single word left after dropping "India" is not enough
    # ("Acme India" is not Acme Solar). A short register name is never the start of a longer, different name
    # ("INOX India" -> "inox" does not cover Inox Air Products; "Bank of India" does not cover Bank of Baroda).
    soft = re.sub(r"\s+", " ", _SOFT_NOISE.sub(" ", re.sub(r"[^a-z0-9 ]", " ", (name or "").lower().replace("&", " and ")))).strip()
    single_ok = len(cands) == 1 and len(soft.split()) == 1
    pref = [c for c in cands if c.startswith(n + " ") and (len(n.split()) >= 2 or single_ok)]
    pref += [c for c in cands if n.startswith(c + " ") and len(c.split()) >= 2]
    if pref:
        return by_norm[sorted(pref, key=len)[0]]
    # A headline subject with extra words ("Akums Drugs CDMO Scale"): its first 3, then 2 words, as the start of a name
    words = n.split()
    for k in (3, 2):
        if len(words) > k and all(len(w) >= 3 for w in words[:k]):     # "r k fashion" is not "R K Swamy"
            sub = " ".join(words[:k])
            pref = [c for c in cands if c == sub or c.startswith(sub + " ")]
            if len(pref) == 1:
                return by_norm[pref[0]]
    try:
        from rapidfuzz import fuzz, process
        best = process.extractOne(n, list(cands), scorer=fuzz.token_sort_ratio)
        if best and best[1] >= FUZZY_MIN:
            return by_norm[best[0]]
    except ImportError:
        pass
    return None


if __name__ == "__main__":
    r = refresh()
    print(json.dumps(r["sources"], indent=1))
    print(f"[REGISTER] {len(r['companies'])} listed companies cached; oldest source {stale_days(r)} day(s) old")
