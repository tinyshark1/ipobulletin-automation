"""
IPOBulletin.com — AI-Generated & Logo-Composited Financial Media Engine
Priority 3 Implementation (Visual Production & Creative Systems Architect: Claude)
==============================================================================
Why this file exists:
`media/featured_image.py`'s docstring has claimed "Sourcing hierarchy: Generative
AI -> CC0 -> CC BY" since before I joined, but no generative-AI step was ever
wired in — Priority A is a blind Wikimedia Commons keyword search, which is the
direct cause of a real, screenshotted bug: a wealth-management company's article
(Motilal Oswal) got a photo of a telecom tower, and a completely unrelated SME
IPO (Jindal Supreme) got the *exact same* telecom tower photo. Keyword search
against a 100M-file open photo library has no way to know it's wrong.

This module adds the two tiers that were missing, in priority order, and is
designed to slot in *before* the existing `search_internet_image()` call in
`generate_financial_media_asset()`:

  1. REAL COMPANY LOGO — sourced from Wikimedia Commons (existing, trusted
     infrastructure), filtered specifically for logo/wordmark files rather
     than editorial photos. A logo can never be sector-mismatched: it's either
     the right company's mark or it doesn't render at all.
  2. AI-GENERATED ATMOSPHERIC BACKDROP — Pollinations.ai (free, no key) ->
     Gemini image model (uses the GEMINI_API_KEY already in .env) as a
     background when no logo is found, or a texture behind one when it is.

RULE 1 STAYS IN FORCE: this module never asks a generative model to depict a
specific fact — no fabricated charts, no invented logos/wordmarks, no on-image
text, no attempt to render "what Company X's office looks like" (the model
doesn't know and will hallucinate something generic and wrong, same failure
mode as the photo search this replaces). Every prompt here is for mood, color,
and abstract financial atmosphere only — texture, not testimony.

Both new network calls degrade to `None` on any failure. Nothing in this file
fabricates an image; a tier that can't produce something real is skipped, same
contract as the rest of the engine.
"""

import io
import json
import os
import re
import urllib.parse
import urllib.request
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps

from media.featured_image import SECTOR_MAP, USER_AGENT

# ==============================================================================
# Configuration — every provider is optional; missing config = tier skipped.
# ==============================================================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
# Override via env if Google renames/retires a model without warning — image-gen
# model IDs have moved fast (2.5 -> 3.1 in the last cycle). Verify this against
# whatever `google-genai` version is actually pinned in requirements.txt before
# trusting it in production; I could not execute-test this call from my sandbox
# (generativelanguage.googleapis.com is outside my network allowlist).
GEMINI_IMAGE_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")

POLLINATIONS_TIMEOUT = 20
GEMINI_TIMEOUT = 25
WIKI_TIMEOUT = 10

TARGET_W, TARGET_H = 1200, 675


# ==============================================================================
# Tier 1: Real company logo (Wikimedia Commons, logo/wordmark filtered)
# ==============================================================================

def fetch_company_logo(company_name: str) -> Optional[Tuple[bytes, str]]:
    """
    Looks up a real, verifiable logo for `company_name` on Wikimedia Commons —
    the same trusted source `search_internet_image()` already uses, just with
    a query scoped to actual logo/wordmark files instead of editorial photos.

    Returns (png_bytes, source_url) or None. Never returns a placeholder —
    if nothing that looks like a real logo turns up, the caller falls through
    to the AI-backdrop tier.
    """
    if not company_name or len(company_name.strip()) < 3:
        return None

    # Strip corporate fluff and event keywords so query targets the core company name
    clean_name = re.sub(
        r"\b(ltd|limited|ipo|shares?|stock|commercial vehicle|demerger|merger|ofs|fpo|debut|listing|credit upgrade|results|q[1-4]|dividend|bonus|analysis|preview)\b",
        "", company_name, flags=re.I
    ).strip()
    if not clean_name:
        return None

    query = f"{clean_name} logo"
    q = urllib.parse.quote_plus(query)
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={q}&gsrnamespace=6&gsrlimit=10&prop=imageinfo"
        "&iiprop=url|mime|size&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(req, timeout=WIKI_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[AI_IMAGE] Logo search failed for '{company_name}': {e}")
        return None

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None

    name_tokens = [t.lower() for t in re.findall(r"[a-zA-Z]{3,}", clean_name)]
    candidates = []
    for page in pages.values():
        title = page.get("title", "").lower()
        imageinfo = page.get("imageinfo", [{}])[0]
        mime = imageinfo.get("mime", "")
        img_url = imageinfo.get("url", "")
        width = imageinfo.get("width", 0) or 0
        height = imageinfo.get("height", 0) or 0
        if not img_url:
            continue
        # Logos are PNG/SVG with "logo" in the filename, not JPEG photos.
        is_logo_like = "logo" in title and mime in ("image/png", "image/svg+xml", "image/webp")
        if not is_logo_like:
            continue
        # SVG needs rasterization we don't want to depend on here — PNG only.
        if mime == "image/svg+xml":
            continue
        # Reject tiny icons/favicons that would look bad at 1200x675.
        if width and width < 120:
            continue
        token_hits = sum(1 for t in name_tokens if t in title)
        if token_hits == 0:
            continue
        candidates.append((token_hits, width * height, img_url))

    if not candidates:
        return None

    # Best match: most name-token hits, then largest resolution.
    candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
    best_url = candidates[0][2]

    try:
        req = urllib.request.Request(best_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=WIKI_TIMEOUT) as resp:
            logo_bytes = resp.read()
        return logo_bytes, best_url
    except Exception as e:
        print(f"[AI_IMAGE] Logo fetch failed for '{company_name}' ({best_url}): {e}")
        return None


# ==============================================================================
# Tier 2: AI-generated atmospheric backdrop (abstract, never literal)
# ==============================================================================

# Mood/texture vocabulary per sector, layered onto every prompt. Deliberately
# abstract — no buildings-that-might-be-wrong, no invented signage, no people.
_SECTOR_MOOD = {
    "banking": "flowing abstract light trails, deep blue and emerald gradients, glass and steel reflections",
    "exchanges": "abstract data-light streams, navy and cyan gradient, glowing trading-floor bokeh, no readable text",
    "it_tech": "abstract circuit-like light patterns, cool blue gradient, soft glowing nodes",
    "telecom": "abstract signal-wave light trails, cyan gradient, soft radial glow",
    "pharma": "abstract molecular light patterns, violet and white gradient, soft clinical glow",
    "healthcare_services": "abstract soft light patterns, violet and white gradient, calm clinical mood",
    "automotive": "abstract motion-blur light streaks, cyan and steel gradient, kinetic energy",
    "power_steel": "abstract molten light gradient, amber and charcoal, industrial energy",
    "infrastructure": "abstract geometric structural light patterns, amber and slate gradient",
    "railways": "abstract motion-line light trails, deep red-orange gradient, forward momentum",
    "education": "abstract warm light gradient, gold and cream, optimistic soft glow",
    "food_agri": "abstract organic light gradient, warm orange and green, natural texture",
    "logistics": "abstract directional light-path gradient, slate blue-gray, network motion",
    "textile": "abstract woven light-pattern gradient, violet and magenta",
    "defence": "abstract geometric light gradient, deep red and charcoal, precision mood",
    "chemicals": "abstract flowing gradient, amber and teal, refined industrial texture",
    "mining_metals": "abstract mineral-toned gradient, bronze and charcoal, deep texture",
    "sports_leisure": "abstract dynamic light-burst gradient, warm gold, energetic mood",
    "electronics_retail": "abstract warm gradient, orange and slate, retail energy",
    "general_retail": "abstract warm gradient, orange and slate, retail energy",
    "furniture_rental": "abstract warm interior-light gradient, amber and cream, cozy texture",
}

_SENTIMENT_MOOD = {
    "POSITIVE": "bright, upward, optimistic light direction, warm highlights",
    "NEGATIVE": "cooler tones, downward light direction, muted restrained mood",
    "NEUTRAL": "balanced, even light, calm professional mood",
}


def build_atmosphere_prompt(sector: str, sentiment: str = "NEUTRAL") -> str:
    """
    Builds a strictly non-literal prompt: mood, color, texture — never a
    specific claim about a real place, person, chart, or piece of text.
    This is the Rule-1 boundary: an AI model can't fabricate a fact it was
    never asked to state.
    """
    mood = _SECTOR_MOOD.get(sector, _SECTOR_MOOD["exchanges"])
    tone = _SENTIMENT_MOOD.get(sentiment.upper(), _SENTIMENT_MOOD["NEUTRAL"])
    return (
        f"Abstract editorial background for Indian financial news, {mood}, {tone}, "
        "premium fintech aesthetic, dark navy base, cinematic soft-focus gradient, "
        "no text, no logos, no charts, no numbers, no readable signage, no people, "
        "no recognizable buildings or landmarks, purely abstract composition, "
        "high resolution, wide aspect ratio banner"
    )


def generate_pollinations_image(prompt: str, seed: Optional[int] = None) -> Optional[bytes]:
    """Free, no-key tier. https://image.pollinations.ai/prompt/{prompt} — a plain
    GET that returns raw image bytes. Times out and returns None rather than
    retrying forever; the caller falls through to Gemini or the existing
    procedural/curated fallbacks."""
    q = urllib.parse.quote(prompt)
    params = {"width": str(TARGET_W), "height": str(TARGET_H), "model": "flux", "enhance": "true"}
    if seed is not None:
        params["seed"] = str(seed)
    url = f"https://image.pollinations.ai/prompt/{q}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=POLLINATIONS_TIMEOUT) as resp:
            content_type = resp.headers.get("Content-Type", "")
            data = resp.read()
            if "image" not in content_type or len(data) < 2000:
                print(f"[AI_IMAGE] Pollinations returned non-image or too-small response ({content_type}, {len(data)}B)")
                return None
            return data
    except Exception as e:
        print(f"[AI_IMAGE] Pollinations generation failed: {e}")
        return None


def generate_gemini_image(prompt: str) -> Optional[bytes]:
    """
    Second tier — uses the GEMINI_API_KEY already in .env, no new credential
    needed. NOTE FOR WHOEVER TESTS THIS LOCALLY: I could not execute this call
    myself (generativelanguage.googleapis.com is outside my sandbox's network
    allowlist), so verify `GEMINI_IMAGE_MODEL` and the `google-genai` call
    signature against the SDK version actually installed before trusting this
    in production — image-gen model IDs on Gemini have changed fast (2.5 ->
    3.1 in the last cycle alone). If `client.models.generate_content(...)`
    below doesn't match the installed SDK, this should fail closed (return
    None) rather than raise into the pipeline, which is what the broad
    except below is for.
    """
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
    except ImportError:
        print("[AI_IMAGE] google-genai not installed, skipping Gemini image tier")
        return None

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_IMAGE_MODEL,
            contents=[prompt],
        )
        parts = getattr(response, "parts", None)
        if not parts and getattr(response, "candidates", None):
            parts = response.candidates[0].content.parts
        for part in parts or []:
            inline = getattr(part, "inline_data", None)
            if inline is not None and getattr(inline, "data", None):
                raw = inline.data
                # SDK versions differ on whether this is already bytes or a
                # base64 string — handle both rather than assume.
                if isinstance(raw, str):
                    import base64 as _b64
                    raw = _b64.b64decode(raw)
                return raw
        print("[AI_IMAGE] Gemini response had no inline image data")
        return None
    except Exception as e:
        print(f"[AI_IMAGE] Gemini image generation failed: {e}")
        return None


def generate_ai_atmospheric_backdrop(sector: str, sentiment: str = "NEUTRAL") -> Tuple[Optional[bytes], str]:
    """Fallback chain: Pollinations -> Gemini -> (None, so caller falls back
    to the existing curated-photo / procedural-canvas tiers). Returns
    (image_bytes_or_None, source_label)."""
    prompt = build_atmosphere_prompt(sector, sentiment)

    img = generate_pollinations_image(prompt)
    if img:
        return img, "AI_GENERATED_POLLINATIONS"

    img = generate_gemini_image(prompt)
    if img:
        return img, "AI_GENERATED_GEMINI"

    return None, "AI_GENERATION_UNAVAILABLE"


# ==============================================================================
# Compositing: logo over AI backdrop (or over the existing procedural canvas)
# ==============================================================================

def compose_logo_over_backdrop(logo_bytes: bytes, backdrop_bytes: bytes) -> bytes:
    """
    Places a real company logo, centered and legibly sized, over a blurred/
    darkened backdrop — a look closer to what Groww and Moneycontrol actually
    ship (brand mark as the dominant, unambiguous identity signal) than a
    random stock photo can ever be, because the logo is either correct or
    it's absent — there's no in-between "plausible but wrong."
    """
    backdrop = Image.open(io.BytesIO(backdrop_bytes)).convert("RGB")
    backdrop = ImageOps.fit(backdrop, (TARGET_W, TARGET_H), Image.LANCZOS)
    backdrop = backdrop.filter(ImageFilter.GaussianBlur(radius=6))
    backdrop = ImageEnhance.Brightness(backdrop).enhance(0.55)
    backdrop = ImageEnhance.Contrast(backdrop).enhance(1.05)

    # Soft dark scrim so the logo reads cleanly regardless of backdrop tone.
    scrim = Image.new("RGBA", (TARGET_W, TARGET_H), (10, 14, 26, 90))
    backdrop = Image.alpha_composite(backdrop.convert("RGBA"), scrim)

    logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
    max_logo_w, max_logo_h = int(TARGET_W * 0.40), int(TARGET_H * 0.28)
    ratio = min(max_logo_w / logo.width, max_logo_h / logo.height, 3.0)
    logo = logo.resize((max(1, int(logo.width * ratio)), max(1, int(logo.height * ratio))), Image.LANCZOS)

    # White backing card behind the logo — most brand marks assume a light
    # ground and will look muddy or invisible directly on a dark photo.
    pad = 28
    card_w, card_h = logo.width + pad * 2, logo.height + pad * 2
    card = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 245))
    card_mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(card_mask).rounded_rectangle([0, 0, card_w, card_h], radius=16, fill=255)
    card.putalpha(card_mask)

    card_x = (TARGET_W - card_w) // 2
    # Upper-half positioning: center card cleanly in the 0..330 region
    # leaving the 340..630 region clear for editorial badges, datelines, and headlines
    card_y = max(28, (330 - card_h) // 2)
    backdrop.alpha_composite(card, (card_x, card_y))
    backdrop.alpha_composite(logo, (card_x + pad, card_y + pad))

    buf = io.BytesIO()
    backdrop.convert("RGB").save(buf, format="JPEG", quality=95)
    return buf.getvalue()


# ==============================================================================
# Main entry point — mirrors search_internet_image()'s return shape so it's a
# drop-in first tier in generate_financial_media_asset().
# ==============================================================================

def get_ai_generated_asset(
    company_name: str,
    title: str,
    sector: str,
    sentiment: str = "NEUTRAL",
) -> Tuple[Optional[bytes], str, Optional[str]]:
    """
    Returns (image_bytes, description, source_url_or_label) — same shape as
    `search_internet_image()` — or (None, "", None) if every tier failed,
    in which case the caller should fall through to the existing
    Wikimedia-photo-search / curated-CC0 / procedural chain unchanged.
    """
    logo_result = fetch_company_logo(company_name)
    backdrop_bytes, backdrop_source = generate_ai_atmospheric_backdrop(sector, sentiment)

    if logo_result and backdrop_bytes:
        logo_bytes, logo_url = logo_result
        try:
            composed = compose_logo_over_backdrop(logo_bytes, backdrop_bytes)
            return composed, f"Logo: {company_name} (Wikimedia Commons) on AI backdrop", logo_url
        except Exception as e:
            print(f"[AI_IMAGE] Compositing failed, falling back to backdrop only: {e}")
            return backdrop_bytes, f"AI-generated backdrop ({backdrop_source})", None

    if logo_result:
        # Logo but no AI backdrop available — composite over a flat brand-navy
        # card instead of leaving the logo un-set-off on nothing.
        logo_bytes, logo_url = logo_result
        flat = Image.new("RGB", (TARGET_W, TARGET_H), (15, 23, 42))
        buf = io.BytesIO()
        flat.save(buf, format="JPEG", quality=95)
        try:
            composed = compose_logo_over_backdrop(logo_bytes, buf.getvalue())
            return composed, f"Logo: {company_name} (Wikimedia Commons)", logo_url
        except Exception as e:
            print(f"[AI_IMAGE] Compositing failed: {e}")

    if backdrop_bytes:
        return backdrop_bytes, f"AI-generated backdrop ({backdrop_source})", None

    return None, "", None
