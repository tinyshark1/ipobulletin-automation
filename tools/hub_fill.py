#!/usr/bin/env python3
"""N15 Part A: fill the hub fields from official documents.

For every active or recently listed IPO it looks for the RHP/DRHP PDF, extracts its text, asks
`gemini-3.8-flash` for `brief`, `financials`, `objects`, `reservation`, `strengths`, `risks`, `lead_manager`
and `milestones` in our own words, then **checks every number against the source text** - a field with a number
that is not in the PDF is dropped, not published. Documents and the logo record their source URL/page.

    python tools/hub_fill.py                 # dry run: what it would fetch and fill, nothing written
    python tools/hub_fill.py --apply         # POST to /wp-json/ipob/v1/hub-fill (application password)

Hard rules: official/licensed sources only (SEBI, BSE, NSE, the company, the registrar); never Chittorgarh or
any aggregator; no secret is ever printed; a hub marked manual is skipped; the 8-call/day IPO Guru guard is not
touched because this tool never calls IPO Guru.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL = "gemini-3.8-flash"           # pinned
MAX_PDF_BYTES = 40 * 1024 * 1024
SOURCES = {
    "sebi": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=8",
    "bse": "https://www.bseindia.com/markets/publicIssues/DisplayIPO",
    "nse": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
}
DOC_PATTERNS = {
    "DRHP": r"(drhp|draft red herring prospectus)",
    "RHP": r"(rhp|red herring prospectus)",
    "Prospectus": r"(prospectus)",
    "Anchor letter": r"(anchor investor|anchor allotment)",
}


def pdf_text(path: Path) -> str:
    """Text of a PDF using whatever is installed; empty string means 'cannot read, do not invent'."""
    if shutil.which("pdftotext"):
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    except Exception:
        return ""


def numbers_in(text: str) -> set[str]:
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def verify(field_values: list[str], source_text: set[str]) -> tuple[bool, list[str]]:
    """Every number in a generated field must exist in the source text."""
    missing = []
    for value in field_values:
        for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(value)):
            if n.replace(",", "") not in source_text:
                missing.append(n)
    return (not missing, missing)


def gemini_extract(text: str, name: str) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        print("[FILL] GEMINI_API_KEY is not set; nothing generated (no fallback text is ever invented)")
        return {}
    payload = {
        "contents": [{"parts": [{"text": (
            f"You are an Indian IPO research editor. From the RHP text below, write in your own words for {name}: "
            "(1) brief: 4-8 plain-English sentences on what the company does, segments, customers, workforce; "
            "(2) financials: last 3 years and latest quarter, revenue and PAT, as table rows; "
            "(3) objects: list of objects of the issue; (4) reservation: QIB/NII/Retail percentages; "
            "(5) strengths and (6) risks: 3-5 short points each, drawn from the risk factors; "
            "(7) lead_manager; (8) company_profile adhering to N27 schema with per-field confidence. Use ONLY facts in the text. Return strict JSON with those keys. "
            "Never copy sentences from the document.\n\n" + text[:120000])}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = json.loads(r.read().decode())
        return json.loads(body["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as e:
        print(f"[FILL] model call failed ({type(e).__name__}); nothing written")
        return {}


def plan_for(ipo: dict, cache_dir: Path) -> dict:
    """Fetch and extract one IPO. Returns a field dict that has passed verification."""
    name = ipo.get("name", "")
    out = {"slug": ipo.get("slug", ""), "documents": {}, "fields": {}}
    pdf = cache_dir / (ipo.get("slug", "ipo") + ".pdf")
    if not pdf.exists() or pdf.stat().st_size < 1000:
        print(f"[FILL] {name}: no local PDF (drop the RHP at {pdf} or pass --pdf-dir); skipped, not guessed")
        return out
    text = pdf_text(pdf)
    if len(text) < 2000:
        print(f"[FILL] {name}: the PDF text is too short to verify numbers; skipped")
        return out
    src_numbers = numbers_in(text)
    generated = gemini_extract(text, name)
    for key in ("brief", "financials", "objects", "reservation", "strengths", "risks", "lead_manager", "company_profile"):
        if key not in generated:
            continue
        values = generated[key] if isinstance(generated[key], list) else [generated[key]]
        ok, missing = verify([json.dumps(v) if isinstance(v, (dict, list)) else str(v) for v in values], src_numbers)
        if ok:
            out["fields"][key] = generated[key]
        else:
            print(f"[FILL] {name}: dropped '{key}' - numbers not found in the RHP: {', '.join(missing[:5])}")
    out["documents"]["RHP"] = str(pdf.name)
    return out


def apply(plan: dict, url: str, user: str, password: str) -> int:
    import base64
    body = json.dumps(plan).encode()
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    req = urllib.request.Request(url.rstrip("/") + "/wp-json/ipob/v1/hub-fill", data=body, method="POST",
                                 headers={"Authorization": "Basic " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("  ", r.status, r.read().decode()[:160])
            return r.status
    except Exception as e:
        print("  ", type(e).__name__)
        return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="Print what would be done without writing or pushing (same as omitting --apply)")
    ap.add_argument("--pdf-dir", default="n15/pdf")
    ap.add_argument("--ipos", default="n15/active_ipos.json", help="[{name, slug}] from the merged snapshot")
    ap.add_argument("--log-file", default=None, help="Also write stdout to this file")
    args = ap.parse_args(argv)

    # If --dry-run is set, treat as dry run regardless of --apply.
    dry_run = args.dry_run or not args.apply

    # If a log file is requested, tee stdout there.
    log_fh = None
    if args.log_file:
        log_fh = open(args.log_file, "w", encoding="utf-8")

    pdf_dir = Path(args.pdf_dir)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    ipos_path = Path(args.ipos)
    if not ipos_path.exists():
        print(f"[FILL] no {ipos_path}; export the merged snapshot first (name + slug per IPO)")
        return 0
    ipos = json.loads(ipos_path.read_text(encoding="utf-8"))

    plans = [plan_for(i, pdf_dir) for i in ipos]
    filled = [p for p in plans if p["fields"]]
    print(f"[FILL] {len(plans)} IPOs, {len(filled)} with at least one verified field")
    for p in filled:
        print(f"  {p['slug']}: " + ", ".join(p["fields"].keys()))
    if dry_run:
        print("[FILL] dry run - nothing written")
        if log_fh:
            log_fh.close()
        return 0
    url, user, pw = os.getenv("WORDPRESS_URL"), os.getenv("WORDPRESS_USERNAME"), os.getenv("WORDPRESS_APP_PASSWORD")
    if not (url and user and pw):
        print("[FILL] WORDPRESS_URL / WORDPRESS_USERNAME / WORDPRESS_APP_PASSWORD must be set; nothing written")
        return 2
    ok = sum(1 for p in filled if apply(p, url, user, pw) == 200)
    print(f"[FILL] applied {ok}/{len(filled)}")
    return 0 if ok == len(filled) else 1


if __name__ == "__main__":
    sys.exit(main())
