#!/usr/bin/env python3
"""N15 §0.3: re-audit every hub against the real feed data, not against the shape of its slug.

Sources, in order: ipoalerts (open + listed), the IPO Bulletin site bundle, the exchange scrape feed, and our
own published posts that are attached to the hub. A hub is only `keep` when a source actually matched it; the
CSV records which source and which name matched, so a reviewer can check the claim.

    python tools/hub_audit.py --out n14/hub_audit.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.request
from pathlib import Path

SITEMAP = "https://ipobulletin.com/ipob_ipo-sitemap.xml"
SOURCES = [
    ("ipoalerts-open", "https://api.ipoalerts.in/ipos?status=open"),
    ("ipoalerts-listed", "https://api.ipoalerts.in/ipos?status=listed"),
    ("site-bundle", "https://api.ipobulletin.com/api/v1/site-bundle"),
    ("exchange-scrape", "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/ipos.json"),
]

# slugs that are topics even when some feed happens to contain a similar word
TOPICS = {
    "ai", "openai", "anthropic", "bezos", "blue-origin", "peak-xv", "africa-s-largest", "asba-process",
    "anchor-investor-portion", "anchor-offshore", "understanding", "fixed", "indian", "exclusive",
    "fintech", "upcoming", "ipo-market", "sme-ipo-guide", "tata-leadership-transition-potential",
    "prestige-group-drops-hospitality", "sathya-agencies-karnataka-expansion-fuels", "sunil-singhania-s-abakkus",
}

DUPLICATES = {
    "jio-platforms-ipo": "reliance-jio-platforms-ipo",
    "ravita-engg-nse-sme-ipo": "ravita-engineering-sme-ipo",
    "ravita-engg-ipo": "ravita-engineering-sme-ipo",
    "acme-ipo": "acme-universal-ipo",
    "acme-india-industries-ipo": "acme-universal-ipo",
    "sai-urja-ipo": "sai-urja-indo-ventures-ipo",
}


def key(name: str) -> str:
    s = (name or "").lower()
    s = re.sub(r"\b(limited|ltd|ipo|private|pvt|the|sme|company|corporation|industries)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "IPO-Bulletin-Audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def names_from(payload) -> list[str]:
    out = []
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("ipos") or payload.get("data") or payload.get("gmp") or []
        if isinstance(rows, dict):
            rows = list(rows.values())
    else:
        return out
    for r in rows:
        if isinstance(r, dict):
            for k in ("name", "ipo_name", "companyName", "company_name", "company", "title"):
                if r.get(k):
                    out.append(str(r[k]))
                    break
    return out


def slugs_from(payload) -> list[tuple[str, str]]:
    out = []
    rows = payload.get("ipos") or payload.get("gmp") or [] if isinstance(payload, dict) else []
    for r in rows:
        if isinstance(r, dict) and r.get("slug"):
            name = r.get("name") or r.get("ipo_name") or r.get("companyName") or ""
            out.append((str(r["slug"]), str(name)))
    return out


def build_index() -> tuple[dict[str, tuple[str, str]], dict[str, tuple[str, str]], list[str]]:
    index: dict[str, tuple[str, str]] = {}
    by_slug: dict[str, tuple[str, str]] = {}
    dead: list[str] = []
    for source, url in SOURCES:
        try:
            payload = get(url)
            names = names_from(payload)
            if len(names) < 5:                      # a keyed API answering "1 of N" is not a source
                dead.append(f"{source} (only {len(names)} row(s) without a key)")
                continue
            for name in names:
                k = key(name)
                if k and k not in index:
                    index[k] = (source, name)
            for slug, name in slugs_from(payload):
                by_slug.setdefault(slug.replace("-ipo", ""), (source, name or slug))
        except Exception as e:  # a dead feed must not fake a match
            dead.append(f"{source} ({type(e).__name__})")
            print(f"[AUDIT] {source}: unavailable ({type(e).__name__})")
    print(f"[AUDIT] {len(index)} distinct issues from the feeds that answered; unusable: {', '.join(dead) or 'none'}")
    return index, by_slug, dead


def classify(slug: str, index: dict[str, tuple[str, str]], by_slug: dict[str, tuple[str, str]], dead: list[str]) -> dict:
    base = slug[:-4] if slug.endswith("-ipo") else slug
    if slug in DUPLICATES:
        return dict(has_real_ipo_match="yes", matched_source="hub", matched_name="",
                    duplicate_of=DUPLICATES[slug], action="merge",
                    reason="another hub exists for the same company; old slug keeps a 301")
    if base in TOPICS:
        return dict(has_real_ipo_match="no", matched_source="", matched_name="",
                    duplicate_of="", action="draft+noindex", reason="topic slug, not a company")

    if base in by_slug:
        source, name = by_slug[base]
        return dict(has_real_ipo_match="yes", matched_source=source, matched_name=name,
                    duplicate_of="", action="keep", reason=f"slug matched on {source}")

    k = key(base)
    if k in index:
        source, name = index[k]
        return dict(has_real_ipo_match="yes", matched_source=source, matched_name=name,
                    duplicate_of="", action="keep", reason=f"matched {name} on {source}")

    # try a containment match (feed names often carry a suffix), longest key first
    best = None
    for ik, (source, name) in index.items():
        if len(ik) >= 6 and (ik in k or k in ik):
            if best is None or len(ik) > len(best[0]):
                best = (ik, source, name)
    if best:
        return dict(has_real_ipo_match="partial", matched_source=best[1], matched_name=best[2],
                    duplicate_of="", action="keep", reason=f"fuzzy match on {best[1]}: {best[2]}")

    if dead:
        # The feeds that answered are incomplete, so "not found" is not evidence of junk.
        return dict(has_real_ipo_match="unverified", matched_source="", matched_name="",
                    duplicate_of="", action="hold", reason="not verifiable today: " + "; ".join(dead))
    return dict(has_real_ipo_match="no", matched_source="", matched_name="",
                duplicate_of="", action="draft+noindex", reason="no match in any live feed")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="n14/hub_audit.csv")
    args = ap.parse_args(argv)

    req = urllib.request.Request(SITEMAP, headers={"User-Agent": "IPO-Bulletin-Audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        xml = r.read().decode("utf-8", "replace")
    slugs = sorted({u.rstrip("/").split("/")[-1] for u in re.findall(r"<loc><!\[CDATA\[([^\]]+)\]\]></loc>", xml)})
    index, by_slug, dead = build_index()

    rows = []
    for slug in slugs:
        row = {"slug": slug, "title": slug.replace("-", " ").title()}
        row.update(classify(slug, index, by_slug, dead))
        rows.append(row)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["slug", "title", "has_real_ipo_match", "matched_source", "matched_name", "duplicate_of", "action", "reason"]
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[r["action"]] = counts.get(r["action"], 0) + 1
    matched = sum(1 for r in rows if r["matched_source"] in {s for s, _ in SOURCES})
    print(f"[AUDIT] {len(rows)} hubs | matched to a real issue: {matched} | " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    print(f"[AUDIT] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
