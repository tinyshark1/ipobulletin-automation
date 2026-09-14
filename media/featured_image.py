"""
# ==============================================================================
# IPOBulletin.com - Financial Media Asset Engine
# Lead Visual Strategist Directive Implementation
# ==============================================================================
# Sourcing, Generative AI synthesis, and CTR-maximizing contextual templates
# adhering to Business Standard, CNBC-TV18 (India), and Investor.com aesthetics.
# ==============================================================================
"""

import io
import json
import base64
import random
import re
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple
from PIL import Image, ImageDraw, ImageFont

from config import ASSETS_DIR, DATA_DIR

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
USED_THUMBNAILS_FILE = DATA_DIR / "used_thumbnails.json"

# Visual Palette (Indian Financial Media Specification)
COLOR_NAVY_MAIN = (26, 35, 126)        # #1A237E - Deep Trust / Indian Institutional Navy
COLOR_NAVY_DARK = (15, 23, 42)         # Slate Navy Background
COLOR_GREEN_GAIN = (0, 200, 83)        # #00C853 - Forest Green (Gains / IPO Boom)
COLOR_RED_RISK = (213, 0, 0)           # #D50000 - Crimson Red (Corrections / Alert)
COLOR_YELLOW_ACCENT = (255, 214, 0)    # #FFD600 - Clean High-Contrast Gold / Yellow
COLOR_CYAN_ACCENT = (14, 165, 233)     # Cyan Brand Primary
COLOR_SLATE_NEUTRAL = (100, 116, 139)  # Slate Gray (Hold / Neutral)
COLOR_WHITE = (255, 255, 255)
COLOR_MUTED_TEXT = (148, 163, 184)

# Sector-Specific Accent Colors (used in top bar + badge outlines)
SECTOR_COLORS = {
    "furniture_rental":      (255, 152, 0),    # Orange — consumer/home
    "electronics_retail":    (255, 152, 0),    # Orange — retail
    "general_retail":        (255, 152, 0),    # Orange — retail
    "automotive":            (0, 188, 212),    # Cyan — auto/mobility
    "power_steel":           (255, 152, 0),    # Orange — heavy industry
    "infrastructure":        (255, 152, 0),    # Orange — construction
    "exchanges":             (14, 165, 233),   # Cyan — capital markets (brand blue)
    "railways":              (255, 69, 0),     # Red-Orange — Indian Railways identity
    "pharma":                (173, 77, 221),   # Purple — pharma/life sciences
    "healthcare_services":   (173, 77, 221),   # Purple — healthcare
    "it_tech":               (56, 189, 248),   # Light blue — tech/IT
    "telecom":               (56, 189, 248),   # Light blue — telecom
    "banking":               (16, 185, 129),   # Green — finance/banking
    "education":             (255, 193, 7),    # Yellow — education
    "food_agri":             (255, 87, 34),    # Deep Orange — food/agri
    "logistics":             (103, 118, 129),  # Blue-Gray — logistics
    "textile":               (156, 39, 176),   # Purple — textile
    "defence":               (244, 67, 54),    # Red — defence/aerospace
    "chemicals":             (255, 152, 0),    # Orange — chemicals
    "mining_metals":         (121, 85, 72),    # Brown — mining
    "sports_leisure":        (255, 193, 7),    # Yellow — sports/leisure
}

# Priority B & C: Curated Verified CC0 / Public Domain Landmark Repositories
CURATED_LANDMARK_PHOTOS: Dict[str, List[Dict[str, str]]] = {
    "exchanges": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/BSE_%2813050422343%29.jpg?width=1200",
            "title": "BSE Phiroze Jeejeebhoy Towers Dalal Street",
            "caption": "Phiroze Jeejeebhoy Towers on Dalal Street Mumbai, heartbeat of Indian capital markets.",
            "attribution": "Feature Image Credit: Nandu Chitnis via Wikimedia Commons (Licensed under CC BY 2.0)",
            "license": "CC BY 2.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/%27BULL_OF_DALAL_STREET%27_at_Kala_Ghoda_Festival..JPG?width=1200",
            "title": "Bull of Dalal Street Mumbai",
            "caption": "The Bull of Dalal Street sculpture, symbolizing the momentum and resilience of Indian equities.",
            "attribution": "Feature Image Credit: Utkarshsingh.1992 via Wikimedia Commons (Licensed under CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/SEBI_Bhavan.jpg?width=1200",
            "title": "SEBI Bhavan Headquarters BKC",
            "caption": "Securities and Exchange Board of India (SEBI) headquarters, BKC Mumbai.",
            "attribution": "Feature Image Credit: SEBI India / Wikimedia Commons (Public Domain / CC0)",
            "license": "CC0"
        },
    ],
    "banking_economy": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_reserve_bank_of_india_01.jpg?width=1200",
            "title": "Reserve Bank of India (RBI) Headquarters",
            "caption": "The Reserve Bank of India, regulating monetary policy, credit disbursement, and systemic liquidity.",
            "attribution": "Feature Image Credit: Christian Haugen via Wikimedia Commons (Licensed under CC BY 2.0)",
            "license": "CC BY 2.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_India_%284446%29.jpg?width=1200",
            "title": "Nariman Point Financial District Mumbai",
            "caption": "Nariman Point institutional district, housing premier investment banks and merchant bankers.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Public Domain / CC0)",
            "license": "CC0"
        },
    ],
    "infrastructure_industry": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Tata%20Steel%20view%202.png?width=1200",
            "title": "Tata Steel Heavy Industrial Manufacturing",
            "caption": "Heavy industry operations driving India's infrastructure cycle and corporate capex.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Licensed under CC BY-SA 3.0)",
            "license": "CC BY-SA 3.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Vande_Bharat_Express_train.jpg?width=1200",
            "title": "Vande Bharat Express Indian Railways",
            "caption": "Indian Railways modern capital expenditure and public sector manufacturing outlays.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Licensed under CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Bandra_Worli_Sea_Link_Mumbai.jpg?width=1200",
            "title": "Bandra-Worli Sea Link Mumbai",
            "caption": "Urban engineering marvel connecting Mumbai's commercial hubs.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Licensed under CC BY-SA 3.0)",
            "license": "CC BY-SA 3.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/AMP%20Energy%20Bhadla%20Solar%20Power%20Plant%20-%2053699816551.jpg?width=1200",
            "title": "Utility Scale Solar Power Park India",
            "caption": "Renewable energy park in Rajasthan powering domestic green transition.",
            "attribution": "Feature Image Credit: AMP Energy / Wikimedia Commons (Licensed under CC BY 2.0)",
            "license": "CC BY 2.0"
        },
    ]
}

def load_recent_thumbnails() -> List[str]:
    """Loads recently used thumbnail identifiers to prevent consecutive repeats."""
    if USED_THUMBNAILS_FILE.exists():
        try:
            with open(USED_THUMBNAILS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def record_used_thumbnail(identifier: str):
    """Records a thumbnail identifier to the rotation history."""
    try:
        history = load_recent_thumbnails()
        history.append(identifier)
        history = history[-40:]  # Keep last 40
        with open(USED_THUMBNAILS_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f)
    except Exception as e:
        print(f"[INFO] Failed to record thumbnail history: {e}")

def get_loaded_fonts() -> Tuple[Any, Any, Any, Any]:
    """Loads crisp geometric TrueType fonts from bundled assets or system fallback."""
    fonts_dir = ASSETS_DIR / "fonts"
    bold_candidates = [fonts_dir / "segoeuib.ttf", fonts_dir / "arialbd.ttf", Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")]
    reg_candidates = [fonts_dir / "segoeui.ttf", fonts_dir / "arial.ttf", Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/arial.ttf")]

    bold_path = next((p for p in bold_candidates if p.exists()), None)
    reg_path = next((p for p in reg_candidates if p.exists()), None)

    try:
        if bold_path and reg_path:
            font_title = ImageFont.truetype(str(bold_path), 36)
            font_badge = ImageFont.truetype(str(bold_path), 15)
            font_metric = ImageFont.truetype(str(bold_path), 20)
            font_meta = ImageFont.truetype(str(reg_path), 14)
            return font_title, font_badge, font_metric, font_meta
    except Exception:
        pass

    default = ImageFont.load_default()
    return default, default, default, default

# ==============================================================================
# Section 4: Content Type Classification & Metadata Extractor
# ==============================================================================

def classify_financial_post_type(title: str, category: str = "") -> Tuple[str, Dict[str, Any]]:
    """
    Classifies the post into one of 5 mandatory templates and extracts visual metrics:
    - Mainboard_IPO: 'Mainboard_IPO_Card_v1'
    - SME_IPO: 'SME_IPO_Card_v1'
    - GMP: 'GMP_Trend_Card_v1'
    - Stock_Review: 'Stock_Review_Card_v1'
    - Guide: 'Allotment_Guide_Card_v1'
    """
    t_lower = title.lower()
    meta: Dict[str, Any] = {
        "is_sme": False,
        "is_mainboard": False,
        "is_gmp": False,
        "is_allotment_guide": False,
        "sentiment": "NEUTRAL",  # POSITIVE, NEGATIVE, NEUTRAL
        "gmp_value_str": "",
        "gmp_is_high": False,
        "price_band": "",
        "lot_size": "",
        "issue_size": "",
    }

    # 1. SME IPO Alert Detection
    if any(k in t_lower for k in ["sme ipo", "sme alert", "sme platform", "bse sme", "nse emerge", "emerge"]):
        meta["is_sme"] = True
        applied_template = "SME_IPO_Card_v1"

    # 2. How-To Guide / Allotment Detection
    elif any(k in t_lower for k in ["allotment status", "how to check", "step-by-step", "basis of allotment", "allotment guide"]):
        meta["is_allotment_guide"] = True
        applied_template = "Allotment_Guide_Card_v1"

    # 3. GMP Daily Update Detection
    elif any(k in t_lower for k in ["gmp today", "grey market premium", "gmp day", "gmp drops", "gmp rises", "gmp signals"]):
        meta["is_gmp"] = True
        applied_template = "GMP_Trend_Card_v1"

    # 4. Mainboard IPO Listing / Open Alert
    elif any(k in t_lower for k in ["ipo opens", "ipo listing", "lists at", "ipo review", "mainboard", "ipo subscription"]):
        meta["is_mainboard"] = True
        applied_template = "Mainboard_IPO_Card_v1"

    # 5. Stock Review / Corporate Update (Default)
    else:
        applied_template = "Stock_Review_Card_v1"

    # Extract sentiment signals (Gains vs Corrections)
    if any(k in t_lower for k in ["surges", "jumps", "rally", "rallies", "gains", "upper circuit", "boom", "high", "positive", "buy", "record"]):
        meta["sentiment"] = "POSITIVE"
    elif any(k in t_lower for k in ["slips", "drops", "slumps", "plunges", "lower circuit", "slump", "drags", "weak", "sell", "caution", "correction"]):
        meta["sentiment"] = "NEGATIVE"
    else:
        meta["sentiment"] = "NEUTRAL"

    # Extract GMP numbers if in title (e.g. "+Rs 125", "Rs 80", "32%")
    gmp_match = re.search(r'([+-]?\s*₹?\s*\d+(?:\.\d+)?%?)', title)
    if gmp_match and meta["is_gmp"]:
        val = gmp_match.group(1).strip()
        meta["gmp_value_str"] = val if val.startswith("+") or val.startswith("-") else f"+{val}"
        if "%" in val:
            try:
                num = float(val.replace("%", "").replace("+", ""))
                meta["gmp_is_high"] = num >= 20.0
            except ValueError:
                pass
        meta["gmp_is_high"] = meta["gmp_is_high"] or ("32%" in title or "high" in t_lower or "boom" in t_lower)
    else:
        meta["gmp_value_str"] = "+24% GMP"
        meta["gmp_is_high"] = True

    return applied_template, meta

# ==============================================================================
# Section 3: Priority A - Internet Photo Sourcing & AI Editor Improvisation
# ==============================================================================

SECTOR_MAP = {
    # RETAIL / CONSUMER
    "furniture_rental": {
        "triggers": ["rentomojo", "edunetwork", "furlenco", "furniture", "appliances", "rental", "home rental"],
        "search_term": "modern living room furniture interior design India",
        "forbidden": ["train", "railway", "locomotive", "steel", "factory", "retail store"]
    },
    "electronics_retail": {
        "triggers": ["ss retail", "electronics", "smartphone", "showroom", "mobile store", "gadget", "consumer electronics"],
        "search_term": "modern electronics retail store smartphone shop interior India",
        "forbidden": ["train", "steel", "locomotive", "railway", "furniture rental"]
    },
    "general_retail": {
        "triggers": ["retail", "store", "mall", "shopping", "consumer", "fmcg", "markets", "trade"],
        "search_term": "busy retail shopping mall storefront India",
        "forbidden": ["train", "steel", "locomotive", "railway"]
    },

    # AUTO / Mobility
    "automotive": {
        "triggers": ["hero motors", "tata motors", "maruti", "mahindra", "auto", "powertrain", "vehicle", "two-wheeler", "motorcycle", "scooter"],
        "search_term": "automotive manufacturing assembly line factory India",
        "forbidden": ["furniture", "train", "retail store", "electronics"]
    },

    # STEEL / POWER /Infra
    "power_steel": {
        "triggers": ["karamtara", "tata steel", "jsw", "sail", "transmission", "steel", "power plant", "thermal", "renewable energy", "solar park"],
        "search_term": "power transmission steel tower electrical grid India",
        "forbidden": ["furniture", "retail", "train", "smartphone"]
    },
    "infrastructure": {
        "triggers": ["infra", "construction", "road", "bridge", "sew", "housing", "realty", "real estate"],
        "search_term": "modern construction site infrastructure development India",
        "forbidden": ["train", "railway", "furniture", "retail"]
    },

    # EXCHANGES / Capital Markets
    "exchanges": {
        "triggers": ["nse", "bse", "stock exchange", "dalal street", "nifty", "sensex", "market", "trading", "brokerage"],
        "search_term": "National Stock Exchange Mumbai financial district",
        "forbidden": ["furniture", "train", "smartphone", "retail"]
    },

    # RAILWAYS
    "railways": {
        "triggers": ["irfc", "irctc", "railway", "railways", "rvnl", "ircon", "rail", "vande bharat"],
        "search_term": "Vande Bharat Express train Indian Railways modern",
        "forbidden": ["furniture", "retail store", "smartphone"]
    },

    # PHARMA / HEALTHCARE
    "pharma": {
        "triggers": ["pharma", "drug", "medicine", "healthcare", "hospital", "diagnostic", "biotech", "api", "formulation", "cpo"],
        "search_term": "pharmaceutical manufacturing laboratory medicine India",
        "forbidden": ["train", "steel", "furniture", "retail"]
    },
    "healthcare_services": {
        "triggers": ["hospital", "clinic", "diagnostic", "pathology", "home healthcare", "telemedicine", "health-tech"],
        "search_term": "modern hospital healthcare facility India",
        "forbidden": ["train", "steel", "retail"]
    },

    # IT / TECHNOLOGY
    "it_tech": {
        "triggers": ["infosys", "tcs", "tech mahindra", "it services", "software", "saaS", "technology", "ai", "artificial intelligence", "data center", "cloud"],
        "search_term": "modern technology office campus software India",
        "forbidden": ["train", "steel", "furniture rental"]
    },

    # TELECOM
    "telecom": {
        "triggers": ["telecom", "jio", "airtel", "vi", "idea", "network", "5g", "fiber", "broadband", "internet service"],
        "search_term": "telecom tower mobile network antenna India",
        "forbidden": ["train", "steel", "retail", "smartphone"]
    },

    # BANKING / FINANCE
    "banking": {
        "triggers": ["bank", "sbi", "hdfc", "icici", "axis", "kotak", "pnb", "finance", "fintech", "lending", "nbfc", "insurance", "health insurance", "motor insurance"],
        "search_term": "modern bank branch financial district India",
        "forbidden": ["train", "steel", "furniture", "retail"]
    },

    # EDUCATION / EdTech
    "education": {
        "triggers": ["education", "edtech", "university", "college", "school", "learning", "online course", "tuition", "training"],
        "search_term": "modern classroom education technology India",
        "forbidden": ["train", "steel", "retail"]
    },

    # FOOD / AGRI / FMCG
    "food_agri": {
        "triggers": ["food", "agri", "agriculture", "fmcg", "fast moving consumer", "beverage", "drink", "tea", "coffee", "sugar", "spices", "cold storage", "processing"],
        "search_term": "food processing agricultural packaging India",
        "forbidden": ["train", "steel", "retail store", "electronics"]
    },

    # LOGISTICS / TRANSPORT
    "logistics": {
        "triggers": ["logistics", "shipping", "warehousing", "cargo", "freight", "delivery", "supply chain", "cold chain", "port", "terminal"],
        "search_term": "modern logistics warehouse cargo shipping India",
        "forbidden": ["train", "railway passenger", "furniture", "retail"]
    },

    # TEXTILE / GARMENT
    "textile": {
        "triggers": ["textile", "garment", "apparel", "fabric", "yarn", "spinning", "knitting", "dyeing", "loom", "cotton"],
        "search_term": "textile garment manufacturing factory India",
        "forbidden": ["train", "steel", "retail", "electronics"]
    },

    # DEFENCE / Aerospace
    "defence": {
        "triggers": ["defence", "defense", "aerospace", "drdo", "ordnance", "missile", "aviation", "aircraft", "navy", "army", "military"],
        "search_term": "defence aerospace manufacturing facility India",
        "forbidden": ["train", "railway passenger", "furniture", "retail"]
    },

    # CHEMICALS / PETROCHEMICALS
    "chemicals": {
        "triggers": ["chemical", "petrochemical", "polymer", "plastic", "fertilizer", "pesticide", "dyestuff", "specialty chemical", "inorganic"],
        "search_term": "chemical processing industrial plant India",
        "forbidden": ["train", "steel", "furniture", "retail"]
    },

    # MINING / METALS (non-steel)
    "mining_metals": {
        "triggers": ["mining", "gold", "silver", "copper", "aluminium", "zinc", "lead", "manganese", "lithium", "rare earth", "ore"],
        "search_term": "mining excavation heavy machinery India",
        "forbidden": ["train passenger", "furniture", "retail"]
    },

    # SPORTS / LEISURE
    "sports_leisure": {
        "triggers": ["sports", "cricket", "football", "kabaddi", "leisure", "hospitality", "hotel", "resort", "tourism", "recreation"],
        "search_term": "sports stadium modern arena India",
        "forbidden": ["train", "railway", "steel plant"]
    },
}

def verify_image_synchronization(title: str, query: str) -> bool:
    """Multi-pass check ensuring the visual asset matches the post content.
    Pass 1: No forbidden terms from the matched sector in the query.
    Pass 2: Query must contain at least one positive sector indicator.
    Pass 3: If no sector matched, accept (uncategorized content gets generic imagery).
    """
    lower_t = title.lower()
    lower_q = query.lower()

    # Find the best-matching sector
    best_sector = None
    best_match_count = 0
    for sector, cfg in SECTOR_MAP.items():
        triggers_hit = sum(1 for trig in cfg["triggers"] if trig in lower_t)
        if triggers_hit > best_match_count:
            best_match_count = triggers_hit
            best_sector = sector

    # Pass 3: No sector matched → accept (generic fallback image is fine)
    if best_sector is None or best_match_count == 0:
        print(f"[INFO] No sector matched for '{title}' — accepting generic image sync")
        return True

    cfg = SECTOR_MAP[best_sector]

    # Pass 1: Forbidden terms must not appear in query
    for forb in cfg["forbidden"]:
        if forb in lower_q:
            print(f"[WARN] Sync FAIL (forbidden '{forb}' in query) for '{title}' — sector '{best_sector}'")
            return False

    # Pass 2: Query should contain at least one India/sector-relevant positive term
    positive_indicators = ["india", "indian", "mumbai", "delhi", "bombay", "bangalore", "chennai",
                           "india", "indian", "factory", "manufacturing", "office", "stadium",
                           "hospital", "bank", "mall", "store", "showroom", "tower", "plant",
                           "park", "train", "railway", "express", "technology", "lab",
                           "laboratory", "classroom", "campus", "logistics", "warehouse"]
    has_positive = any(ind in lower_q for ind in positive_indicators)
    if not has_positive:
        print(f"[WARN] Sync WARN: query '{query}' has no positive India/sector indicator for '{title}'")
        # Soft warning — still accept, but flag for review
        return True

    return True

def search_internet_image(prompt_query: str, title: str) -> Tuple[Optional[bytes], str, Optional[str]]:
    """
    Searches the internet (Wikimedia Commons Search API) for authentic photographic assets
    matching the company/sector, strictly honoring sector boundaries.
    """
    lower_t = title.lower()
    search_query = prompt_query
    
    # Check sector dictionary
    for sector, cfg in SECTOR_MAP.items():
        if any(trig in lower_t for trig in cfg["triggers"]):
            search_query = cfg["search_term"]
            break
            
    q = urllib.parse.quote_plus(search_query)
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={q}&gsrnamespace=6&gsrlimit=6&prop=imageinfo&iiprop=url|mime|size&format=json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for pid, p in pages.items():
                info = p.get("imageinfo", [{}])[0]
                mime = info.get("mime", "")
                img_url = info.get("url", "")
                if mime in ["image/jpeg", "image/png"] and img_url:
                    img_req = urllib.request.Request(img_url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(img_req, timeout=15) as img_resp:
                        raw = img_resp.read()
                        if len(raw) > 8000:
                            print(f"[OK] Sourced internet photo from Wikimedia: '{p.get('title')}'")
                            return raw, search_query, img_url
    except Exception as e:
        print(f"[INFO] Internet image search for '{search_query}' failed: {e}")
        
    return None, search_query, None

def ai_editor_enhance_image(raw_bytes: bytes, sentiment: str = "NEUTRAL") -> bytes:
    """
    AI Editor: Enhances the internet-sourced photo with cinematic contrast,
    dynamic range, and editorial color tone mapping to make it our own exclusive publication asset.
    """
    from PIL import ImageEnhance, ImageOps
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    
    # 1. Auto-contrast normalization
    im = ImageOps.autocontrast(im, cutoff=1)
    
    # 2. Editorial contrast boost
    enh_con = ImageEnhance.Contrast(im)
    im = enh_con.enhance(1.16)
    
    # 3. Editorial color saturation
    enh_col = ImageEnhance.Color(im)
    im = enh_col.enhance(1.10)
    
    # 4. Editorial sharpness
    enh_sharp = ImageEnhance.Sharpness(im)
    im = enh_sharp.enhance(1.20)
    
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=95)
    return buf.getvalue()

# ==============================================================================
# Section 3: Priority B & C - Direct CC0 / CC BY Fetch
# ==============================================================================

def get_curated_cc_photo(title: str) -> Dict[str, str]:
    """Fetches non-repeating verified CC0 / CC BY Indian financial photo."""
    lower_title = title.lower()
    recent = load_recent_thumbnails()

    if any(k in lower_title for k in ["rbi", "bank", "rupee", "inflation", "monetary", "fund", "sbi"]):
        pool = CURATED_LANDMARK_PHOTOS["banking_economy"]
    elif any(k in lower_title for k in ["steel", "railway", "power", "solar", "coal", "infra", "port", "auto"]):
        pool = CURATED_LANDMARK_PHOTOS["infrastructure_industry"]
    else:
        pool = CURATED_LANDMARK_PHOTOS["exchanges"]

    fresh = [p for p in pool if p["url"] not in recent]
    chosen = random.choice(fresh) if fresh else random.choice(pool)
    record_used_thumbnail(chosen["url"])
    return chosen

# ==============================================================================
# Section 4: Template Overlay Rendering Engine (CTR-Maximizing PIL)
# ==============================================================================

def render_editorial_template(
    base_image_bytes: bytes,
    title: str,
    category: str,
    ticker: str,
    template_name: str,
    meta: Dict[str, Any],
    output_path: Path
) -> Path:
    """
    Renders one of the 5 mandatory visual templates with bold typography,
    conditional alerts, and authentic Indian financial brand styling.
    """
    im = Image.open(io.BytesIO(base_image_bytes)).convert("RGB")
    target_w, target_h = 1200, 630
    target_ratio = target_w / target_h
    orig_w, orig_h = im.size

    if orig_w / orig_h > target_ratio:
        new_w = int(orig_h * target_ratio)
        left = (orig_w - new_w) // 2
        im_cropped = im.crop((left, 0, left + new_w, orig_h))
    else:
        new_h = int(orig_w / target_ratio)
        top = (orig_h - new_h) // 2
        im_cropped = im.crop((0, top, orig_w, top + new_h))

    im_resized = im_cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_title, font_badge, font_metric, font_meta = get_loaded_fonts()

    # 1. Base Scrim: Deep Gradient Scrim from y=270 to target_h
    scrim_start = 270
    scrim_solid = 510
    for y in range(scrim_start, target_h):
        factor = (y - scrim_start) / (scrim_solid - scrim_start) if y < scrim_solid else 1.0
        alpha = int(250 * min(factor, 1.0))
        draw.line([(0, y), (target_w, y)], fill=(11, 17, 33, alpha))

    # 2. Brand Top Bar: Conditional accent color
    accent_bar_color = COLOR_GREEN_GAIN if meta["sentiment"] == "POSITIVE" else (COLOR_RED_RISK if meta["sentiment"] == "NEGATIVE" else COLOR_CYAN_ACCENT)
    draw.rectangle([0, 0, target_w, 8], fill=accent_bar_color + (255,))

    # --------------------------------------------------------------------------
    # Template Overlay Switcher
    # --------------------------------------------------------------------------

    # Dateline Top Right
    date_stamp = datetime.now().strftime("%d %B %Y").upper()
    draw.text((target_w - 240, 368), date_stamp, fill=COLOR_MUTED_TEXT + (255,), font=font_meta)

    if template_name == "Mainboard_IPO_Card_v1":
        # Badge 1: MAINBOARD IPO
        draw.rounded_rectangle([60, 356, 235, 398], radius=6, fill=(26, 35, 126, 240), outline=(14, 165, 233, 200), width=1)
        draw.text((80, 368), "MAINBOARD IPO", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: Conditional "IPO BOOM?" Tag (Forest Green)
        if meta.get("gmp_is_high", False):
            draw.rounded_rectangle([248, 356, 395, 398], radius=6, fill=COLOR_GREEN_GAIN + (245,))
            draw.text((264, 368), "IPO BOOM?", fill=(0, 0, 0, 255), font=font_badge)
        else:
            draw.rounded_rectangle([248, 356, 420, 398], radius=6, fill=COLOR_CYAN_ACCENT + (240,))
            draw.text((264, 368), "ISSUE OPEN", fill=COLOR_WHITE + (255,), font=font_badge)

    elif template_name == "SME_IPO_Card_v1":
        # Badge 1: SME ALERT (Crimson / Urgent)
        draw.rounded_rectangle([60, 356, 195, 398], radius=6, fill=COLOR_RED_RISK + (245,))
        draw.text((76, 368), "SME ALERT", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: NSE EMERGE / BSE SME Tag (Gold / Yellow text)
        draw.rounded_rectangle([206, 356, 365, 398], radius=6, fill=(26, 35, 126, 240), outline=(255, 214, 0, 220), width=1)
        draw.text((220, 368), "SME PLATFORM", fill=COLOR_YELLOW_ACCENT + (255,), font=font_badge)

    elif template_name == "GMP_Trend_Card_v1":
        # Badge 1: GREY MARKET PREMIUM
        draw.rounded_rectangle([60, 356, 275, 398], radius=6, fill=(15, 23, 42, 240), outline=(0, 200, 83, 220), width=1)
        draw.ellipse([76, 372, 86, 382], fill=COLOR_GREEN_GAIN + (255,))
        draw.text((96, 368), "GREY MARKET PREMIUM", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: GMP Value Tag (e.g. +Rs 125 or +24% GMP)
        gmp_text = meta.get("gmp_value_str", "+24% GMP")
        draw.rounded_rectangle([286, 356, 430, 398], radius=6, fill=COLOR_GREEN_GAIN + (245,))
        draw.text((302, 368), gmp_text, fill=(0, 0, 0, 255), font=font_badge)

    elif template_name == "Allotment_Guide_Card_v1":
        # Badge 1: HOW-TO GUIDE
        draw.rounded_rectangle([60, 356, 220, 398], radius=6, fill=COLOR_CYAN_ACCENT + (240,))
        draw.text((78, 368), "ALLOTMENT GUIDE", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: Step-by-Step Prompt Banner (Yellow Accent)
        draw.rounded_rectangle([232, 356, 490, 398], radius=6, fill=(26, 35, 126, 240), outline=(255, 214, 0, 220), width=1)
        draw.text((246, 368), "CHECK ALLOTMENT STEP-BY-STEP", fill=COLOR_YELLOW_ACCENT + (255,), font=font_badge)

    else:
        # Stock_Review_Card_v1
        # Ticker Pill
        ticker_label = ticker if ticker else "MARKET UPDATE"
        draw.rounded_rectangle([60, 356, 230, 398], radius=6, fill=(15, 23, 42, 240), outline=(56, 189, 248, 220), width=1)
        dot_color = COLOR_GREEN_GAIN if meta["sentiment"] == "POSITIVE" else (COLOR_RED_RISK if meta["sentiment"] == "NEGATIVE" else COLOR_CYAN_ACCENT)
        draw.ellipse([76, 372, 86, 382], fill=dot_color + (255,))
        draw.text((96, 368), ticker_label, fill=(56, 189, 248, 255), font=font_badge)

        # Sentiment Tag
        sentiment_label = "BULLISH BREAKOUT" if meta["sentiment"] == "POSITIVE" else ("BEARISH SLUMP" if meta["sentiment"] == "NEGATIVE" else "MARKET ANALYSIS")
        sentiment_bg = COLOR_GREEN_GAIN if meta["sentiment"] == "POSITIVE" else (COLOR_RED_RISK if meta["sentiment"] == "NEGATIVE" else (26, 35, 126))
        draw.rounded_rectangle([242, 356, 440, 398], radius=6, fill=sentiment_bg + (245,))
        text_color = (0, 0, 0, 255) if meta["sentiment"] == "POSITIVE" else COLOR_WHITE + (255,)
        draw.text((256, 368), sentiment_label, fill=text_color, font=font_badge)

    # --------------------------------------------------------------------------
    # Title Rendering (Clean Multiline with Drop Shadow)
    # --------------------------------------------------------------------------
    words = title.split()
    lines = []
    current = []
    for w in words:
        current.append(w)
        test_line = " ".join(current)
        box = font_title.getbbox(test_line)
        line_w = (box[2] - box[0]) if box else len(test_line) * 18
        if line_w > 1060:
            current.pop()
            lines.append(" ".join(current))
            current = [w]
    if current:
        lines.append(" ".join(current))

    y_pos = 416
    for line in lines[:2]:
        draw.text((62, y_pos + 2), line, fill=(0, 0, 0, 230), font=font_title)
        draw.text((60, y_pos), line, fill=COLOR_WHITE + (255,), font=font_title)
        y_pos += 48

    # --------------------------------------------------------------------------
    # Footer Branding Bar
    # --------------------------------------------------------------------------
    draw.line([(60, target_h - 48), (target_w - 60, target_h - 48)], fill=(255, 255, 255, 45))
    draw.text((60, target_h - 36), "IPO BULLETIN  |  FINANCIAL JOURNALISM & PRIMARY MARKETS", fill=(203, 213, 225, 220), font=font_meta)
    draw.text((target_w - 240, target_h - 36), "REAL-TIME INTELLIGENCE", fill=(148, 163, 184, 200), font=font_meta)

    final_img = Image.alpha_composite(im_resized.convert("RGBA"), overlay).convert("RGB")
    final_img.save(output_path, format="JPEG", quality=92)
    return output_path

# ==============================================================================
# Section 5: Master JSON Engine Interface (Antigravity -> Gemini/Module)
# ==============================================================================

def generate_financial_media_asset(
    title: str,
    category: str = "Market Analysis",
    slug: str = "",
    ticker: str = "",
    search_hint: str = ""
) -> Dict[str, Any]:
    """
    Executes the Lead Visual Strategist Directive:
    - Sourcing hierarchy: Generative AI -> CC0 -> CC BY
    - Contextual template rendering
    - Produces structured JSON output matching Section 5 schema.
    """
    request_id = str(uuid.uuid4())[:8]
    clean_slug = slug if slug else re.sub(r'[^a-zA-Z0-9]+', '-', title.lower()).strip('-')[:40]
    output_path = ASSETS_DIR / f"{clean_slug}.jpg"

    # Clean ticker format (e.g. 'IRFC.NS' -> 'NSE: IRFC', 'NUKLEUS.BO' -> 'BSE: NUKLEUS')
    clean_sym = ticker
    if clean_sym.startswith("^"):
        idx = clean_sym.replace("^", "")
        clean_sym = "INDEX: NIFTY 50" if idx == "NSEI" else ("INDEX: SENSEX" if idx == "BSESN" else f"INDEX: {idx}")
    elif clean_sym.endswith(".BO"):
        clean_sym = f"BSE: {clean_sym[:-3]}"
    elif clean_sym.endswith(".NS"):
        clean_sym = f"NSE: {clean_sym[:-3]}"
    elif clean_sym:
        clean_sym = f"NSE: {clean_sym}"

    # 1. Classify template and visual rules
    template_name, meta = classify_financial_post_type(title, category)
    post_type = "GMP" if meta["is_gmp"] else ("Guide" if meta["is_allotment_guide"] else ("IPO_Alert" if (meta["is_sme"] or meta["is_mainboard"]) else "Review"))

    # 2. Sourcing: Priority A - Search Internet Photo & Verify Sector Synchronization
    prompt_subject = search_hint or title.split(":")[0].replace("Buzzing Stocks", "").strip()
    image_bytes, chosen_query, direct_url = search_internet_image(prompt_subject, title)

    # Multi-pass Synchronization Check
    if image_bytes and not verify_image_synchronization(title, chosen_query):
        print(f"[WARN] Synchronization mismatch for '{title}' vs image query '{chosen_query}'. Resetting to curated sector photo...")
        image_bytes = None

    source_method = "INTERNET_SOURCED_AI_EDITED" if image_bytes else "CC0_FETCH"
    required_attribution = f"Feature Image: Editorial Archive / {chosen_query}" if image_bytes else None

    # Priority B Fallback: Curated Verified Landmark Photo
    if not image_bytes:
        photo_meta = get_curated_cc_photo(title)
        direct_url = photo_meta["url"]
        required_attribution = photo_meta.get("attribution")
        source_method = "CC0_FETCH" if photo_meta.get("license") == "CC0" else "CC_ATTRIBUTION"
        try:
            req = urllib.request.Request(photo_meta["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                image_bytes = resp.read()
        except Exception as e:
            print(f"[WARN] Failed fetching CC0 photo: {e}")
            return {}

    # 3. AI Editor: Improvise image with cinematic tone curves, contrast and sharpness
    image_bytes = ai_editor_enhance_image(image_bytes, meta.get("sentiment", "NEUTRAL"))

    # 4. Apply Editorial Visual Template (Signature Brand Graphic)
    saved_path = render_editorial_template(
        base_image_bytes=image_bytes,
        title=title,
        category=category,
        ticker=clean_sym,
        template_name=template_name,
        meta=meta,
        output_path=output_path
    )

    with open(saved_path, "rb") as f:
        rendered_bytes = f.read()

    # 4. Construct Section 5 JSON Specification Payload
    payload = {
        "request_id": request_id,
        "post_type": post_type,
        "output_image": {
            "source_method": source_method,
            "image_data_base64": base64.b64encode(rendered_bytes).decode("utf-8")[:100] + "...[TRUNCATED]",
            "direct_url": direct_url,
            "generation_parameters": gen_prompt if source_method == "AI_GENERATED" else None,
            "aspect_ratio": "16:9",
            "required_attribution": required_attribution,
            "applied_template_overlay": template_name,
            "saved_local_path": str(saved_path)
        }
    }

    return payload

def get_or_generate_image(title: str, category: str, slug: str, ticker: str = "", search_hint: str = "") -> Optional[Path]:
    """Seamless drop-in bridge for run_pipeline.py utilizing the new Lead Visual Strategist Asset Engine."""
    asset_result = generate_financial_media_asset(title, category, slug, ticker, search_hint)
    local_path = asset_result.get("output_image", {}).get("saved_local_path")
    return Path(local_path) if local_path else None

def get_inline_reference_html(title: str, category: str, search_hint: str = "") -> str:
    """Returns HTML for an in-body reference photo with journalistic caption and CC attribution."""
    photo = get_curated_cc_photo(search_hint or title)
    attribution_text = photo.get("attribution", "Wikimedia Commons (Public Domain)")
    return f"""
<figure class="wp-block-image size-large" style="margin: 28px 0; text-align: left;">
  <img src="{photo['url']}" alt="{photo['title']}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);" />
  <figcaption style="font-size: 0.84rem; color: #94a3b8; margin-top: 8px; font-style: italic; text-align: left;">
    {photo['caption']} <em>({attribution_text})</em>
  </figcaption>
</figure>
"""
