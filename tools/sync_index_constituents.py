"""
Sync index constituents into the ipob-hubs taxonomies (Phase 2: Nifty 50, Bank Nifty and Sensex hubs and
their stock hubs).

    python tools/sync_index_constituents.py                          # dry run: report only, changes nothing
    python tools/sync_index_constituents.py --csv nifty50.csv         # dry run from a local copy of the list
    python tools/sync_index_constituents.py --execute                 # apply (only after the owner approves)

Source: the official NSE Indices constituent list (CSV: Company Name, Industry, Symbol, Series, ISIN Code).
For every constituent it finds the stock hub term (by ISIN, then NSE symbol, then slug = lower-case symbol)
and plans to create it (name, slug, nse_symbol, isin, sector) or fill missing / changed meta. The index term
gets constituents (symbols), constituents_as_of (today, IST) and constituents_source.
Safety: the list must have the expected number of rows (Nifty 50: exactly 50, Bank Nifty: 12-20, Sensex: exactly
30) or nothing is planned;
existing names and slugs are never changed; new stock hubs stay noindex until they have coverage
(thin-page guard), and the index page links only to stock hubs that have posts.
Writes data/index_sync_report.json (no secrets).
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mailer import settings  # noqa: E402  (WORDPRESS_URL + application-password auth)
from research.entity_terms import clean_company  # noqa: E402

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
REPORT = ROOT / "data" / "index_sync_report.json"
INDICES = {
    "nifty-50": {
        "name": "Nifty 50",
        "size": (50, 50),
        "urls": ["https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv",
                 "https://nsearchives.nseindia.com/content/indices/ind_nifty50list.csv",
                 "https://archives.nseindia.com/content/indices/ind_nifty50list.csv"],
    },
    "bank-nifty": {
        "name": "Bank Nifty",
        "size": (12, 20),          # 12 historically, 14 since the 2025 index rules; a range so the guard still holds
        "urls": ["https://www.niftyindices.com/IndexConstituent/ind_niftybanklist.csv",
                 "https://nsearchives.nseindia.com/content/indices/ind_niftybanklist.csv",
                 "https://archives.nseindia.com/content/indices/ind_niftybanklist.csv"],
    },
    # BSE publishes no plain CSV of Sensex constituents: pass --csv with the 30 rows in the same columns
    # (Company Name, Industry, Symbol = NSE symbol, Series, ISIN Code), e.g. copied from bseindia.com.
    "sensex": {
        "name": "Sensex",
        "size": (30, 30),
        "urls": [],
        "source": "https://www.bseindia.com/sensex/code/16/",
    },
}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"

Http = Callable[[str, str, Optional[Dict]], Dict]


# ---- source list -------------------------------------------------------------------------------------------
def fetch_list(urls: List[str]) -> tuple:
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv,*/*"})
            with urllib.request.urlopen(req, timeout=30) as r:
                text = r.read().decode("utf-8-sig", "replace")
            if "Symbol" in text:
                return text, url
            print(f"[INDEX] {url}: not a constituent CSV")
        except Exception as e:
            print(f"[INDEX] {url}: {type(e).__name__}")
    return "", ""


def parse_list(text: str) -> List[Dict]:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        sym = r.get("symbol", "").upper()
        if not sym or r.get("series", "EQ").upper() not in ("EQ", "BE", ""):
            continue
        rows.append({"symbol": sym, "name": clean_company(r.get("company name", "")) or sym,
                     "sector": r.get("industry", ""), "isin": r.get("isin code", "").upper()})
    return rows


# ---- WordPress -------------------------------------------------------------------------------------------
def http_json(method: str, url: str, body: Optional[Dict] = None) -> Dict:
    headers = {"Accept": "application/json", **settings.wp_auth_header()}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"status": r.status, "data": json.loads(r.read().decode("utf-8") or "null")}
    except urllib.error.HTTPError as e:
        try:
            return {"status": e.code, "data": json.loads(e.read().decode("utf-8") or "null")}
        except Exception:
            return {"status": e.code, "data": None}


def lookup(http: Http, base: str, taxonomy: str, slug: str, isin: str = "", symbol: str = "") -> Optional[Dict]:
    q = {"taxonomy": taxonomy, "slug": slug}
    if isin:
        q["isin"] = isin
    if symbol:
        q["symbol"] = symbol
    res = http("GET", f"{base}/wp-json/ipob/v1/lookup?{urllib.parse.urlencode(q)}", None)
    if res["status"] == 404:
        raise RuntimeError("ipob-hubs plugin is not active on the site (lookup returned 404)")
    data = res["data"] if res["status"] == 200 and isinstance(res["data"], dict) else {}
    return data if data.get("found") else None


def term_meta(http: Http, base: str, rest: str, term_id: int) -> Dict:
    res = http("GET", f"{base}/wp-json/wp/v2/{rest}/{term_id}?context=edit&_fields=id,meta", None)
    meta = (res["data"] or {}).get("meta") if res["status"] == 200 and isinstance(res["data"], dict) else None
    return meta if isinstance(meta, dict) else {}


# ---- plan / apply ----------------------------------------------------------------------------------------
def plan(index_slug: str, rows: List[Dict], source_url: str, http: Http, base: str, today: _dt.date) -> Dict:
    cfg = INDICES[index_slug]
    out = {"index": index_slug, "source": source_url, "rows": len(rows), "as_of": today.isoformat(),
           "actions": [], "errors": []}
    lo, hi = cfg["size"]
    if not lo <= len(rows) <= hi:
        want = str(lo) if lo == hi else f"{lo}-{hi}"
        out["errors"].append(f"expected {want} constituents, got {len(rows)}; nothing planned")
        return out
    for r in rows:
        slug = r["symbol"].lower()
        found = lookup(http, base, "ipob_stock", slug, r["isin"], r["symbol"])
        want = {"nse_symbol": r["symbol"], "isin": r["isin"], "sector": r["sector"]}
        want = {k: v for k, v in want.items() if v}
        if not found:
            out["actions"].append({"op": "create_stock", "slug": slug, "name": r["name"], "meta": want})
            continue
        have = term_meta(http, base, "stocks", found["id"])
        diff = {k: v for k, v in want.items() if (have.get(k) or "") != v}
        if diff:
            out["actions"].append({"op": "update_stock", "id": found["id"], "slug": found["slug"], "meta": diff})
    meta = {"constituents": ",".join(r["symbol"] for r in rows), "constituents_as_of": today.isoformat(),
            "constituents_source": source_url}
    idx = lookup(http, base, "ipob_index", index_slug)
    if not idx:
        out["actions"].append({"op": "create_index", "slug": index_slug, "name": cfg["name"], "meta": meta})
    else:
        have = term_meta(http, base, "indices", idx["id"])
        old = set(filter(None, (have.get("constituents") or "").split(",")))
        new = {r["symbol"] for r in rows}
        out["added"], out["removed"] = sorted(new - old), sorted(old - new) if old else []
        if old != new or (have.get("constituents_source") or "") != source_url:
            out["actions"].append({"op": "update_index", "id": idx["id"], "slug": idx["slug"], "meta": meta})
    return out


def apply(report: Dict, http: Http, base: str, pause: float = 0.5, sleep=None) -> Dict:
    sleep = sleep or time.sleep
    done, failed = 0, 0
    for a in report["actions"]:
        if a["op"] in ("create_stock", "create_index"):
            rest = "stocks" if a["op"] == "create_stock" else "indices"
            res = http("POST", f"{base}/wp-json/wp/v2/{rest}", {"name": a["name"], "slug": a["slug"], "meta": a["meta"]})
        else:
            rest = "stocks" if a["op"] == "update_stock" else "indices"
            res = http("POST", f"{base}/wp-json/wp/v2/{rest}/{a['id']}", {"meta": a["meta"]})
        ok = res["status"] in (200, 201)
        a["result"] = "ok" if ok else f"HTTP {res['status']}"
        done += ok
        failed += not ok
        sleep(pause)
    return {"applied": done, "failed": failed}


def main(argv=None, http: Http = http_json) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--index", default="nifty-50", choices=sorted(INDICES))
    ap.add_argument("--csv", help="local CSV instead of downloading the official list")
    ap.add_argument("--execute", action="store_true", help="apply the plan (owner approval required)")
    ap.add_argument("--report", default=str(REPORT))
    args = ap.parse_args(argv)

    cfg = INDICES[args.index]
    if args.csv:
        text, source = Path(args.csv).read_text(encoding="utf-8-sig"), cfg.get("source") or cfg["urls"][0]
    elif not cfg["urls"]:
        print(f"[INDEX] {args.index}: no downloadable official list; run with --csv")
        return 1
    else:
        text, source = fetch_list(cfg["urls"])
    if not text:
        print("[INDEX] constituent list unavailable; nothing to do")
        return 1
    rows = parse_list(text)
    base = settings.SITE_URL
    try:
        report = plan(args.index, rows, source, http, base, _dt.datetime.now(IST).date())
    except RuntimeError as e:
        print(f"[INDEX] {e}")
        return 1
    counts = {}
    for a in report["actions"]:
        counts[a["op"]] = counts.get(a["op"], 0) + 1
    report["mode"] = "execute" if args.execute and not report["errors"] else "dry-run"
    if args.execute and not report["errors"]:
        report.update(apply(report, http, base))
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2))
    print(f"[INDEX] {args.index}: {report['rows']} constituents, mode={report['mode']}, planned "
          + (", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "nothing")
          + (f", applied={report.get('applied', 0)}, failed={report.get('failed', 0)}" if report["mode"] == "execute" else "")
          + (f", added={report.get('added')}, removed={report.get('removed')}" if report.get("added") or report.get("removed") else ""))
    for e in report["errors"]:
        print(f"[INDEX] ERROR: {e}")
    return 1 if report["errors"] or report.get("failed") else 0


if __name__ == "__main__":
    sys.exit(main())
