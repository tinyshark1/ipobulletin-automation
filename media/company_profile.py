"""
Company profile for featured images (owner rule, 9 Oct 2026): the thumbnail must show what the company makes or does
AND tell the story, so a first-time viewer gets it at a glance. #4991 "Blue Origin IPO ..." got a neutral "smartphone
showing an IPO screen" because the keyword map had no space sector and the LLM hint was dropped for naming no known
sector.

profile(company, headline, article_text, dossier) -> {
    "what_it_does": generic, name-free visual ("a reusable rocket lifting off from a launch pad at dawn"),
    "sector": short sector slug ("space_aerospace"), "story_type", "sentiment", "confidence": high|medium|low,
    "source": "cache"|"llm"|"none"}

One cheap Gemini text call over the article body + dossier (the article itself is strong evidence, so a phrase with
confidence >= medium is trusted even when the keyword map doesn't know the sector). Cached per company in
data/company_profiles.json. The phrase goes through media/product_hint.sanitize (no company, brand, person or model
names reach the image model). Cost: text budget guard + logged in the scene engine's image spend.
COMPANY_PROFILE_LLM=off disables the call.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from config import MODELS
from pathlib import Path
from typing import Callable, Dict, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "company_profiles.json"
MODEL = MODELS.get("fact_check", "gemini-3.5-flash-lite")
EST_COST = 0.0006
TRUSTED = ("high", "medium")
EMPTY = {"what_it_does": None, "sector": None, "story_type": None, "sentiment": None, "confidence": "low",
         "source": "none"}

PROMPT = (
    "Read this news article and describe a concrete, camera-ready physical scene for a news photo editor showing what the company makes or does. Reply with JSON only:\n"
    '{{"what_it_does": "8-18 lowercase words naming visible physical objects, equipment, workplaces or people in action '
    '(e.g. a telecom operations room with fibre-optic server racks and tower antennas outside, management consultants around a conference table reviewing charts on laptops, technicians inspecting red fire sprinkler valves in a workshop) — '
    'never start with \'a visual of\' or \'provides\', never write abstract service descriptions, and include no company, brand, product-model, person or place names and no numbers", '
    '"sector": "one or two lowercase words, e.g. space aerospace, semiconductors, quick commerce, jewellery, telecom, consulting", '
    '"story_type": "ipo | listing | results | gmp | merger | share move | regulation | other", '
    '"sentiment": "positive | negative | neutral", '
    '"confidence": "high if the article clearly says what the company does, medium if it is implied, low if unclear"}}'
    "\n\nCompany: {company}\nHeadline: {headline}\nDossier: {dossier}\nArticle: {body}"
)

_ECHO_PREFIX_RE = re.compile(
    r"^(?:a\s+|an\s+)?(?:(?:generic|realistic|concrete|photorealistic|camera[- ]ready)[,\s]+)*"
    r"(?:visual|scene|image|photo(?:graph)?|picture|shot|view)\s+(?:of|showing)\s+",
    re.I,
)

_ABSTRACT_SCENE_RE = re.compile(
    r"^(?:(?:provides?|facilitates?|offers?|delivers?|enables?|helps?|manages?|operates?|speciali[sz]es\s+in|engaged\s+in)\b|"
    r"digital\s+(?:communication\s+)?services\b|various\s+internet[- ]based\s+applications\b|"
    r"a\s+digital\s+platform\s+for\s+buying\b|a\s+financial\s+institution\s+that\b|"
    r"people\s+providing\s+outsourced\s+business\s+services\b|expert\s+advice\s+and\s+solutions\b)",
    re.I,
)


def _strip_prompt_echo(raw_phrase: str) -> str:
    text = (raw_phrase or "").strip().strip("\"'`").strip()
    return _ECHO_PREFIX_RE.sub("", text).strip()


def is_concrete_scene(phrase: Optional[str]) -> bool:
    """True only when phrase is a concrete visual scene, not an abstract verb/service clause or broken token fragment."""
    if not phrase or not phrase.strip():
        return False
    low = phrase.strip().lower()
    if re.search(r"(?:^|\s)-\w+", low):
        return False
    if _ECHO_PREFIX_RE.search(low):
        return False
    if _ABSTRACT_SCENE_RE.search(low):
        return False
    return True


def key(company: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (company or "").lower()).strip()


def _load(path: Path) -> Dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(data: Dict, path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"[PROFILE] cache not saved ({type(e).__name__})")


def _gemini_json(prompt: str) -> Tuple[Optional[str], int, int]:
    """One short JSON call through the same google-genai client the article generator uses."""
    from media.product_hint import _gemini_text_client
    return _gemini_text_client(prompt, MODEL, max_tokens=220, json_mode=True)


def parse(text: Optional[str], company: str) -> Dict:
    from media.product_hint import sanitize
    try:
        m = re.search(r"\{.*\}", text or "", re.S)
        raw = json.loads(m.group(0)) if m else {}
    except ValueError:
        raw = {}
    cleaned = _strip_prompt_echo(str(raw.get("what_it_does") or ""))
    phrase = sanitize(cleaned, company)
    if not is_concrete_scene(phrase):
        phrase = None
    conf = str(raw.get("confidence") or "low").lower()
    sector = re.sub(r"[^a-z]+", "_", str(raw.get("sector") or "").lower()).strip("_")[:40] or None
    return {"what_it_does": phrase, "sector": sector, "story_type": str(raw.get("story_type") or "") or None,
            "sentiment": str(raw.get("sentiment") or "") or None,
            "confidence": conf if conf in ("high", "medium", "low") and phrase else "low", "source": "llm"}


def profile(company: str, headline: str = "", article_text: str = "", dossier: Optional[Dict] = None,
            caller: Optional[Callable[[str], Tuple[Optional[str], int, int]]] = None, path: Path = None,
            spend: Optional[Callable[[str, float], None]] = None) -> Dict:
    """Cached profile, else one budget-guarded Gemini call. Never raises."""
    path = path or CACHE
    k = key(company)
    if not k:
        return dict(EMPTY)
    cache = _load(path)
    if (k in cache and is_concrete_scene(cache[k].get("what_it_does"))
            and cache[k].get("confidence") in TRUSTED):
        return {**EMPTY, **cache[k], "source": "cache"}
    if os.getenv("COMPANY_PROFILE_LLM", "on").lower() in ("off", "0", "false", "no"):
        return dict(EMPTY)
    try:
        from content.text_spend_guard import is_text_budget_available, record_text_generation_spend
        if not is_text_budget_available(EST_COST):
            print("[PROFILE] monthly text budget reached; no company profile")
            return dict(EMPTY)
    except Exception:
        record_text_generation_spend = None
    from media.product_hint import _plain
    snippets = " | ".join(str(s) for s in (dossier or {}).get("ground_truth_snippets", [])[:4])[:600]
    text, p, c = (caller or _gemini_json)(PROMPT.format(company=company, headline=headline, dossier=snippets,
                                                        body=_plain(article_text)[:2500]))
    if (p or c) and record_text_generation_spend:
        try:
            record_text_generation_spend(MODEL, p, c)
        except Exception:
            pass
    if spend:
        spend("profile", EST_COST)
    out = parse(text, company)
    print(f"[PROFILE] {company}: {out['what_it_does'] or '-'} ({out['sector'] or '?'}, {out['confidence']})")
    if out["what_it_does"] and out["confidence"] in TRUSTED:
        cache[k] = {**{x: out[x] for x in ("what_it_does", "sector", "confidence")},
                    "updated": _dt.date.today().isoformat()}
        _save(cache, path)
    return out
