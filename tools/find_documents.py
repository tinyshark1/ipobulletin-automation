#!/usr/bin/env python3
"""Find official IPO documents (Part 9.3): SEBI, BSE, NSE and the registrar - never an aggregator.

Dry run by default; --download fetches the PDFs into n15/pdf/ (max 6 per run, as the workflow cap says) and writes
an index of label -> official URL -> local file into n15/documents.json.

    python tools/find_documents.py --out n15/pdf --index n15/documents.json [--max 6] [--download]
"""
from __future__ import annotations
import argparse, json, re, urllib.request
from pathlib import Path

ALLOW = ("sebi.gov.in", "bseindia.com", "nseindia.com")
UA = {"User-Agent": "IPO-Bulletin-Docs/1.0 (+https://ipobulletin.com)"}

def fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def official(url: str) -> bool:
    return any(host in url for host in ALLOW)

def extract_links(html: str, base: str) -> list[tuple[str, str]]:
    out = []
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S):
        label = re.sub(r"<[^>]+>", "", text).strip()
        if not href.lower().endswith(".pdf"):
            continue
        url = href if href.startswith("http") else base.rstrip("/") + "/" + href.lstrip("/")
        if not official(url):
            continue
        if re.search(r"(drhp|rhp|prospectus|anchor|allotment|notice)", label + " " + url, re.I):
            out.append((label[:120] or "document", url))
    return out

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="n15/pdf")
    ap.add_argument("--index", default="n15/documents.json")
    ap.add_argument("--max", type=int, default=6)
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args(argv)

    pages = {
        "SEBI": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=8",
        "BSE": "https://www.bseindia.com/markets/publicIssues/DisplayIPO",
        "NSE": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
    }
    found, errors = [], {}
    for name, url in pages.items():
        try:
            found += [(name, label, u) for label, u in extract_links(fetch(url), url)]
        except Exception as e:
            errors[name] = type(e).__name__

    seen, unique = set(), []
    for source, label, url in found:
        if url in seen:
            continue
        seen.add(url)
        unique.append({"source": source, "label": label, "url": url})

    print(f"[DOCS] {len(unique)} official documents found; sources that refused: {errors or 'none'}")
    for d in unique[:args.max]:
        print(f"  {d['source']:<5} {d['label'][:70]} -> {d['url'][:90]}")

    if args.download and unique:
        out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
        saved = []
        for d in unique[:args.max]:
            name = re.sub(r"[^a-z0-9]+", "-", d["label"].lower())[:60] + ".pdf"
            try:
                req = urllib.request.Request(d["url"], headers=UA)
                with urllib.request.urlopen(req, timeout=60) as r, (out / name).open("wb") as fh:
                    fh.write(r.read())
                d["local"] = str(out / name)
                saved.append(name)
            except Exception as e:
                d["error"] = type(e).__name__
        Path(args.index).parent.mkdir(parents=True, exist_ok=True)
        Path(args.index).write_text(json.dumps({"documents": unique}, indent=2), encoding="utf-8")
        print(f"[DOCS] saved {len(saved)} PDFs into {out}; index at {args.index}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
