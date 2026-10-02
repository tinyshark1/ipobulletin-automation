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
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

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

LOGO_GENERIC_WORDS = {"india", "indian", "limited", "ltd", "pvt", "private", "the", "and", "company", "corporation",
                      "corp", "inc", "plc", "group"}


def fetch_company_logo(company_name: str) -> Optional[Tuple[bytes, str]]:
    """
    Official, unmodified company logo under media/logo_policy.py rules:
    1. Companies on data/logo_blocklist.json (takedowns) never get a logo.
    2. A logo already recorded in data/logo_sources.json (press kit or Commons, known licence) wins.
    3. Otherwise search Wikimedia Commons for a logo/wordmark file; it is used only when Commons
       states its licence, and the source URL + licence are then recorded.

    Returns (png_bytes, file_url) or None. Never returns a placeholder or an AI image.
    """
    from media import logo_policy as LP
    if not company_name or len(company_name.strip()) < 3:
        return None
    if LP.is_blocked(company_name):
        print(f"[AI_IMAGE] Logo for '{company_name}' is on the takedown list, skipping")
        return None

    recorded = LP.recorded_logo_bytes(company_name)
    if recorded:
        return recorded[0], recorded[1]["file_url"]

    # Strip corporate fluff and event keywords so query targets the core company name
    clean_name = re.sub(
        r"\b(ltd|limited|ipo|shares?|stock|commercial vehicle|demerger|merger|ofs|fpo|debut|listing|credit upgrade|results|q[1-4]|dividend|bonus|analysis|preview|review)\b|['’]s\b|:",
        "", company_name, flags=re.I
    ).strip()
    if not clean_name:
        return None

    query = f"{clean_name} logo"
    q = urllib.parse.quote_plus(query)
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={q}&gsrnamespace=6&gsrlimit=10&prop=imageinfo"
        "&iiprop=url|mime|size|extmetadata&iiextmetadatafilter=LicenseShortName&format=json"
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

    # Every distinctive word of the name must be in the file name ("Airtel Money" never gets the plain
    # "Airtel" logo, "Inox Air Products" never a different "Inox" company's logo).
    name_tokens = [t.lower() for t in re.findall(r"[a-zA-Z]{3,}", clean_name) if t.lower() not in LOGO_GENERIC_WORDS]
    if not name_tokens:
        return None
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
        # Reject tiny icons/favicons.
        if width and width < 120:
            continue
        token_hits = sum(1 for t in name_tokens if t in title)
        if token_hits < len(name_tokens):
            continue
        license_name = ((imageinfo.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "")
        if not LP.license_is_known(license_name):
            continue          # licence unknown: never use it
        source_page = imageinfo.get("descriptionurl") or img_url
        if LP.is_blocked(company_name, source_page) or LP.is_blocked(company_name, img_url):
            continue
        candidates.append((token_hits, width * height, img_url, source_page, license_name))

    if not candidates:
        return None

    # Best match: most name-token hits, then largest resolution.
    candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
    _, _, best_url, source_page, license_name = candidates[0]

    logo_bytes = LP.download(best_url)
    if not logo_bytes:
        return None
    LP.record_logo_source(company_name, "wikimedia_commons", source_page, best_url, license_name)
    return logo_bytes, best_url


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
# Topic Detection & Brand Card Typography Engine
# ==============================================================================

def detect_topic_identity(title: str, company_name: str, sector: str) -> Tuple[str, str, str, Tuple[int, int, int]]:
    """
    Extracts the core financial entity or topic, category pill, analytical subtitle,
    and sector accent color (RGB) for clean institutional card rendering.
    """
    t_lower = title.lower()

    # 1. Mutual Funds & Wealth Strategy
    if any(k in t_lower for k in ["mutual fund", "amc", "sip", "nav", "portfolio allocation", "etf", "wealth management"]):
        return ("MUTUAL FUNDS", "MARKET ANALYSIS", "RESEARCH & ASSET ALLOCATION", (16, 185, 129))

    # 2. Global Markets, Currencies & Forex
    if any(k in t_lower for k in ["japanese stocks", "nikkei", "wall street", "dow jones", "nasdaq", "yen", "dollar", "fed rate", "global market"]):
        return ("GLOBAL MARKETS", "MACRO ANALYSIS", "CURRENCY & MONETARY POLICY", (56, 189, 248))

    # 3. Dalal Street & Major Indices
    if any(k in t_lower for k in ["nifty", "sensex", "bank nifty", "dalal street", "gift nifty", "closing bell", "market today"]):
        return ("DALAL STREET", "INDIAN INDICES", "BENCHMARKS & INSTITUTIONAL FLOWS", (14, 165, 233))

    # 4. Commodities, Bullion & Energy
    if any(k in t_lower for k in ["gold", "silver", "crude oil", "brent", "commodity", "bullion"]):
        return ("COMMODITIES", "COMMODITY WATCH", "CRUDE & PRECIOUS METALS", (234, 179, 8))

    # 5. Corporate Entity / IPO Wordmark
    c_clean = company_name.strip()
    if not c_clean or len(c_clean) < 3 or c_clean.lower() in ["stock market", "ipo news", "market analysis", "buzzing stocks"]:
        c_clean = title.split(":")[0].strip()
        c_clean = re.sub(
            r"\b(ipo|ofs|fpo|ltd|limited|shares?|stock|review|preview|analysis|update|demerger|merger|debut)\b",
            "", c_clean, flags=re.I
        ).strip()

    is_sme = "sme" in t_lower or "emerge" in t_lower
    is_ipo = "ipo" in t_lower or "ofs" in t_lower or "issue" in t_lower
    pill = "SME PLATFORM" if is_sme else ("MAINBOARD IPO" if is_ipo else "EQUITY RESEARCH")
    sub = "VALUATIONS & FINANCIAL METRICS" if is_ipo else "BALANCE SHEET & PERFORMANCE"
    accent = (244, 63, 94) if is_sme else ((245, 158, 11) if is_ipo else (99, 102, 241))
    return (c_clean.upper()[:26], pill, sub, accent)


# ==============================================================================
# Compositing: Brand Identity Card (Logo / Wordmark) over Atmospheric Backdrop
# ==============================================================================

def compose_identity_card(
    title: str,
    company_name: str,
    sector: str,
    logo_bytes: Optional[bytes] = None,
    backdrop_bytes: Optional[bytes] = None,
    sentiment: str = "NEUTRAL",
    layout_out: Optional[dict] = None,
) -> bytes:
    """
    Renders a finished, high-contrast institutional Brand Identity Card
    (Groww/Moneycontrol standard). Places either the official company logo
    or a sharp typography wordmark on a crisp rounded white card with drop shadow
    over a blurred, darkened financial backdrop.
    """
    main_title, pill_text, sub_text, accent_color = detect_topic_identity(title, company_name, sector)

    # 1. Base Dark Luxury Gradient or Blurred AI Backdrop
    if backdrop_bytes:
        try:
            im = Image.open(io.BytesIO(backdrop_bytes)).convert("RGB")
            im = ImageOps.fit(im, (TARGET_W, TARGET_H), Image.LANCZOS)
            im = im.filter(ImageFilter.GaussianBlur(radius=8))
            im = ImageEnhance.Brightness(im).enhance(0.40)
            im = ImageEnhance.Contrast(im).enhance(1.10)
        except Exception:
            im = Image.new("RGB", (TARGET_W, TARGET_H), (10, 15, 29))
    else:
        im = Image.new("RGB", (TARGET_W, TARGET_H), (10, 15, 29))

    # Add subtle radial depth glow
    draw = ImageDraw.Draw(im)
    center_x, center_y = TARGET_W // 2, TARGET_H // 2
    for r in range(450, 0, -5):
        alpha = int(24 * (1 - r / 450))
        glow_color = (int(accent_color[0] * 0.12), int(accent_color[1] * 0.20), int(accent_color[2] * 0.30))
        draw.ellipse([center_x - r * 1.6, center_y - r, center_x + r * 1.6, center_y + r], fill=glow_color)

    # 2. Rounded White Card
    card_w = 660
    card_h = 300
    card_x = (TARGET_W - card_w) // 2
    card_y = (TARGET_H - card_h) // 2 - 10

    # Card Soft Shadow
    shadow = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    for i in range(14, 0, -1):
        salpha = int(14 * (1 - i / 14))
        sdraw.rounded_rectangle([card_x - i * 2, card_y - i + 12, card_x + card_w + i * 2, card_y + card_h + i * 2 + 12], radius=26, fill=(0, 0, 0, salpha))
    im = Image.alpha_composite(im.convert("RGBA"), shadow).convert("RGB")

    card = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 252))
    card_mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(card_mask).rounded_rectangle([0, 0, card_w, card_h], radius=24, fill=255)
    card.putalpha(card_mask)

    cdraw = ImageDraw.Draw(card)
    # Accent top border on card
    cdraw.rounded_rectangle([0, 0, card_w, 6], radius=3, fill=accent_color + (255,))

    # Fonts
    from media.featured_image import ASSETS_DIR
    fonts_dir = ASSETS_DIR / "fonts"
    def _font(size: int, bold: bool = True):
        cands = (
            [fonts_dir / "segoeuib.ttf", fonts_dir / "arialbd.ttf", Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")]
            if bold else
            [fonts_dir / "segoeui.ttf", fonts_dir / "arial.ttf", Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/arial.ttf")]
        )
        for p in cands:
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size)
                except Exception:
                    pass
        return ImageFont.load_default()

    font_main = _font(38, bold=True)
    font_sub = _font(17, bold=False)
    font_pill = _font(14, bold=True)

    # The typographic card is always the main element. An official logo, when present, is added
    # unmodified (uniform scale only) at identification size in the card's top-left corner.
    logo_card_box = None
    if logo_bytes:
        try:
            from media.logo_policy import scale_logo
            logo_img = scale_logo(Image.open(io.BytesIO(logo_bytes)).convert("RGBA"), TARGET_W, TARGET_H,
                                  max_w_frac=150 / TARGET_W, max_h_frac=40 / TARGET_H)
            lx, ly = 22, 12
            card.alpha_composite(logo_img, (lx, ly))
            logo_card_box = (lx, ly, lx + logo_img.width, ly + logo_img.height)
        except Exception as e:
            print(f"[AI_IMAGE] Failed placing logo on card: {e}")
            logo_card_box = None

    # Category Pill
    pill_w = len(pill_text) * 11 + 36
    px1 = (card_w - pill_w) // 2
    cdraw.rounded_rectangle([px1, 44, px1 + pill_w, 76], radius=16, fill=(241, 245, 249, 255))
    cdraw.text((card_w // 2, 60), pill_text, fill=(71, 85, 105), font=font_pill, anchor="mm")

    # Main Title (auto-scale if long)
    if len(main_title) > 18:
        font_main = _font(30, bold=True)
    cdraw.text((card_w // 2, 148), main_title, fill=(15, 23, 42), font=font_main, anchor="mm")

    # Subtitle rule & text
    cdraw.line([(card_w // 2 - 50, 206), (card_w // 2 + 50, 206)], fill=accent_color + (255,), width=3)
    cdraw.text((card_w // 2, 238), sub_text, fill=(100, 116, 139), font=font_sub, anchor="mm")

    # Composite card onto canvas
    im_rgba = im.convert("RGBA")
    im_rgba.alpha_composite(card, (card_x, card_y))

    # Top Brand Stripe
    idraw = ImageDraw.Draw(im_rgba)
    idraw.rectangle([0, 0, TARGET_W, 6], fill=accent_color + (255,))

    final_rgb = im_rgba.convert("RGB")
    logo_boxes = []
    if logo_card_box:
        logo_boxes.append((card_x + logo_card_box[0], card_y + logo_card_box[1],
                           card_x + logo_card_box[2], card_y + logo_card_box[3]))
    embed_xmp = None
    try:
        from media.branding import apply_branding
        from media.scene_image_engine import embed_xmp
        final_rgb, layout = apply_branding(final_rgb, ai_label="AI-generated illustration", logo_boxes=logo_boxes)
        layout["logo"] = logo_boxes[0] if logo_boxes else None
        if layout_out is not None:
            layout_out.update(layout)
    except Exception as e:
        print(f"[AI_IMAGE] Branding failed: {e}")

    buf = io.BytesIO()
    final_rgb.save(buf, format="JPEG", quality=92, optimize=True)
    out_bytes = buf.getvalue()
    if embed_xmp:
        out_bytes = embed_xmp(out_bytes, f"IPO Bulletin AI Editorial illustration - {title[:120]}")
    return out_bytes


# Backward compatibility alias
compose_logo_over_backdrop = compose_identity_card


# ==============================================================================
# Main entry point — returns complete finished identity asset
# ==============================================================================

def get_ai_generated_asset(
    company_name: str,
    title: str,
    sector: str,
    sentiment: str = "NEUTRAL",
) -> Tuple[Optional[bytes], str, Optional[str]]:
    """
    Returns (image_bytes, description, source_url_or_label).
    Always delivers a complete, finished Brand Identity Card (Logo or Wordmark)
    over an atmospheric fintech backdrop.
    """
    logo_result = fetch_company_logo(company_name)
    backdrop_bytes, backdrop_source = generate_ai_atmospheric_backdrop(sector, sentiment)

    logo_bytes = logo_result[0] if logo_result else None
    logo_url = logo_result[1] if logo_result else None

    try:
        composed = compose_identity_card(
            title=title,
            company_name=company_name,
            sector=sector,
            logo_bytes=logo_bytes,
            backdrop_bytes=backdrop_bytes,
            sentiment=sentiment,
        )
        if logo_bytes:
            desc = f"Logo: {company_name} (official logo, source recorded in data/logo_sources.json) on AI backdrop"
        else:
            desc = f"Brand Identity Card: {title[:40]} ({backdrop_source})"
        return composed, desc, logo_url
    except Exception as e:
        print(f"[AI_IMAGE] Identity card rendering failed: {e}")
        if backdrop_bytes:
            return backdrop_bytes, f"AI-generated backdrop ({backdrop_source})", None
        return None, "", None

