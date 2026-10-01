"""
Builds data/entity_map.json: listed companies keyed by ISIN, plus the index list, for hub term assignment.

Sources (each optional; whatever loads is merged, ISIN is the key):
  --nse   NSE equity list CSV (EQUITY_L.csv: SYMBOL, NAME OF COMPANY, SERIES, ..., ISIN NUMBER)
  --bse   BSE equity list CSV (Security Code, Security Id, Security Name, ..., ISIN No)
  --ipo-feed  the exchange IPO feed the pipeline already ingests (recent / upcoming IPOs)
Paths or URLs. Rows without an ISIN are keyed "SYM:<NSE symbol>" until an ISIN is known.

    python tools/build_entity_map.py                       # IPO feed only (default URLs that are reachable)
    python tools/build_entity_map.py --nse https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import io
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "entity_map.json"
IPO_FEED_URL = "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json"
ISIN_RE = re.compile(r"\bIN[A-Z0-9]{9}\d\b")

# Indices tracked as hubs (/index/<slug>/). Aliases are matched case-insensitively in headlines.
INDICES: List[Dict] = [
    {"slug": "nifty-50", "name": "Nifty 50", "aliases": ["nifty 50", "nifty50", "nifty"]},
    {"slug": "sensex", "name": "Sensex", "aliases": ["sensex", "bse sensex", "s&p bse sensex"]},
    {"slug": "bank-nifty", "name": "Bank Nifty", "aliases": ["bank nifty", "nifty bank", "banknifty"]},
    {"slug": "nifty-next-50", "name": "Nifty Next 50", "aliases": ["nifty next 50"]},
    {"slug": "nifty-it", "name": "Nifty IT", "aliases": ["nifty it"]},
    {"slug": "nifty-midcap-100", "name": "Nifty Midcap 100", "aliases": ["nifty midcap 100", "nifty midcap"]},
    {"slug": "nifty-smallcap-100", "name": "Nifty Smallcap 100", "aliases": ["nifty smallcap 100", "nifty smallcap"]},
    {"slug": "nifty-financial-services", "name": "Nifty Financial Services", "aliases": ["nifty financial services", "finnifty", "fin nifty"]},
    {"slug": "nifty-auto", "name": "Nifty Auto", "aliases": ["nifty auto"]},
    {"slug": "nifty-pharma", "name": "Nifty Pharma", "aliases": ["nifty pharma"]},
    {"slug": "nifty-fmcg", "name": "Nifty FMCG", "aliases": ["nifty fmcg"]},
    {"slug": "nifty-metal", "name": "Nifty Metal", "aliases": ["nifty metal"]},
    {"slug": "nifty-realty", "name": "Nifty Realty", "aliases": ["nifty realty"]},
    {"slug": "nifty-psu-bank", "name": "Nifty PSU Bank", "aliases": ["nifty psu bank"]},
    {"slug": "nifty-energy", "name": "Nifty Energy", "aliases": ["nifty energy"]},
    {"slug": "bse-midcap", "name": "BSE Midcap", "aliases": ["bse midcap"]},
    {"slug": "bse-smallcap", "name": "BSE Smallcap", "aliases": ["bse smallcap"]},
    {"slug": "india-vix", "name": "India VIX", "aliases": ["india vix"]},
    {"slug": "gift-nifty", "name": "GIFT Nifty", "aliases": ["gift nifty"]},
]


def _read(src: str) -> Optional[str]:
    try:
        if re.match(r"https?://", src):
            req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0 (ipob entity map)", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8-sig", "replace")
        return Path(src).read_text(encoding="utf-8-sig")
    except Exception as e:
        print(f"[ENTITY MAP] could not read {src}: {type(e).__name__}")
        return None


def _rows(text: Optional[str]) -> List[Dict[str, str]]:
    if not text:
        return []
    return [{(k or "").strip().upper(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(io.StringIO(text))]


def _key(isin: str, symbol: str) -> Optional[str]:
    if isin and ISIN_RE.fullmatch(isin):
        return isin
    return f"SYM:{symbol}" if symbol else None


def _merge(stocks: Dict[str, Dict], key: Optional[str], **fields) -> None:
    if not key:
        return
    rec = stocks.setdefault(key, {})
    for k, v in fields.items():
        if v and not rec.get(k):
            rec[k] = v


def from_nse(rows: Iterable[Dict[str, str]], stocks: Dict[str, Dict]) -> int:
    n = 0
    for r in rows:
        sym, isin = r.get("SYMBOL", ""), r.get("ISIN NUMBER", "")
        _merge(stocks, _key(isin, sym), isin=isin if ISIN_RE.fullmatch(isin or "") else "", nse_symbol=sym,
               name=r.get("NAME OF COMPANY", ""), series=r.get("SERIES", ""),
               board="sme" if r.get("SERIES", "") in ("SM", "ST") else "mainboard")
        n += 1
    return n


def from_bse(rows: Iterable[Dict[str, str]], stocks: Dict[str, Dict]) -> int:
    n = 0
    for r in rows:
        isin = r.get("ISIN NO", "")
        if not ISIN_RE.fullmatch(isin or ""):
            continue
        _merge(stocks, isin, isin=isin, bse_code=r.get("SECURITY CODE", ""), name=r.get("SECURITY NAME", ""))
        n += 1
    return n


def from_ipo_feed(payload: Optional[Dict], stocks: Dict[str, Dict]) -> int:
    n = 0
    for i in (payload or {}).get("ipos", []):
        if not isinstance(i, dict):
            continue
        m = ISIN_RE.search(json.dumps(i.get("raw", {})))
        isin = m.group(0) if m else ""
        sym = (i.get("symbol") or "").upper()
        _merge(stocks, _key(isin, sym), isin=isin, nse_symbol=sym, name=i.get("companyName", ""),
               bse_code=str(i.get("bseScripCode") or ""), series=i.get("series", ""),
               board="sme" if (i.get("series") or "").upper() == "SME" else "mainboard", ipo=True)
        n += 1
    return n


def build(nse: Optional[str] = None, bse: Optional[str] = None, ipo_feed: Optional[str] = IPO_FEED_URL) -> Dict:
    stocks: Dict[str, Dict] = {}
    sources = []
    if nse and (c := from_nse(_rows(_read(nse)), stocks)):
        sources.append({"name": "NSE equity list", "rows": c})
    if bse and (c := from_bse(_rows(_read(bse)), stocks)):
        sources.append({"name": "BSE equity list", "rows": c})
    if ipo_feed:
        text = _read(ipo_feed)
        try:
            payload = json.loads(text) if text else None
        except ValueError:
            payload = None
        if (c := from_ipo_feed(payload, stocks)):
            sources.append({"name": "Exchange IPO feed (NSE/BSE issue data)", "rows": c})
    return {
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "sources": sources,
        "stocks": dict(sorted(stocks.items())),
        "indices": INDICES,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nse", help="NSE EQUITY_L.csv path or URL")
    ap.add_argument("--bse", help="BSE equity list CSV path or URL")
    ap.add_argument("--ipo-feed", default=IPO_FEED_URL, help="exchange IPO feed JSON path or URL ('' to skip)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    data = build(args.nse, args.bse, args.ipo_feed or None)
    if not data["stocks"]:
        print("[ENTITY MAP] no source could be read; existing map left unchanged")
        return 1
    args.out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ENTITY MAP] {len(data['stocks'])} companies, {len(data['indices'])} indices -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
