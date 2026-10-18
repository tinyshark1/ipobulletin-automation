"""
Decides which hub terms (ipob_ipo / ipob_stock / ipob_index, from the ipob-hubs plugin) a post belongs to.

    resolve_terms(title, content="", company=None) -> {
        "ipo":     {"name", "slug", "isin", "nse_symbol", "board", "confidence"} | None,
        "stock":   {"name", "slug", "isin", "nse_symbol", "bse_code", "confidence"} | None,
        "indices": [{"name", "slug"}],
        "confidence": float (0..1, of the weakest term assigned; 1.0 when only indices),
        "review": reason str | None,      # set when a company was seen but nothing was assigned
    }

Rules
* Company from research.verifier.extract_entity_name (regex + spaCy fallback), matched against
  data/entity_map.json (ISIN-keyed; NSE/BSE lists + exchange IPO feed).
* An IPO term is created only when the headline is clearly about an IPO (IPO, DRHP/RHP, GMP, ...), or a
  listing headline for a company the map knows as a recent IPO. Nothing is invented otherwise:
  an unknown company in a non-IPO headline is returned with `review` set (logged for a human).
* A stock term is assigned only for a company found in the map with an NSE symbol.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
MAP_FILE = ROOT / "data" / "entity_map.json"

IPO_WORDS = re.compile(
    r"\b(ipo|ipos|drhp|rhp|red herring|draft papers|grey market premium|gmp|anchor (?:book|investors?)|"
    r"price band|ipo allotment|allotment status|subscribed \d|subscription status)\b", re.I)
LISTING_WORDS = re.compile(r"\b(lists?|listing|listed|debut\w*)\b", re.I)
STOCK_WORDS = re.compile(r"\b(shares?|stocks?|listing|lists?|listed|debut\w*|results|q[1-4]|order|dividend)\b", re.I)
SME_WORDS = re.compile(r"\b(sme|nse emerge|bse sme)\b", re.I)
NAME_NOISE = re.compile(r"\b(limited|ltd|pvt|private|the|ipo|sme)\b\.?", re.I)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", NAME_NOISE.sub(" ", (s or "").lower())).strip()


def hub_slug(name: str) -> str:
    """Canonical IPO hub slug base, so spelling variants share one hub: "German Green Steel and Power" and
    "German Green Steel & Power" -> german-green-steel-power; "S.K. Offset" / "S K Offset" -> sk-offset;
    "Liqvd Digital India" -> liqvd-digital (a trailing "India" is dropped unless it is "... of India")."""
    words = re.findall(r"[a-z0-9]+", (name or "").lower().replace("&", " "))
    words = [w for w in words if w != "and"]
    if len(words) > 1 and words[-1] == "india" and words[-2] != "of":
        words = words[:-1]
    out: List[str] = []
    prev_single = False
    for w in words:                                   # join runs of single letters: s k offset -> sk offset
        if len(w) == 1 and prev_single and out:
            out[-1] += w
        else:
            out.append(w)
        prev_single = len(w) == 1
    return "-".join(out)


def clean_company(s: str) -> str:
    s = re.sub(r"\b(limited|ltd|pvt|private)\b\.?", "", s or "", flags=re.I)
    return re.sub(r"\s+", " ", s).strip(" ,.-&")


@lru_cache(maxsize=1)
def load_map(path: str = str(MAP_FILE)) -> Dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        data = {"stocks": {}, "indices": []}
    by_name: Dict[str, Dict] = {}
    by_symbol: Dict[str, Dict] = {}
    for key, rec in data.get("stocks", {}).items():
        rec = dict(rec, key=key)
        if rec.get("name"):
            by_name.setdefault(norm(rec["name"]), rec)
        if rec.get("nse_symbol"):
            by_symbol[rec["nse_symbol"].upper()] = rec
    return {"by_name": by_name, "by_symbol": by_symbol, "indices": data.get("indices", [])}


def match_company(company: str, emap: Dict) -> Optional[Dict]:
    """(record, confidence) for a company name: exact name, symbol, then a long-enough prefix match."""
    if not company:
        return None
    n = norm(company)
    if not n:
        return None
    if n in emap["by_name"]:
        return dict(emap["by_name"][n], confidence=0.95)
    for sym in (company.strip().upper(), n.upper().replace(" ", "")):
        if sym in emap["by_symbol"]:
            return dict(emap["by_symbol"][sym], confidence=0.9)
    if len(n) >= 6 and len(n.split()) >= 1:
        cands = [rec for name, rec in emap["by_name"].items()
                 if name.startswith(n + " ") or n.startswith(name + " ")]
        if len(cands) == 1:                                   # unambiguous only
            return dict(cands[0], confidence=0.8)
    return None


def match_indices(title: str, emap: Dict) -> List[Dict]:
    low, found = f" {(title or '').lower()} ", []
    aliases = sorted(((a, ix) for ix in emap["indices"] for a in ix.get("aliases", [])), key=lambda t: -len(t[0]))
    for alias, ix in aliases:
        m = re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", low)
        if m:
            low = low[:m.start()] + " " * (m.end() - m.start()) + low[m.end():]   # consume: "bank nifty" != "nifty"
            if ix["slug"] not in {f["slug"] for f in found}:
                found.append({"name": ix["name"], "slug": ix["slug"]})
    return found


# Words that show a "company" string from a headline is really a phrase ("OpenAI funding round",
# "China robot IPOs face scrutiny", "A, B IPOs"), so no IPO hub is created for it without a map match.
NOT_A_NAME = re.compile(
    r"\b(ipos|funding|round|valuation|target|face|faces|scrutiny|plans?|eyes|files|filing|sets|gets|raises?|"
    r"why|how|what|top|best|upcoming|week|today|market|markets|sector|stocks?|shares?|news|update|wrap|"
    r"ipo|report|reports|large|below|above|big|small|mega|can|will|should|is|are|backed|shelves|pulls|pre|lock|"
    r"quota|quotas|employee|employees|reservation|reservations|rules?|guides?|explained|explanation|benefits?|"
    r"eligibility|process|hni|snii|bnii|retail|qib|discount|discounts|allotment|application|investor|investors|"
    r"january|february|march|april|may|june|july|august|september|october|november|december)\b|[$₹%\d]", re.I)
LEADING_QUESTION = re.compile(r"^(?:can|will|should|is|are|does|did|why|how|what)\s+", re.I)


def plausible_name(name: str) -> bool:
    """A headline-derived company name we may create a hub for: 1-6 capitalised words, no phrase words."""
    words = (name or "").split()
    if not 1 <= len(words) <= 6 or NOT_A_NAME.search(name or "") or "," in name:
        return False
    return all(w[0].isupper() or not w[0].isalpha() or w.lower() in ("and", "of", "&") for w in words)


def resolve_terms(title: str, content: str = "", company: Optional[str] = None, emap: Optional[Dict] = None, category: Optional[str] = None) -> Dict:
    emap = emap or load_map()
    out: Dict = {"ipo": None, "stock": None, "indices": match_indices(title, emap), "confidence": 1.0, "review": None}
    if company is None:
        try:
            from research.verifier import extract_entity_name
            company = extract_entity_name(title)
        except Exception:
            company = ""
    try:
        from media.product_hint import is_company
        is_co = is_company(company or "")
    except Exception:
        is_co = bool(company)
    if not is_co:
        return out

    company = LEADING_QUESTION.sub("", company or "").strip()
    rec = match_company(company, emap)
    ipo_story = bool(IPO_WORDS.search(title or ""))
    listing_of_recent_ipo = bool(rec and rec.get("ipo") and LISTING_WORDS.search(title or ""))
    confs = []

    # Category guard: educational guides and explainers must never create an ipob_ipo hub term
    is_guide = bool(category and any(g in str(category).lower() for g in ("ipo-guide", "guide", "education", "knowledge")))
    if not is_guide and re.search(r"\b(guide|explained|rules|quota|reservation|eligibility|process)\b", title or "", re.I):
        if not (rec and rec.get("ipo")):
            is_guide = True

    if is_guide:
        ipo_story = listing_of_recent_ipo = False

    if (ipo_story or listing_of_recent_ipo) and not rec and not plausible_name(clean_company(company)):
        out["review"] = f"IPO headline but '{company}' does not look like a single company name"
        ipo_story = listing_of_recent_ipo = False
    if ipo_story or listing_of_recent_ipo:
        name = clean_company(rec["name"] if rec else company)
        board = (rec or {}).get("board") or ("sme" if SME_WORDS.search(title or "") else "")
        conf = (rec or {}).get("confidence", 0.0) and min(1.0, rec["confidence"] + 0.04)
        conf = conf or (0.75 if ipo_story and re.search(r"\bipo\b", title or "", re.I) else 0.6)
        out["ipo"] = {"name": f"{name} IPO", "slug": f"{hub_slug(name)}-ipo", "isin": (rec or {}).get("isin", ""),
                      "nse_symbol": (rec or {}).get("nse_symbol", ""), "board": board, "confidence": round(conf, 2)}
        confs.append(conf)

    if rec and rec.get("nse_symbol") and (not rec.get("ipo") or STOCK_WORDS.search(title or "")) and \
            not (ipo_story and not LISTING_WORDS.search(title or "")):
        out["stock"] = {"name": clean_company(rec["name"]), "slug": rec["nse_symbol"].lower(),
                        "isin": rec.get("isin", ""), "nse_symbol": rec["nse_symbol"],
                        "bse_code": rec.get("bse_code", ""), "confidence": rec["confidence"]}
        confs.append(rec["confidence"])

    if out["ipo"] and out["stock"]:
        out["ipo"]["linked_stock_term"] = out["stock"]["slug"]
    if confs:
        out["confidence"] = round(min(confs), 2)
    elif not out["indices"] and not out["review"]:
        out["review"] = f"company '{company}' not in entity map and headline is not about an IPO"
    return out
