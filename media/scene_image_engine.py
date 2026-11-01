"""
IPO Bulletin - Editorial Scene Image Engine
===========================================
Generates varied, realistic, *relatable* featured images for each article with
Google's Gemini image models ("Nano Banana"), instead of the same abstract
sector gradient on every post.

Why the old images all looked alike
-----------------------------------
`media/ai_image_generator.build_atmosphere_prompt()` builds one fixed prompt
per sector ("abstract gradient ... dark navy base ... no people ...") and calls
it without a seed, so every post in a sector gets near-identical art.

What this engine does differently
---------------------------------
1. Picks a SCENE that fits the story type (listing day, GMP, subscription,
   allotment, results, SME, market wrap, regulation, sector news), plus a
   SECTOR scene (pharma lab, EV charging bay, textile mill, ...).
2. Varies SETTING (Indian cities and places), SHOT, LENS, LIGHT, SEASON and
   COLOUR MOOD. The combination is seeded from the article slug (so re-runs are
   stable) and checked against a rolling history so recent combinations are not
   repeated.
3. Rejects near-duplicate images using a perceptual hash (dHash) of the last
   images, and retries once with a different combination.
4. Adds a small visible "AI-generated illustration" label and IPTC/XMP
   DigitalSourceType = trainedAlgorithmicMedia metadata (Google Images reads
   it; India's IT Amendment Rules 2026 ask for labelling of synthetic images),
   plus the IPO BULLETIN brand pill / tile and brand rights metadata (media/branding.py).
5. Owner rule (9 Oct 2026): the thumbnail shows what the company makes or does (the hero) AND tells the
   story (a small cue: exchange board / bell for IPO and listing, a chart for results, a phone ticker for GMP,
   mood and colour for rises and falls). The hero comes from media/product_hint.py when the headline names the
   industry, else from the company profile (media/company_profile.py: one cheap Gemini call over the article,
   cached per company, trusted from "medium" confidence). A Gemini vision call then scores the image against
   the hero and the cue; below the threshold it is regenerated (max 2), then the curated product scene for the
   sector is used. A company story without any evidence gets its story scene, never the neutral IPO scene
   ("story:neutral:*" stays for market-wide / regulation stories only).
5b. A composited (PIL, not AI) bottom-left label names the company and the story ("BLUE ORIGIN · IPO",
   "TCS · Q2 RESULTS"; market stories get a topic label, "NIFTY · MARKET OUTLOOK") in house fonts and colours.
6. Adds the company's official logo, unmodified, as a small top-left inset for identification, only from
   a verified source with a known licence: data/logo_sources.json, else the licence-checked Wikimedia
   Commons lookup (every distinctive word of the name must be in the file name), which records it
   (media/logo_policy.py). LOGO_LOOKUP=off disables the lookup.

Hard rules (legal and editorial)
--------------------------------
* The company name is NEVER sent to the model. Images illustrate the *theme*
  (e.g. "retail investors checking an IPO allotment"), never "Company X's
  factory", which the model cannot know and would invent.
* No identifiable real people, no logos, no brand names, no readable text or
  numbers in the generated image. The logo inset is composited afterwards and never
  sent to or altered by the model. People are anonymous (from behind, out of focus, partial frame).
* Every failure returns None so the caller falls back to the existing
  logo-card / plinth / procedural tiers. Nothing here raises into the pipeline.

Environment variables
---------------------
GEMINI_API_KEY          required (already used by the pipeline)
SCENE_IMAGES            "on" (default) / "off"
GEMINI_IMAGE_MODELS     comma list, tried in order
                        default "gemini-2.5-flash-image,gemini-3.1-flash-image" (cheapest first)
SCENE_IMAGE_SIZE        "1K" (default) or "2K"
SCENE_MAX_PER_DAY       daily cap on paid generations (default 16)
SCENE_MONTHLY_BUDGET_USD hard monthly spend cap in USD (default 20). Every paid call, including
                        retries, is counted at the model's list price and stored in data/scene_history.json.
GEMINI_IMAGE_API_KEY    optional separate key for images (wins over GEMINI_API_KEY)
GEMINI_IMAGE_VERTEX     "on" to force Vertex AI mode for the image key
SCENE_LABEL             label text (default "AI-generated illustration")
PRODUCT_HINT_LLM        "on" (default) / "off": the one Gemini text call for a product hint when the
                        keyword map finds nothing (counts against GEMINI_TEXT_MONTHLY_BUDGET_USD)
WATERMARK_TILE_OPACITY  faint diagonal "IPO BULLETIN" tile layer opacity (default 0.06, 0 disables);
                        never drawn when the image carries a company logo (see media/branding.py)
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import io
import json
import os
from config import MODELS
import random
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except Exception:  # pragma: no cover - Pillow is in requirements.txt
    Image = None  # type: ignore

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
HISTORY_FILE = DATA_DIR / "scene_history.json"

TARGET_W, TARGET_H = 1200, 675
HISTORY_KEEP = 150          # combinations / hashes remembered
AVOID_RECENT = 40           # a scene/setting pair is not reused within this many images
DHASH_MIN_DISTANCE = 8      # 64-bit dHash; <= this many differing bits = "too similar"

DEFAULT_MODELS = f"{MODELS.get('image', 'gemini-2.5-flash-image')},gemini-3.1-flash-image"
# Approximate list price per generated image in USD (1K output). Unknown models are charged
# at the highest rate so the budget cap errs on the safe side.
MODEL_COST_USD = {"gemini-2.5-flash-image": 0.039, "gemini-3.1-flash-image": 0.067}
MAX_COST_USD = 0.07

# --------------------------------------------------------------------------------------
# Scene library
# --------------------------------------------------------------------------------------
# Every scene is a *theme*, never a specific company, person or fact.
STORY_SCENES: Dict[str, List[str]] = {
    "merger": [
        "two people shaking hands across a boardroom table, seen from behind and slightly out of focus",
        "signed agreement folders and a fountain pen on a polished boardroom table, papers blank",
    ],
    "listing_day": [
        "a young investor in a small home office watching a stock chart climb on a laptop, face turned away from camera",
        "a busy brokerage trading floor at market open, rows of monitors glowing with abstract green candlesticks, traders seen from behind",
        "friends in a Mumbai cafe comparing phone screens that show a rising market graph, faces out of focus",
        "a close-up of a hand holding a smartphone showing an abstract upward price line, blurred city lights behind",
        "the stone facade of a heritage stock exchange-style building at dawn with pigeons in the foreground, no readable signage",
    ],
    "gmp": [
        "an informal street-side market conversation between two traders in a Gujarati commercial lane, faces turned away",
        "a notebook with hand-drawn arrows and a calculator on a wooden desk beside a cup of cutting chai, soft morning light",
        "a crowded old-city trading lane with shop shutters half open, early morning, candid documentary feel",
        "a close-up of hands tapping numbers into a calculator next to a smartphone with an abstract price ticker",
    ],
    "subscription": [
        "a long queue of people outside a bank branch counter, seen from behind, documentary style",
        "a family at a dining table filling in an investment form on a tablet, faces out of frame",
        "an overhead view of many smartphones on a table, each screen showing an abstract progress bar filling up",
        "office workers gathered around a large screen with an abstract rising bar chart, seen from behind",
    ],
    "allotment": [
        "a person checking a result on a laptop at night in a small apartment, face lit by the screen but turned away",
        "a close-up of a finger hovering over a smartphone refresh button, anticipation, shallow depth of field",
        "two siblings on a sofa looking at a phone together, one reacting with excitement, faces not identifiable",
        "an envelope and a laptop on a study table with a lamp, evening mood",
    ],
    "ipo_open": [
        "a modern corporate boardroom with an empty long table and a city skyline through glass walls",
        "a bell on a polished wooden stand in a ceremonial hall, soft spotlights, no text",
        "a young professional on a Mumbai local train platform reading financial news on a phone, face turned away",
        "a stack of printed prospectus documents with blank covers on a desk beside reading glasses",
    ],
    "results": [
        "an accountant's desk with ledgers, a calculator and a laptop showing abstract bar charts, late evening office",
        "a corporate office after hours with a single lit cabin and city lights outside",
        "a close-up of a printed financial report with blank tables and a pen, shallow depth of field",
        "a finance team meeting seen through a glass wall, silhouettes around a whiteboard with abstract shapes",
    ],
    "sme": [
        "a small family-run workshop in a Tier-2 Indian town, owner working at a bench, face turned away",
        "a busy wholesale market in an Indian town with sacks, handcarts and warm light",
        "a small manufacturing unit with a few workers at machines, seen from a distance",
        "a shopkeeper arranging stock in a narrow storeroom, candid, face not visible",
    ],
    "market_wrap": [
        "an aerial view of the Mumbai skyline and Marine Drive at golden hour",
        "a crowded Mumbai street outside a financial district at rush hour, motion blur",
        "a rain-soaked Mumbai street with office lights reflecting on the road at dusk",
        "a wide view of a modern Indian business district with glass towers under a monsoon sky",
    ],
    "regulation": [
        "a courtroom-style wooden hall with empty benches and tall windows, neutral light",
        "a gavel and a thick blank rulebook on a wooden table, dramatic side light",
        "a government office corridor with files stacked on shelves, soft daylight",
        "a close-up of a fountain pen signing a blank document on a desk",
    ],
    "guide": [
        "a stack of printed offer documents and educational guides on a clean desk beside reading glasses and a tea cup",
        "an investor studying a financial explainer chart on a tablet in a bright home office",
    ],
    # Neutral finance / IPO scenes: used when the company's product or industry can't be identified with
    # confidence (media/product_hint.py relevance gate), instead of guessing a product.
    "neutral": [
        "a large electronic stock exchange board with abstract green and red figures glowing in a quiet trading hall, no readable text",
        "a stack of printed IPO offer documents with blank covers on a desk beside reading glasses and a pen",
        "an investor's desk with a laptop showing an abstract rising chart next to a blank prospectus and a cup of tea",
        "a close-up of a hand turning the pages of a thick blank offer document, soft window light",
        "rows of trading monitors with abstract candlestick charts in a dim brokerage office, no people in focus",
        "a smartphone showing an abstract IPO application screen with blank fields, resting on a blank prospectus",
    ],
    "stock_move": [
        "a trader leaning back in a chair in front of several monitors with abstract red and green charts, seen from behind",
        "a street-level view of an electronic ticker board with abstract blurred lights, evening",
        "a hand holding a phone with an abstract falling and rising line, blurred office background",
    ],
}

SECTOR_SCENES: Dict[str, List[str]] = {
    "pharma": ["a clean pharmaceutical laboratory with glass beakers and a technician in a lab coat seen from behind",
               "a pill packaging line in a sterile factory, soft blue light"],
    "healthcare": ["a modern hospital corridor with soft daylight and a nurse walking away from camera"],
    "banking": ["a modern bank branch interior with counters and customers seen from behind",
                "a stack of rupee notes and coins on a desk beside a laptop, shallow depth of field"],
    "nbfc": ["a loan officer's desk in a small-town finance office with a customer seen from behind"],
    "insurance": ["a family seen from behind walking in a park at sunset, sense of security"],
    "it_software": ["a bright open-plan tech office in Bengaluru with developers at screens, faces not visible",
                    "a close-up of code-like abstract light patterns on a monitor in a dark room"],
    "automotive": ["a car assembly line with robotic arms and unbranded car bodies",
                   "rows of unbranded scooters in a dealership yard at dusk"],
    "ev": ["an electric car charging at a modern charging bay at night, unbranded",
           "electric auto-rickshaws lined up at a charging hub in an Indian city"],
    "power_steel": ["a steel plant with molten metal glowing orange, workers in safety gear seen from afar",
                    "high-voltage transmission towers across green fields at sunrise"],
    "renewable": ["a large solar farm in Rajasthan at golden hour", "wind turbines on a ridge in Tamil Nadu with clouds"],
    "infrastructure": ["a highway flyover under construction with cranes and workers in hard hats seen from afar",
                       "a metro rail viaduct under construction in an Indian city"],
    "real_estate": ["a residential tower under construction with cranes against a blue sky",
                    "a new apartment interior with sunlight on the floor, empty"],
    "fmcg": ["supermarket aisles with colourful unbranded packages, shoppers seen from behind",
             "a kirana store counter with unbranded goods and a shopkeeper's hands"],
    "retail": ["a bright shopping mall atrium with shoppers carrying bags, faces not visible"],
    "textiles": ["a textile mill with rows of looms and colourful threads", "bolts of bright fabric in a Surat wholesale market"],
    "chemicals": ["a chemical plant with pipes and tanks at dusk, industrial lights"],
    "logistics": ["a container port with cranes and stacked unbranded containers at sunrise",
                  "a warehouse with forklifts and neatly stacked boxes"],
    "telecom": ["telecom towers on a rooftop against an evening sky", "fibre optic cables glowing with light, macro shot"],
    "agri": ["a farmer walking through a green paddy field at sunrise, seen from behind", "a grain mandi with sacks and traders"],
    "food": ["a commercial kitchen with chefs plating food, faces not visible", "a food processing line with packaged snacks, unbranded"],
    "hospitality": ["a hotel lobby with warm lighting and a traveller with luggage seen from behind"],
    "aviation": ["a passenger aircraft on an Indian airport runway at sunset, unbranded livery"],
    "defence": ["an engineering hangar with a partially assembled aircraft frame, technicians seen from afar"],
    "education": ["students in a classroom seen from the back of the room, sunlight through windows"],
    "media": ["a film studio set with lights and cameras, crew seen from behind"],
    "jewellery": ["gold jewellery displayed under warm light in a showroom, no brand names"],
    "consumer_durables": ["a living room with modern unbranded appliances and a family seen from behind"],
    "exchanges": ["a modern stock exchange control room with many screens showing abstract charts"],
    # 9 Oct 2026 (owner rule: show what the company does): sectors the old map lacked
    "space_aerospace": ["a reusable rocket lifting off from a coastal launch pad at dawn, bright exhaust plume",
                        "a rocket standing on a launch pad under floodlights at night, service tower beside it"],
    "semiconductor": ["a silicon wafer under clean-room lights with technicians in white suits",
                      "a macro view of a microchip on a circuit board with glowing traces"],
    "data_centre": ["long rows of server racks with blue status lights in a cool data centre aisle"],
    "quick_commerce": ["a delivery rider on a scooter leaving a brightly lit dark store with grocery bags",
                       "packed grocery shelves in a small dark store with pickers filling delivery bags"],
    "fintech_payments": ["a hand scanning a QR code with a phone to pay at a busy street food stall",
                         "a phone showing an abstract payment confirmation screen over a shop counter"],
    "crypto_prediction": ["an abstract glowing network of digital coin symbols and price nodes on a dark trading screen"],
    "gaming": ["a gamer's desk with a glowing controller and a large screen showing an abstract game world"],
    "battery": ["rows of lithium battery cells moving on an automated assembly line",
                "an electric vehicle battery pack being assembled by robotic arms"],
    "drones": ["a quadcopter drone hovering over green farmland at sunrise"],
    "ports_shipping": ["a large container ship leaving port at dusk with cranes behind it"],
    "it_services": ["a bright open-plan IT services office with engineers at screens, faces not visible"],
}

# Profile sectors (free text from media/company_profile.py) -> scene sectors above
SECTOR_ALIASES = {
    "space": "space_aerospace", "aerospace": "space_aerospace", "space_aerospace": "space_aerospace",
    "rockets": "space_aerospace", "semiconductors": "semiconductor", "chips": "semiconductor",
    "data_centres": "data_centre", "data_centers": "data_centre", "ai": "data_centre", "ai_data_centres": "data_centre",
    "quick_commerce": "quick_commerce", "fintech": "fintech_payments", "payments": "fintech_payments",
    "crypto": "crypto_prediction", "prediction_markets": "crypto_prediction", "gaming": "gaming",
    "ev_batteries": "battery", "batteries": "battery", "drones": "drones", "shipping": "ports_shipping",
    "it": "it_software", "it_services": "it_services", "software": "it_software", "jewellery": "jewellery",
    "telecommunications": "telecom", "telecom": "telecom", "consulting": "it_services",
    "business_services": "it_services", "information_technology": "it_services",
    "engineering": "infrastructure", "construction": "infrastructure",
}

SECTOR_KEYWORDS: Dict[str, List[str]] = {
    # specific first (dict order is the match order)
    "space_aerospace": ["space sector", "space company", "spacecraft", "rocket", "launch vehicle", "satellite", "aerospace"],
    "drones": ["drone", "uav"],
    "semiconductor": ["semiconductor", "chipmaker", "chip maker", "wafer"],
    "data_centre": ["data centre", "data center", "hyperscale"],
    "quick_commerce": ["quick commerce", "quick-commerce", "dark store", "10-minute delivery"],
    "crypto_prediction": ["crypto", "bitcoin", "prediction market", "event contract"],
    "fintech_payments": ["fintech", "payments", "upi"],
    "gaming": ["gaming", "esports", "video game"],
    "battery": ["battery", "lithium", "cell manufacturing"],
    "ports_shipping": ["shipping", "container ship", "port operator"],
    "pharma": ["pharma", "drug", "api ", "formulation", "biotech"],
    "healthcare": ["hospital", "health", "diagnostic", "clinic", "medical"],
    "banking": ["bank", "lender"],
    "nbfc": ["nbfc", "finance ltd", "financial services", "microfinance", "housing finance", "credit"],
    "insurance": ["insurance", "insurer"],
    "it_software": ["software", " it ", "technology", "tech ", "saas", "digital", "infotech", "ai "],
    "ev": ["ev ", "electric vehicle", "charging"],
    "automotive": ["auto", "motor", "vehicle", "tyre", "two-wheeler", "tractor"],
    "renewable": ["solar", "renewable", "wind", "green energy"],
    "power_steel": ["steel", "power", "transmission", "metal", "alloy", "aluminium"],
    "infrastructure": ["infra", "construction", "epc", "road", "railway", "metro", "cement"],
    "real_estate": ["realty", "real estate", "housing", "developer", "properties"],
    "fmcg": ["fmcg", "consumer products", "packaged", "personal care"],
    "retail": ["retail", "mall", "store", "fashion", "apparel"],
    "textiles": ["textile", "fabric", "cotton", "spinning", "yarn", "garment"],
    "chemicals": ["chemical", "specialty", "fertiliser", "fertilizer", "agrochem"],
    "logistics": ["logistics", "shipping", "port", "freight", "warehouse", "courier"],
    "telecom": ["telecom", "tower", "fibre", "broadband"],
    "agri": ["agri", "seed", "farm", "rice", "sugar", "dairy"],
    "food": ["food", "snack", "beverage", "restaurant", "qsr"],
    "hospitality": ["hotel", "hospitality", "travel", "tourism"],
    "aviation": ["airline", "aviation", "airport"],
    "defence": ["defence", "defense"],
    "education": ["education", "edtech", "school", "learning"],
    "media": ["media", "entertainment", "film", "studio", "broadcast"],
    "jewellery": ["jewel", "gold", "diamond"],
    "consumer_durables": ["appliance", "electronics", "durable", "cable", "wire"],
    "exchanges": ["nse", "bse", "exchange", "sebi", "depository"],
}

SETTINGS = [
    "in Mumbai", "in Bengaluru", "in Ahmedabad", "in Pune", "in Hyderabad", "in Chennai", "in Kolkata",
    "in Delhi NCR", "in Jaipur", "in Indore", "in Surat", "in Kochi", "in Lucknow", "in Coimbatore",
]
SHOTS = [
    "wide establishing shot", "medium shot", "close-up detail shot", "over-the-shoulder shot",
    "low-angle shot", "high-angle overhead shot", "eye-level candid shot",
]
LENSES = ["24mm lens", "35mm lens", "50mm lens", "85mm lens with shallow depth of field", "70-200mm telephoto compression"]
LIGHT = [
    "soft early-morning light", "golden-hour sunlight", "overcast monsoon light", "bright midday light",
    "blue-hour dusk with city lights", "warm tungsten interior light", "cool fluorescent office light",
    "window light with gentle shadows",
]
SEASONS = ["", "during the monsoon", "on a hazy winter morning", "in the heat of summer", "during the festive season with subtle lights"]
MOODS = {
    "POSITIVE": ["warm, optimistic colour grade", "bright and hopeful tones", "vibrant but natural colours"],
    "NEGATIVE": ["cool, subdued colour grade", "muted, cautious tones", "desaturated blue-grey palette"],
    "NEUTRAL": ["natural, balanced colours", "clean neutral grade", "true-to-life colours"],
}
STYLES = [
    "photorealistic editorial news photograph, documentary style",
    "photorealistic candid photojournalism",
    "cinematic realistic still, natural grain",
    "high-end magazine editorial photograph",
]

GUARDRAILS = (
    "Any people are anonymous: seen from behind, out of focus or partially framed, so no face is identifiable. "
    "All screens, signs, papers and packaging are blank, blurred or unbranded, so the image contains no words, "
    "letters, numbers, logos or brand names. It does not depict any real, identifiable company, building sign or public figure."
)


# --------------------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------------------
def classify_story(title: str, category: str = "") -> str:
    t = f" {title.lower()} {category.lower()} "
    if "guide" in category.lower() or "how-to" in category.lower() or "explainer" in category.lower():
        return "guide"
    rules = [
        ("guide", ["how to", "explained", "step-by-step", "guide", "rules", "eligibility", "quota"]),
        ("allotment", ["allotment", "basis of allotment", "allotted"]),
        ("merger", ["merger", "merges", "amalgamation", "acquisition", "acquires", "takeover", "swap ratio",
                    "demerger", "share swap"]),
        # filings mention "listing" ("files for US listing") but are not listing-day stories
        ("ipo_open", ["files for", "drhp", "draft papers", "draft red herring", "confidential filing", "ipo filing"]),
        ("listing_day", ["listing", "lists at", "debut", "debuts", "listed at", "day-1", "day 1"]),
        ("ipo_open", ["ipo opens", "opens today", "price band", "drhp", "files for ipo", "ipo launch"]),
        ("gmp", ["gmp", "grey market", "grey-market"]),
        ("subscription", ["subscribed", "subscription", "bids", "day 2", "day 3"]),
        ("results", ["q1", "q2", "q3", "q4", "results", "profit", "earnings", "revenue", "quarter"]),
        ("regulation", ["sebi", "rbi", "regulator", "rule", "circular", "penalty", "order"]),
        ("sme", [" sme", "nse emerge", "bse sme"]),
        ("ipo_open", ["ipo opens", "opens today", "price band", "drhp", "rhp", "files for ipo", "ipo launch", "anchor"]),
        ("market_wrap", ["sensex", "nifty", "market today", "closing bell", "market wrap", "dalal street"]),
        ("stock_move", ["shares", "stock", "surge", "jump", "falls", "slips", "rallies", "tanks"]),
    ]
    for key, words in rules:
        if any(re.search(r"(?<![a-z0-9])" + re.escape(w.strip()) + r"(?![a-z0-9])", t) for w in words):
            return key
    return "ipo_open"


def detect_sector(title: str, category: str = "", hint: str = "") -> Optional[str]:
    t = f" {title.lower()} {category.lower()} {hint.lower()} "
    for sector, words in SECTOR_KEYWORDS.items():
        for w in words:
            if re.search(r"(?<![a-z])" + re.escape(w.strip()) + r"(?![a-z])", t):
                return sector
    return None


def detect_sentiment(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ["surge", "jump", "soar", "rally", "premium", "strong", "record", "oversubscribed", "gains", "rises"]):
        return "POSITIVE"
    if any(w in t for w in ["fall", "slip", "drop", "plunge", "discount", "weak", "tank", "crash", "loss", "penalty", "delay"]):
        return "NEGATIVE"
    return "NEUTRAL"


# --------------------------------------------------------------------------------------
# History (anti-repetition + daily cap)
# --------------------------------------------------------------------------------------
def _load_history() -> Dict:
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"items": []}


def _save_history(h: Dict) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        h["items"] = h.get("items", [])[-HISTORY_KEEP:]
        HISTORY_FILE.write_text(json.dumps(h, indent=1), encoding="utf-8")
    except Exception as e:
        print(f"[SCENE] could not save history: {e}")


def _month_key() -> str:
    return _dt.date.today().strftime("%Y-%m")


def _cost_of(model: str) -> float:
    if any(k in str(model).lower() for k in ('cloudflare', 'huggingface', 'flux', 'plinth', 'free')):
        return 0.0
    base = MODEL_COST_USD.get(model, MAX_COST_USD)
    if os.getenv("SCENE_IMAGE_SIZE", "1K").upper() != "1K":
        base *= 1.5  # larger outputs cost more; stay conservative
    return base


def month_spend(h: Dict) -> float:
    return float(h.get("spend_usd", {}).get(_month_key(), 0.0))


def _add_spend(h: Dict, model: str) -> None:
    sp = h.setdefault("spend_usd", {})
    k = _month_key()
    sp[k] = round(float(sp.get(k, 0.0)) + _cost_of(model), 4)
    h.setdefault("calls", {})
    h["calls"][k] = int(h["calls"].get(k, 0)) + 1


def _budget_left(h: Dict) -> float:
    budget = float(os.getenv("SCENE_MONTHLY_BUDGET_USD", "20"))
    return budget - month_spend(h)


def _today_count(h: Dict) -> int:
    today = _dt.date.today().isoformat()
    return sum(1 for it in h.get("items", []) if str(it.get("date", "")).startswith(today))


# --------------------------------------------------------------------------------------
# Prompt building
# --------------------------------------------------------------------------------------
# With a product hint the product/industry is the subject; the story event is only small background context.
# The story cue (owner rule): small, secondary to the product / service hero.
STORY_CONTEXT = {
    "merger": "a folder of signed agreement papers on a table in the foreground, small and out of focus",
    "ipo_open": "a subtle stock-exchange board with abstract glowing figures or a small ceremonial bell in the background",
    "listing_day": "a subtle stock-exchange board with abstract green figures or a small ceremonial bell in the background",
    "results": "a small abstract rising bar chart on a screen or printed report at the edge of the frame",
    "gmp": "a phone at the edge of the frame showing an abstract price ticker",
    "subscription": "a phone at the edge of the frame showing an abstract progress bar filling up",
    "allotment": "a phone at the edge of the frame showing an abstract result screen",
    "sme": "a subtle stock-exchange board with abstract glowing figures in the background",
    "stock_move": "a blank price-chart screen far in the background, out of focus",
    "regulation": "a stack of blank official documents at the edge of the frame, out of focus",
    "guide": "a stack of blank educational documents on a desk, small and out of focus",
}
# Rise / fall stories tell the story with mood and colour.
SENTIMENT_LOOK = {"POSITIVE": "warm, upbeat golden light", "NEGATIVE": "cool, muted blue-grey light under an overcast sky",
                  "NEUTRAL": ""}
STORY_TOPIC = {
    "merger": "merger", "ipo_open": "IPO", "listing_day": "stock market listing", "results": "quarterly results",
    "gmp": "IPO grey market premium", "subscription": "IPO subscription", "allotment": "IPO allotment",
    "sme": "SME IPO", "stock_move": "share price move", "regulation": "regulatory development",
    "market_wrap": "market update", "guide": "investor guide",
}


def scene_text(scene_id: Optional[str]) -> Optional[str]:
    """The pool scene behind a stored scene_id ("story:gmp:1", "sector:pharma:0"), shortened for alt text."""
    m = re.fullmatch(r"(story|sector):([a-z_]+):(\d+)", scene_id or "")
    if not m:
        return None
    pool = (STORY_SCENES if m.group(1) == "story" else SECTOR_SCENES).get(m.group(2), [])
    i = int(m.group(3))
    if i >= len(pool):
        return None
    return pool[i].split(", ")[0].strip()


# Noun phrases for alt text ("for an article on <phrase>").
STORY_NP = {
    "merger": "a merger", "ipo_open": "an IPO", "listing_day": "a stock market listing",
    "results": "quarterly results", "gmp": "IPO grey market premiums", "subscription": "IPO subscription",
    "allotment": "IPO allotment", "sme": "an SME IPO", "stock_move": "a share price move",
    "regulation": "a regulatory development", "market_wrap": "a market update", "guide": "an investor education guide",
}


INDUSTRY_NAMES = {
    "ev": "EV", "qsr": "quick-service restaurant", "fmcg": "FMCG", "it_services": "IT services",
    "it_software": "IT software", "ai_tech": "AI technology", "nbfc": "NBFC", "amc_broking": "asset management",
    "oil_gas_upstream": "oil and gas", "alcobev": "alcoholic beverage", "fintech_payments": "fintech",
    "power_steel": "power and steel", "construction_epc": "construction", "aluminium_copper": "metals",
    "electronics_mfg": "electronics manufacturing", "plastics_pipes": "pipes and plastics",
    "furniture_home": "home furnishing", "ports_shipping": "ports and shipping", "coal_mining": "mining",
    "sugar_ethanol": "sugar and ethanol", "agri_inputs": "agri-inputs", "data_centre": "data centre",
}


# Acronyms and proper casing kept in sector names whatever the source ("it software" -> "IT software").
WORD_CASING = {
    "it": "IT", "fmcg": "FMCG", "nbfc": "NBFC", "nbfcs": "NBFCs", "ev": "EV", "evs": "EVs", "sme": "SME",
    "psu": "PSU", "psus": "PSUs", "bfsi": "BFSI", "ai": "AI", "qsr": "QSR", "epc": "EPC", "api": "API",
    "ipo": "IPO", "ipos": "IPOs", "upi": "UPI", "lng": "LNG", "cgd": "CGD", "amc": "AMC", "ota": "OTA",
    "ott": "OTT", "ems": "EMS", "pcb": "PCB", "pvc": "PVC", "reit": "REIT", "invit": "InvIT", "saas": "SaaS",
    "fintech": "fintech", "india": "India", "indian": "Indian",
}


def fix_casing(text: str) -> str:
    return re.sub(r"[A-Za-z]+", lambda m: WORD_CASING.get(m.group(0).lower(), m.group(0)), text or "")


def industry_name(sector: Optional[str]) -> str:
    name = INDUSTRY_NAMES.get(sector or "", (sector or "").replace("_", " ")).strip()
    return fix_casing(name)


def _a(phrase: str) -> str:
    return ("an " if phrase[:1].lower() in "aeiou" else "a ") + phrase


def describe_image(combo: Dict, hint_sector: Optional[str] = None) -> str:
    """Alt text: the generic scene plus the article topic. Never company or brand names."""
    story = combo.get("story")
    if combo.get("product_hint"):
        industry = industry_name(hint_sector)
        topic = STORY_TOPIC.get(story, "news")
        about = _a(f"{industry} company {topic}") if industry else f"a company {topic}"
        return f"AI-generated illustration: {combo['product_hint']}, for an article on {about}."
    # "exchanges" is a scene category (NSE/BSE in the headline), not an industry a reader would name
    sector = "" if combo.get("sector") == "exchanges" else industry_name(combo.get("sector"))
    about = STORY_NP.get(story, "market news") + (f" in the {sector} sector" if sector else "")
    scene = scene_text(combo.get("scene_id"))
    if scene:
        return f"AI-generated illustration: {scene}, for an article on {about}."
    return f"AI-generated illustration for an article on {about}."


CAPTION = "AI-generated illustration · IPO Bulletin"


def build_scene_prompt(title: str, category: str = "", slug: str = "", attempt: int = 0,
                       history: Optional[Dict] = None, sector_hint: str = "",
                       product_hint: Optional[str] = None, neutral: bool = False,
                       hint_sector: Optional[str] = None) -> Tuple[str, Dict]:
    """Returns (prompt, combo). Deterministic for (slug, attempt); avoids recent combos.

    `product_hint` (media/product_hint.py): a generic, name-free product/industry phrase. When given it
    becomes the main subject of the scene; shot, light, setting and mood still vary per post.
    """
    story = classify_story(title, category)
    sector = detect_sector(title, category, sector_hint)
    sentiment = detect_sentiment(title)
    seed = int(hashlib.sha256(f"{slug or title}|{attempt}".encode()).hexdigest()[:12], 16)
    rng = random.Random(seed)

    pool: List[Tuple[str, str]] = [(f"story:{story}:{i}", s) for i, s in enumerate(STORY_SCENES[story])]
    if neutral:
        # company story without a confident product / industry: neutral finance / IPO scene, no sector guess
        pool = [(f"story:neutral:{i}", s) for i, s in enumerate(STORY_SCENES["neutral"])]
        sector = None
    elif sector and sector in SECTOR_SCENES:
        # sector scenes are weighted up for company-specific stories
        pool += [(f"sector:{sector}:{i}", s) for i, s in enumerate(SECTOR_SCENES[sector])] * 2

    recent = [(it.get("scene_id"), it.get("setting")) for it in (history or {}).get("items", [])[-AVOID_RECENT:]]
    recent_scenes = {r[0] for r in recent}
    best = None
    for _ in range(25):
        scene_id, scene = rng.choice(pool)
        setting = rng.choice(SETTINGS)
        if scene_id not in recent_scenes and (scene_id, setting) not in recent:
            best = (scene_id, scene, setting)
            break
        best = best or (scene_id, scene, setting)
    scene_id, scene, setting = best  # type: ignore[misc]
    if product_hint:
        scene_id, scene = f"product:{hint_sector or 'other'}", product_hint

    combo = {
        "story": story, "sector": sector, "sentiment": sentiment,
        "scene_id": scene_id, "setting": setting,
        "shot": rng.choice(SHOTS), "lens": rng.choice(LENSES), "light": rng.choice(LIGHT),
        "season": rng.choice(SEASONS), "mood": rng.choice(MOODS[sentiment]), "style": rng.choice(STYLES),
        "product_hint": product_hint,
    }
    # "in Mumbai" is dropped for scenes that already name a place
    place = "" if re.search(r"\b(mumbai|bengaluru|rajasthan|tamil nadu|surat|gujarati)\b", scene, re.I) else f" {setting}"
    if product_hint:
        place = " in India"            # a random city can contradict the product (a mine "in Ahmedabad")
    season = f" {combo['season']}" if combo["season"] else ""
    subject = ""
    if product_hint:
        subject = (" The company's product or service is the hero: the clear main subject, large in frame and"
                   " instantly recognisable, generic and unbranded.")
        if STORY_CONTEXT.get(story):
            subject += f" Secondary context only: {STORY_CONTEXT[story]} (the story cue, kept small)."
        if SENTIMENT_LOOK.get(sentiment):
            subject += f" Overall mood: {SENTIMENT_LOOK[sentiment]}."
    prompt = (
        f"{combo['style'].capitalize()} for an Indian business news website. "
        f"Scene: {scene}{place}{season}.{subject} "
        f"Composition: {combo['shot']}, {combo['lens']}, {combo['light']}. "
        f"Colour: {combo['mood']}. Natural skin tones, realistic textures, authentic Indian setting and clothing. "
        f"{GUARDRAILS} Landscape 16:9 frame with space at the bottom for a caption."
    )
    return prompt, combo


# --------------------------------------------------------------------------------------
# Gemini call
# --------------------------------------------------------------------------------------
def _redact_secrets(text: str) -> str:
    """Never log any key or part of a key in logs or exceptions."""
    if not text:
        return ""
    s = str(text)
    for var in (
        "GEMINI_API_KEY", "GEMINI_IMAGE_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID",
        "HF_TOKEN", "IPOB_API_KEY", "WORDPRESS_APP_PASSWORD", "NEWS_SMTP_PASSWORD",
        "BREVO_API_KEY", "MAIL_LINK_SECRET"
    ):
        val = os.getenv(var, "").strip()
        if val and len(val) >= 4:
            s = s.replace(val, "[REDACTED]")
    s = re.sub(r'(?i)bearer\s+[A-Za-z0-9_\-\.]+','Bearer [REDACTED]', s)
    s = re.sub(r'\b[A-Fa-f0-9]{32,}\b', '[REDACTED]', s)
    s = re.sub(r'\bhf_[A-Za-z0-9]{20,}\b', '[REDACTED]', s)
    return s


def _log_provider(prov: str) -> None:
    norm = "gemini" if "gemini" in prov.lower() else (
        "cloudflare" if "cloudflare" in prov.lower() else (
            "huggingface" if "huggingface" in prov.lower() else "plinth"
        )
    )
    print(f"image_provider={norm}")


def _log_fallback(from_prov: str, to_prov: str, reason: str) -> None:
    norm_from = "gemini" if "gemini" in from_prov.lower() else (
        "cloudflare" if "cloudflare" in from_prov.lower() else (
            "huggingface" if "huggingface" in from_prov.lower() else "plinth"
        )
    )
    norm_to = "gemini" if "gemini" in to_prov.lower() else (
        "cloudflare" if "cloudflare" in to_prov.lower() else (
            "huggingface" if "huggingface" in to_prov.lower() else "plinth"
        )
    )
    clean_reason = _redact_secrets(reason).strip()
    print(f'image_fallback: {norm_from} -> {norm_to} reason="{clean_reason}"')


def _cloudflare_generate(prompt: str) -> Tuple[Optional[bytes], str]:
    account_id = os.getenv("CF_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CF_API_TOKEN", "").strip()
    if not account_id or not api_token:
        return None, "missing_env"
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
        "User-Agent": "IPOBulletinMediaBot/1.0"
    }
    payload = json.dumps({"prompt": prompt, "steps": 4}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            if not raw:
                return None, "empty response"
            if "application/json" in content_type or raw.startswith(b"{"):
                try:
                    data = json.loads(raw.decode("utf-8", errors="replace"))
                    if not data.get("success", True) and data.get("errors"):
                        err = "; ".join(str(e.get("message", e)) for e in data.get("errors", []))
                        return None, _redact_secrets(f"Cloudflare error: {err}")
                    img_b64 = (data.get("result") or {}).get("image")
                    if img_b64:
                        import base64
                        raw_bytes = base64.b64decode(img_b64)
                        return raw_bytes, "cloudflare:@cf/black-forest-labs/flux-1-schnell"
                except Exception as je:
                    return None, _redact_secrets(f"Cloudflare json parse error: {je}")
            if raw.startswith(b"\xff\xd8") or raw.startswith(b"\x89PNG") or raw.startswith(b"RIFF"):
                return raw, "cloudflare:@cf/black-forest-labs/flux-1-schnell"
            try:
                if Image:
                    Image.open(io.BytesIO(raw))
                    return raw, "cloudflare:@cf/black-forest-labs/flux-1-schnell"
            except Exception:
                pass
            return None, "empty or non-image response"
    except urllib.error.HTTPError as he:
        return None, _redact_secrets(f"HTTP {he.code} {he.reason}")
    except Exception as e:
        return None, _redact_secrets(f"{type(e).__name__}: {str(e)[:100]}")


def _huggingface_generate(prompt: str) -> Tuple[Optional[bytes], str]:
    hf_token = os.getenv("HF_TOKEN", "").strip()
    if not hf_token:
        return None, "missing_env"
    # Hugging Face modern router endpoint (router.huggingface.co/hf-inference), with legacy api-inference fallback
    urls = [
        "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
        "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell"
    ]
    headers = {
        "Authorization": f"Bearer {hf_token}",
        "Content-Type": "application/json",
        "User-Agent": "IPOBulletinMediaBot/1.0"
    }
    payload = json.dumps({"inputs": prompt, "parameters": {"num_inference_steps": 4}}).encode("utf-8")
    last_err = ""
    for url in urls:
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                content_type = resp.headers.get("Content-Type", "")
                raw = resp.read()
                if not raw:
                    last_err = "empty response"
                    continue
                if "application/json" in content_type or raw.startswith(b"{"):
                    try:
                        err_data = json.loads(raw.decode("utf-8", errors="replace"))
                        err_msg = err_data.get("error") or str(err_data)
                        last_err = _redact_secrets(f"HF error: {err_msg}")
                        continue
                    except Exception:
                        pass
                if raw.startswith(b"\xff\xd8") or raw.startswith(b"\x89PNG") or raw.startswith(b"RIFF"):
                    return raw, "huggingface:black-forest-labs/FLUX.1-schnell"
                try:
                    if Image:
                        Image.open(io.BytesIO(raw))
                        return raw, "huggingface:black-forest-labs/FLUX.1-schnell"
                except Exception:
                    last_err = "empty or non-image response"
                    continue
        except urllib.error.HTTPError as he:
            last_err = _redact_secrets(f"HTTP {he.code} {he.reason}")
            if he.code in (402, 429) or he.code >= 500:
                break
        except Exception as e:
            last_err = _redact_secrets(f"{type(e).__name__}: {str(e)[:100]}")
    return None, last_err or "HF inference failed"


def _plinth_generate(title: str, company_name: str = "", sector: str = "general_retail",
                     sentiment: str = "NEUTRAL") -> Tuple[Optional[bytes], str]:
    try:
        from media.ndtv_plinth_engine import generate_ndtv_plinth_composite
        raw, desc, _ = generate_ndtv_plinth_composite(
            company_name=company_name,
            title=title,
            sector=sector,
            sentiment=sentiment,
        )
        if raw:
            return raw, "plinth:ndtv_composite"
        return None, _redact_secrets(f"plinth returned no bytes: {desc}")
    except Exception as e:
        return None, _redact_secrets(f"plinth error: {e}")


def _gemini_generate(prompt: str) -> Tuple[Optional[bytes], str]:
    # A separate image key (e.g. a Vertex AI key on a project with Cloud credits) wins over the main key.
    key = os.getenv("GEMINI_IMAGE_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    if not key:
        return None, "no GEMINI_IMAGE_API_KEY / GEMINI_API_KEY"
    try:
        from google import genai
        from google.genai import types
    except Exception as e:
        return None, f"google-genai not installed ({e})"
    # Try the normal Gemini API first (works for AI Studio keys, including newer "AQ." auth keys).
    # Fall back to Vertex AI express mode only if that fails with an auth error, or if forced.
    force_vertex = any(os.getenv(v, "").lower() in ("1", "on", "true", "yes") for v in ("GEMINI_IMAGE_VERTEX", "GEMINI_USE_VERTEX"))
    modes = [True] if force_vertex else ([False, True] if key.startswith("AQ.") else [False])
    all_errors = []
    for vertex in modes:
        try:
            client = genai.Client(vertexai=True, api_key=key) if vertex else genai.Client(api_key=key)
        except Exception as e:
            all_errors.append(f"client init failed ({e})")
            continue
        data, info = _generate_with_client(client, types, prompt)
        if data:
            return data, info
        all_errors.append(("vertex: " if vertex else "") + info)
        low = info.lower()
        if not any(k in low for k in ("401", "403", "unauthenticated", "permission", "api key", "api_key")):
            break  # not an auth problem: switching endpoint will not help
    return None, " || ".join(all_errors)


def _generate_with_client(client, types, prompt: str) -> Tuple[Optional[bytes], str]:
    errors = []
    size = os.getenv("SCENE_IMAGE_SIZE", "1K")
    models = [m.strip() for m in os.getenv("GEMINI_IMAGE_MODELS", DEFAULT_MODELS).split(",") if m.strip()]
    last_err = ""
    for model in models:
        configs = []
        try:
            configs.append(types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio="16:9", image_size=size)))
        except Exception:
            pass
        try:
            configs.append(types.GenerateContentConfig(
                response_modalities=["IMAGE"], image_config=types.ImageConfig(aspect_ratio="16:9")))
        except Exception:
            pass
        configs.append(None)
        for cfg in configs:
            try:
                kw = {"model": model, "contents": prompt}
                if cfg is not None:
                    kw["config"] = cfg
                resp = client.models.generate_content(**kw)
                parts = getattr(resp, "parts", None)
                if not parts and getattr(resp, "candidates", None):
                    cand = resp.candidates[0]
                    reason = str(getattr(cand, "finish_reason", ""))
                    if "SAFETY" in reason or "PROHIBITED" in reason:
                        return None, f"{model}: blocked by safety filter ({reason})"
                    parts = cand.content.parts if cand.content else []
                for part in parts or []:
                    inline = getattr(part, "inline_data", None)
                    if inline is not None and getattr(inline, "data", None):
                        raw = inline.data
                        if isinstance(raw, str):
                            import base64
                            raw = base64.b64decode(raw)
                        return raw, model
                last_err = f"{model}: no image in response"
            except Exception as e:  # wrong config for this model/SDK, quota, network ...
                last_err = f"{model}: {e}"
                errors.append(last_err[:200])
                msg = str(e).lower()
                if "quota" in msg or "resource_exhausted" in msg or "429" in msg:
                    break  # try next model, don't hammer this one
    return None, " | ".join(errors[-3:]) or last_err


def _gemini_allowed(h: Dict) -> bool:
    size_mult = 1.5 if os.getenv("SCENE_IMAGE_SIZE", "1K").upper() != "1K" else 1
    return (_provider_today(h, "gemini") < int(os.getenv("SCENE_MAX_PER_DAY", "16"))
            and _budget_left(h) >= MAX_COST_USD * size_mult)


def _provider_today(h: Dict, provider: str = "gemini") -> int:
    today = _dt.date.today().isoformat()
    return sum(1 for it in h.get("items", [])
               if str(it.get("date", "")).startswith(today))


def provider_plan(h: Dict) -> List[str]:
    """Order in which to try AI providers for this post: gemini -> cloudflare -> huggingface.
    When all AI providers are exhausted or unavailable, returns [] so generate_scene_image()
    returns None and the publisher falls back to the old 3D plinth / card tiers."""
    plan = []
    max_day = int(os.getenv("SCENE_MAX_PER_DAY", "16"))
    # 1. Gemini
    has_gemini = bool(os.getenv("GEMINI_IMAGE_API_KEY", "").strip() or os.getenv("GEMINI_API_KEY", "").strip())
    if has_gemini and _today_count(h) < max_day and _gemini_allowed(h):
        plan.append("gemini")
    # 2. Cloudflare Workers AI
    if os.getenv("CF_ACCOUNT_ID") and os.getenv("CF_API_TOKEN") and _today_count(h) < max_day:
        plan.append("cloudflare")
    # 3. Hugging Face Inference
    if os.getenv("HF_TOKEN") and _today_count(h) < max_day:
        plan.append("huggingface")
    return plan


# --------------------------------------------------------------------------------------
# Image post-processing
# --------------------------------------------------------------------------------------
def dhash(img: "Image.Image", size: int = 8) -> str:
    g = img.convert("L").resize((size + 1, size), Image.LANCZOS)
    px = list(g.getdata())
    bits = 0
    for row in range(size):
        for col in range(size):
            left = px[row * (size + 1) + col]
            right = px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def hamming(a: str, b: str) -> int:
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except Exception:
        return 64


def _fit_16x9(img: "Image.Image") -> "Image.Image":
    img = img.convert("RGB")
    w, h = img.size
    target = TARGET_W / TARGET_H
    if w / h > target:
        nw = int(h * target)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    img = img.resize((TARGET_W, TARGET_H), Image.LANCZOS)
    return img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=3))


def _font(size: int):
    for p in [ASSETS_DIR / "fonts" / "Inter-SemiBold.ttf", ASSETS_DIR / "fonts" / "Inter-Bold.ttf",
              Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), Path("C:/Windows/Fonts/segoeuib.ttf"),
              Path("C:/Windows/Fonts/arialbd.ttf")]:
        try:
            if p.exists():
                return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def add_label(img: "Image.Image", text: str, bottom_margin: int = 0) -> "Image.Image":
    """Small, readable pill in the bottom-left corner (visible AI label)."""
    if not text:
        return img
    from media.branding import LABEL_BG_ALPHA, _draw_pill, label_box
    img = img.convert("RGBA")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    _draw_pill(layer, label_box(img.size, text, bottom_margin), text, LABEL_BG_ALPHA, (255, 255, 255, 235))
    return Image.alpha_composite(img, layer).convert("RGB")


BRAND_CREATOR = "Team IPO Bulletin"
BRAND_CREDIT = "IPO Bulletin (ipobulletin.com)"
BRAND_COPYRIGHT = ("(c) IPO Bulletin, ipobulletin.com. "
                   "Reuse allowed only with credit and a link to the source article.")
BRAND_WEB_STATEMENT = "https://ipobulletin.com/content-license/"
AI_SOURCE_TYPE = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"

XMP_TEMPLATE = (
    '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    '<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/" '
    'xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/" '
    '{source_type}'
    'photoshop:Credit="{credit}" xmpRights:Marked="True" xmpRights:WebStatement="{web}">'
    '<dc:creator><rdf:Seq><rdf:li>{creator}</rdf:li></rdf:Seq></dc:creator>'
    '<dc:rights><rdf:Alt><rdf:li xml:lang="x-default">{rights}</rdf:li></rdf:Alt></dc:rights>'
    '<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{desc}</rdf:li></rdf:Alt></dc:description>'
    '</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>'
)


def _xml_escape(v: str) -> str:
    return (v or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def build_xmp(description: str, ai_generated: bool = True) -> str:
    """XMP packet with IPTC Core/Extension fields: Creator, Credit Line, Copyright Notice, WebStatement."""
    return XMP_TEMPLATE.format(
        source_type=f'Iptc4xmpExt:DigitalSourceType="{AI_SOURCE_TYPE}" ' if ai_generated else "",
        credit=_xml_escape(BRAND_CREDIT), web=_xml_escape(BRAND_WEB_STATEMENT),
        creator=_xml_escape(BRAND_CREATOR), rights=_xml_escape(BRAND_COPYRIGHT),
        desc=_xml_escape(description)[:300],
    )


def embed_xmp(jpeg: bytes, description: str, ai_generated: bool = True) -> bytes:
    """Insert an APP1 XMP segment right after SOI. Keeps the file a valid JPEG."""
    if not jpeg.startswith(b"\xff\xd8"):
        return jpeg
    payload = b"http://ns.adobe.com/xap/1.0/\x00" + build_xmp(description, ai_generated).encode("utf-8")
    if len(payload) + 2 > 65535:
        return jpeg
    seg = b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload
    return jpeg[:2] + seg + jpeg[2:]


def finish_image_with_layout(raw: bytes, label: str, description: str,
                             logo_bytes: Optional[bytes] = None, story_tag: str = "") -> Tuple[bytes, str, Dict]:
    """Fit to 16:9, optional official logo inset (top-left), AI label, brand pill/tile, XMP."""
    from media.branding import add_logo_inset, apply_branding
    img = Image.open(io.BytesIO(raw))
    img = _fit_16x9(img)
    h = dhash(img)
    logo_box = None
    if logo_bytes:
        img, logo_box = add_logo_inset(img, logo_bytes)
    img, layout = apply_branding(img, ai_label=label, logo_boxes=[logo_box] if logo_box else [], story_tag=story_tag)
    layout["logo"] = logo_box
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
    return embed_xmp(buf.getvalue(), description), h, layout


def finish_image(raw: bytes, label: str, description: str, logo_bytes: Optional[bytes] = None,
                 story_tag: str = "") -> Tuple[bytes, str]:
    jpeg, h, _ = finish_image_with_layout(raw, label, description, logo_bytes, story_tag)
    return jpeg, h


# --------------------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------------------
def logo_company_name(name: str) -> str:
    """Company name for the logo lookup: "IPO Preview: Shah Investor's Home" -> "Shah Investor's Home"."""
    n = re.sub(r"^\s*(?:ipo|sme ipo)?\s*(?:preview|review|analysis|update|explainer)\s*:\s*", "", name or "", flags=re.I)
    return re.sub(r"\s+ipo\s*$", "", n, flags=re.I).strip()


def company_logo(company_name: str, lookup=None):
    """(logo bytes, source entry) for an official, unmodified logo with a known licence, or (None, None).
    Recorded logos (data/logo_sources.json) first, then the licence-checked Wikimedia Commons lookup
    (media/ai_image_generator.fetch_company_logo), which records what it finds."""
    from media import logo_policy as LP
    name = logo_company_name(company_name)
    if len(name) < 3 or LP.is_blocked(name):
        return None, None
    rec = LP.recorded_logo_bytes(name)
    if rec:
        return rec
    if lookup is None:
        if os.getenv("LOGO_LOOKUP", "on").lower() in ("off", "0", "false", "no"):
            return None, None
        from media.ai_image_generator import fetch_company_logo as lookup
    found = lookup(name)
    if not found:
        return None, None
    entry = LP.get_recorded_logo(name) or {}
    if not entry:                  # the lookup must have recorded a licence; otherwise no logo
        return None, None
    return found[0], entry


def generate_scene_image(title: str, category: str = "", slug: str = "", sector_hint: str = "",
                         out_dir: Optional[Path] = None, generator=None, company_name: str = "",
                         article_text: str = "", hint_llm_caller=None, logo_lookup=None,
                         profile_caller=None, vision_caller=None) -> Optional[Dict]:
    """
    Returns {"path", "alt", "caption", "prompt", "model", "combo", "logo", "product_hint"} or None.
    `article_text` + `company_name` feed media/product_hint.py (keyword map, then one budget-guarded
    Gemini text call); the resulting generic phrase makes the product/industry the main subject.
    `generator(prompt) -> (bytes|None, model_or_error)` can be injected for tests.
    `company_name`: when data/logo_sources.json has an official logo with a known licence for it,
    that logo is added unmodified as a small top-left inset. The name and logo never reach the model.
    """
    if os.getenv("SCENE_IMAGES", "on").lower() in ("off", "0", "false", "no"):
        return None
    if Image is None:
        return None
    history = _load_history()
    if generator is not None:            # tests inject a fake generator
        plan = ["injected"] if _gemini_allowed(history) else []
    else:
        plan = provider_plan(history)
    if not plan:
        print(f"[SCENE] no image provider available today (Gemini ${month_spend(history):.2f} spent this month, "
              f"daily caps reached or keys missing), using fallback tiers")
        return None
    fns = {
        "gemini": _gemini_generate,
        "cloudflare": _cloudflare_generate,
        "huggingface": _huggingface_generate,
        "injected": generator if generator else _gemini_generate
    }
    label = os.getenv("SCENE_LABEL", "AI-generated illustration")
    recent_hashes = [it.get("dhash") for it in history.get("items", [])[-HISTORY_KEEP:] if it.get("dhash")]
    out_dir = out_dir or ASSETS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = slug or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    logo_bytes, logo_entry = None, None
    if company_name and logo_lookup is not False:
        try:
            logo_bytes, logo_entry = company_logo(company_name, logo_lookup)
        except Exception as e:
            print(f"[SCENE] logo lookup skipped: {type(e).__name__}")

    hint = {"phrase": None, "source": "none", "sector": None, "confidence": "none"}
    company_story = False
    try:
        from media.product_hint import get_product_hint, is_company
        company_story = is_company(company_name)
        if company_story:
            hint = get_product_hint(title, article_text, company_name,
                                    llm_caller=hint_llm_caller or (lambda prompt: (None, 0, 0)))
    except Exception as e:
        print(f"[SCENE] product hint skipped: {type(e).__name__}")
    # Owner rule (9 Oct): show what the company does. Unless the headline names the industry ("high"), the company
    # profile (one cheap Gemini call over the article, cached per company) decides: the article is strong evidence.
    if company_story and hint.get("confidence") != "high":
        try:
            from media import company_profile
            prof = company_profile.profile(company_name, title, article_text, caller=profile_caller,
                                           spend=lambda what, usd: _add_cost(history, usd, what))
            if prof.get("what_it_does") and prof.get("confidence") in company_profile.TRUSTED:
                hint = {"phrase": prof["what_it_does"], "source": "profile",
                        "sector": scene_sector(prof.get("sector"), prof["what_it_does"]),
                        "confidence": prof["confidence"]}
        except Exception as e:
            print(f"[SCENE] company profile skipped: {type(e).__name__}")
    # Scene-type de-dup: the same product scene type twice in a row only when both posts are clearly about that
    # industry; a body-only keyword match then uses the story scene instead.
    last = (history.get("items") or [{}])[-1]
    if (hint["phrase"] and hint.get("source") == "keyword" and hint.get("confidence") != "high"
            and hint["sector"] and hint["sector"] == last.get("hint_sector")):
        print(f"[SCENE] {hint['sector']} scene was used for the previous post and this match is not certain; story scene")
        hint = {"phrase": None, "source": "none", "sector": None, "confidence": "none"}
    if hint["phrase"]:
        print(f"[SCENE] product / service hero ({hint['source']}, {hint.get('confidence')}): {hint['phrase']}")
    elif company_story:
        print("[SCENE] no confident product / service: story scene with the company label")
    story = classify_story(title, category)
    tag = story_tag(company_name if company_story else "", title, story, detect_sentiment(title))

    history["provider_seq"] = int(history.get("provider_seq", 0)) + 1   # flips the alternation per post
    provider_idx = 0
    best = None                 # (score, raw, model, prompt, combo) of the best image that failed the vision check
    attempts = 1 + (MAX_VISION_REGENS if hint["phrase"] else 0)
    for attempt in range(attempts + 1):
        curated = attempt == attempts            # last resort: the curated product scene for the sector
        phrase = hint["phrase"]
        if curated:
            if not (hint["phrase"] and best):
                break
            pool = SECTOR_SCENES.get(hint.get("sector") or "", [])
            if not pool:
                break
            phrase = pool[int(hashlib.sha256(slug.encode()).hexdigest(), 16) % len(pool)]
            print(f"[SCENE] vision check failed {attempts}x: curated {hint['sector']} scene")
        prompt, combo = build_scene_prompt(title, category, slug, attempt, history, sector_hint,
                                           product_hint=phrase, neutral=False, hint_sector=hint["sector"])
        raw, model = None, ""
        while provider_idx < len(plan):
            prov = plan[provider_idx]
            next_prov = plan[provider_idx + 1] if provider_idx + 1 < len(plan) else "none"
            if prov in ("gemini", "injected") and not _gemini_allowed(history):
                reason = "Gemini budget/daily cap reached"
                _log_fallback(prov, next_prov, reason)
                provider_idx += 1
                continue
            raw, model = fns[prov](prompt)
            if raw:
                _log_provider(prov)
                break
            reason = model or f"{prov} failed"
            _log_fallback(prov, next_prov, reason)
            provider_idx += 1
        if not raw:
            break
        if "gemini" in prov.lower() or prov == "injected":
            _add_spend(history, model)   # count only paid Gemini images against monthly budget
        _save_history(history)
        if hint["phrase"] and not curated:
            verdict = vision_check(raw, phrase, STORY_CONTEXT.get(story, ""), caller=vision_caller,
                                   spend=lambda usd: _add_cost(history, usd, "vision"))
            if verdict and not verdict["ok"]:
                print(f"[SCENE] vision check: hero {verdict['subject']}/10, cue {verdict['cue']}/10 - regenerating")
                if not best or verdict["subject"] > best[0]:
                    best = (verdict["subject"], raw, model, prompt, combo)
                continue
        result = _finish_scene(raw, model, prompt, combo, hint, tag, label, logo_bytes, logo_entry, out_dir, slug,
                               history, recent_hashes, retry_ok=attempt == 0)
        if result == "retry":
            continue
        return result
    if best:                                      # nothing passed: keep the closest product image
        _, raw, model, prompt, combo = best
        return _finish_scene(raw, model, prompt, combo, hint, tag, label, logo_bytes, logo_entry, out_dir, slug,
                             history, recent_hashes, retry_ok=False)
    _save_history(history)
    return None


MAX_VISION_REGENS = 2
VISION_MODEL = MODELS.get("fact_check", "gemini-3.5-flash-lite")
VISION_EST_COST = 0.0004
VISION_MIN_SUBJECT = 6
VISION_MIN_CUE = 4


def _add_cost(h: Dict, usd: float, what: str) -> None:
    """Extra text / vision calls count against SCENE_MONTHLY_BUDGET_USD too (logged)."""
    sp = h.setdefault("spend", {})
    k = _month_key()
    sp[k] = round(float(sp.get(k, 0.0)) + float(usd), 5)
    extra = h.setdefault("extra_calls", {}).setdefault(k, {})
    extra[what] = int(extra.get(what, 0)) + 1
    print(f"[SCENE] {what} call ~${usd:.4f}; image budget used this month ${month_spend(h):.2f}")


def scene_sector(profile_sector: Optional[str], phrase: str = "") -> Optional[str]:
    """Scene sector for a profile: alias of its free-text sector, else the keyword map over the phrase."""
    s = (profile_sector or "").lower()
    if s in SECTOR_SCENES:
        return s
    if s in SECTOR_ALIASES:
        return SECTOR_ALIASES[s]
    for part in s.split("_"):
        if part in SECTOR_ALIASES:
            return SECTOR_ALIASES[part]
    try:
        from media.product_hint import _match_patterns
        found = sorted(_match_patterns(phrase), key=lambda m: m[1])
        return found[0][2] if found else (s or None)
    except Exception:
        return s or None


def vision_check(jpeg: bytes, what: str, cue: str = "", caller=None, spend=None) -> Optional[Dict]:
    """{"ok", "subject", "cue"} from one Gemini vision call, or None when no score is available (no key, error)."""
    if os.getenv("SCENE_VISION_CHECK", "on").lower() in ("off", "0", "false", "no"):
        return None
    prompt = ("Rate this photo from 0 to 10 on two questions. subject: does it clearly show " + what + "? "
              + ("cue: does it also show " + cue + "? " if cue else "")
              + 'Reply with JSON only: {"subject": n, "cue": n}')
    try:
        if caller is None:
            from media.product_hint import _gemini_text_client
            text, _, _ = _gemini_text_client(prompt, VISION_MODEL, 30, json_mode=True, image=jpeg)
        else:
            text = caller(prompt, jpeg)
    except Exception as e:
        print(f"[SCENE] vision check unavailable ({type(e).__name__})")
        return None
    if spend and text is not None:
        spend(VISION_EST_COST)
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
        sub, cu = float(d["subject"]), float(d.get("cue", 10 if not cue else 0))
    except (TypeError, ValueError, KeyError):
        return None
    return {"ok": sub >= VISION_MIN_SUBJECT and (not cue or cu >= VISION_MIN_CUE), "subject": sub, "cue": cu}


def display_name(company: str) -> str:
    n = logo_company_name(company)
    n = re.sub(r"(?i)\b(limited|ltd|pvt|private)\.?$", "", n).strip(" .,&-")
    return re.sub(r"\s+", " ", n)[:30].strip()


STORY_TAG = {"ipo_open": "IPO", "listing_day": "LISTING", "gmp": "GMP", "subscription": "IPO SUBSCRIPTION",
             "allotment": "IPO ALLOTMENT", "merger": "MERGER", "sme": "SME IPO", "regulation": "REGULATION",
             "market_wrap": "MARKET OUTLOOK", "guide": "GUIDE"}
MARKET_TOPICS = [("nifty", "NIFTY"), ("sensex", "SENSEX"), ("bank nifty", "BANK NIFTY"), ("rupee", "RUPEE"),
                 ("gold", "GOLD"), ("crude", "CRUDE OIL"), ("sebi", "SEBI"), ("rbi", "RBI")]


def story_tag(company: str, title: str, story: str, sentiment: str) -> str:
    """Composited label text: 'BLUE ORIGIN · IPO', 'TCS · Q2 RESULTS', 'NIFTY · MARKET OUTLOOK'."""
    if story == "results":
        q = re.search(r"\b(q[1-4])\b", title, re.I)
        tag = f"{q.group(1).upper()} RESULTS" if q else "RESULTS"
    elif story == "stock_move":
        tag = {"POSITIVE": "SHARES UP", "NEGATIVE": "SHARES DOWN"}.get(sentiment, "SHARES")
    else:
        tag = STORY_TAG.get(story, "NEWS")
    name = display_name(company).upper() if company else ""
    if story == "guide":
        return "INVESTOR EDUCATION · GUIDE"
    if not name:
        low = title.lower()
        name = next((t for k, t in sorted(MARKET_TOPICS, key=lambda kv: -len(kv[0])) if k in low), "MARKETS")
        if story not in ("market_wrap", "regulation"):
            tag = "MARKET OUTLOOK" if story in ("stock_move", "ipo_open") else tag
    return f"{name} · {tag}"


def _finish_scene(raw, model, prompt, combo, hint, tag, label, logo_bytes, logo_entry, out_dir, slug, history,
                  recent_hashes, retry_ok):
    desc = describe_image(combo, hint["sector"])
    try:
        jpeg, h = finish_image(raw, label, desc, logo_bytes=logo_bytes, story_tag=tag)
    except Exception as e:
        print(f"[SCENE] could not process image: {e}")
        return None
    closest = min((hamming(h, r) for r in recent_hashes), default=64)
    if closest <= DHASH_MIN_DISTANCE and retry_ok:
        print(f"[SCENE] image too similar to a recent one (distance {closest}), retrying with a new scene")
        return "retry"
    path = out_dir / f"{slug[:70]}-scene.jpg"
    path.write_bytes(jpeg)
    history.setdefault("items", []).append({
        "date": _dt.datetime.now().isoformat(timespec="seconds"), "slug": slug, "model": model,
        "dhash": h, **{k: combo[k] for k in ("story", "sector", "scene_id", "setting", "shot", "light", "style")},
        "product_hint": combo.get("product_hint"), "hint_source": hint["source"], "hint_sector": hint["sector"],
        "hint_confidence": hint.get("confidence"), "logo": bool(logo_entry), "story_tag": tag,
    })
    _save_history(history)
    caption = CAPTION
    if logo_entry:
        caption += f" · Logo: {logo_entry.get('name')} ({logo_entry.get('license')})"
    return {"path": str(path), "alt": desc, "caption": caption, "story_tag": tag,
            "prompt": prompt, "model": model, "combo": combo, "product_hint": hint,
            "logo": ({"company": logo_entry.get("name"), "source_url": logo_entry.get("source_url"),
                      "license": logo_entry.get("license")} if logo_entry else None)}


STORY_LABEL = {
    "listing_day": "IPO listing day", "gmp": "grey market premium", "subscription": "IPO subscription",
    "allotment": "IPO allotment", "ipo_open": "IPO launch", "merger": "merger or acquisition", "results": "quarterly results", "sme": "SME business",
    "market_wrap": "market update", "regulation": "market regulation", "stock_move": "stock market move", "guide": "investor guide",
}


def run_image_test(title: Optional[str] = None) -> int:
    t = title or "Maxwell Engineering Solutions IPO: Price Band, GMP & Analysis"
    print(f"[IMAGE-TEST] Running image provider chain dry-run for: '{t}'")
    out_dir = DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    res = generate_scene_image(t, slug="image-test", out_dir=out_dir)
    if not res or not res.get("path"):
        print("[IMAGE-TEST] AI scene generation returned None. Falling back to 3D plinth / card tier...")
        from media.featured_image import get_or_generate_image
        fb_path = get_or_generate_image(t, "IPOs", slug="image-test", is_ndtv_style=True)
        if fb_path and fb_path.exists():
            res = {"path": str(fb_path), "model": "plinth:ndtv_composite"}
        else:
            print("[IMAGE-TEST] FAILED: No image was generated by any provider or fallback tier.")
            return 1
    p = Path(res["path"])
    size_kb = p.stat().st_size / 1024.0 if p.exists() else 0.0
    dims = "unknown"
    if Image and p.exists():
        try:
            with Image.open(p) as im:
                dims = f"{im.size[0]}x{im.size[1]}"
        except Exception:
            pass
    print("[IMAGE-TEST] SUCCESS")
    print(f"[IMAGE-TEST] image_provider={res.get('model')}")
    print(f"[IMAGE-TEST] File: {p}")
    print(f"[IMAGE-TEST] Dimensions: {dims}")
    print(f"[IMAGE-TEST] File size: {size_kb:.1f} KB")
    return 0


if __name__ == "__main__":  # quick manual test or dry-run
    import sys
    if "--image-test" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--image-test"]
        title_arg = " ".join(args).strip() if args else None
        sys.exit(run_image_test(title_arg))
    t = " ".join(sys.argv[1:]) or "SRIT India IPO opens: price band, GMP and subscription status"
    for i in range(3):
        p, c = build_scene_prompt(t, "", f"demo-{i}")
        print(f"\n--- variant {i} ---\n{p}")
    r = generate_scene_image(t, slug="manual-test")
    print("\nRESULT:", {k: v for k, v in (r or {}).items() if k != "prompt"})
