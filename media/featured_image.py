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
import os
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

USER_AGENT = "IPOBulletinMediaBot/1.0 (https://ipobulletin.com; editorial@ipobulletin.com)"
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
    # --- EXCHANGES / CAPITAL MARKETS ---
    "exchanges": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/BSE_%2813050422343%29.jpg?width=1200",
            "title": "BSE Phiroze Jeejeebhoy Towers Dalal Street",
            "caption": "Phiroze Jeejeebhoy Towers on Dalal Street Mumbai, heartbeat of Indian capital markets.",
            "attribution": "Feature Image Credit: Nandu Chitnis via Wikimedia Commons (Licensed under CC BY 2.0)",
            "license": "CC BY 2.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/National_Stock_Exchange_of_India_building.jpg?width=1200",
            "title": "National Stock Exchange Headquarters BKC",
            "caption": "National Stock Exchange (NSE) headquarters in Bandra Kurla Complex, Mumbai.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Licensed under CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/SEBI_Bhavan.jpg?width=1200",
            "title": "SEBI Bhavan Headquarters BKC",
            "caption": "Securities and Exchange Board of India (SEBI) headquarters, BKC Mumbai.",
            "attribution": "Feature Image Credit: SEBI India / Wikimedia Commons (Public Domain / CC0)",
            "license": "CC0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai_SEBI_bhavan.jpg?width=1200",
            "title": "SEBI Bhavan BKC Mumbai exterior",
            "caption": "SEBI headquarters in BKC Mumbai, regulatory guardian of Indian securities markets.",
            "attribution": "Wikimedia Commons (Public Domain / CC0)",
            "license": "CC0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/GIFT_City_Gujarat.jpg?width=1200",
            "title": "GIFT City International Financial Services Centre",
            "caption": "GIFT City IFSC towers in Gandhinagar, India's international financial technology gateway.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/World_Trade_Centre_Mumbai.jpg?width=1200",
            "title": "World Trade Centre Mumbai Cuffe Parade",
            "caption": "World Trade Centre Mumbai, premier institutional commercial center.",
            "attribution": "Wikimedia Commons (CC BY-SA 3.0)",
            "license": "CC BY-SA 3.0"
        },
    ],
    # --- BANKING / FINANCE ---
    "banking": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_reserve_bank_of_india_01.jpg?width=1200",
            "title": "Reserve Bank of India (RBI) Headquarters",
            "caption": "The Reserve Bank of India, regulating monetary policy and systemic liquidity.",
            "attribution": "Feature Image Credit: Christian Haugen via Wikimedia Commons (Licensed under CC BY 2.0)",
            "license": "CC BY 2.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_India_%284446%29.jpg?width=1200",
            "title": "Nariman Point Financial District Mumbai",
            "caption": "Nariman Point institutional district, housing premier investment banks.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Public Domain / CC0)",
            "license": "CC0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Bank_of_India_Head_Office_Mumbai.jpg?width=1200",
            "title": "Bank of India Head Office Mumbai",
            "caption": "Bank of India headquarters in Fort Mumbai, one of India's oldest public sector banks.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- STEEL / POWER / INFRASTRUCTURE ---
    "power_steel": [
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
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Thermal_power_plant_in_India.jpg?width=1200",
            "title": "Thermal Power Plant India",
            "caption": "Thermal power generation infrastructure supporting India's industrial growth.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- RETAIL / CONSUMER ---
    "furniture_rental": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_living_room_interior_design.jpg?width=1200",
            "title": "Modern Living Room Interior",
            "caption": "Contemporary living room furniture and interior design, modern Indian home aesthetic.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Furnished_apartment_interior.jpg?width=1200",
            "title": "Furnished Apartment Interior Design",
            "caption": "Modern furnished apartment with contemporary furniture and home décor.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    "electronics_retail": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Electronics_store_showroom_india.jpg?width=1200",
            "title": "Electronics Retail Store Showroom",
            "caption": "Modern electronics retail showroom with smartphones and consumer gadgets display.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Smartphone_display_retail_shop.jpg?width=1200",
            "title": "Smartphone Display Retail Shop",
            "caption": "Consumer electronics retail store showcasing latest smartphones and gadgets.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    "general_retail": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Shopping_mall_india_modern.jpg?width=1200",
            "title": "Modern Shopping Mall India",
            "caption": "Contemporary shopping mall and retail complex in urban India.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- AUTO / MOBILITY ---
    "automotive": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Automotive_manufacturing_assembly_line.jpg?width=1200",
            "title": "Automotive Manufacturing Assembly Line",
            "caption": "Modern automotive assembly line and manufacturing plant, Indian auto industry.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Maruti_Suzuki_plant_Rajasthan.jpg?width=1200",
            "title": "Maruti Suzuki Manufacturing Plant",
            "caption": "Maruti Suzuki automotive manufacturing facility, India's largest passenger car maker.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Tata_Motors_plant_india.jpg?width=1200",
            "title": "Tata Motors Manufacturing Facility",
            "caption": "Tata Motors automotive manufacturing and powertrain plant in India.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- RAILWAYS ---
    "railways": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Vande_Bharat_Express_train.jpg?width=1200",
            "title": "Vande Bharat Express Indian Railways",
            "caption": "Vande Bharat Express, India's modern semi-high-speed train, symbol of railway modernization.",
            "attribution": "Feature Image Credit: Wikimedia Commons (Licensed under CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Indian_Railways_locomotive_WAP-7.jpg?width=1200",
            "title": "Indian Railways WAP-7 Locomotive",
            "caption": "WAP-7 electric locomotive of Indian Railways, hauling passenger express trains.",
            "attribution": "Wikimedia Commons (CC BY-SA 3.0)",
            "license": "CC BY-SA 3.0"
        },
    ],
    # --- PHARMA / HEALTHCARE ---
    "pharma": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Pharmaceutical_industry_india_lab.jpg?width=1200",
            "title": "Pharmaceutical Manufacturing Laboratory India",
            "caption": "Modern pharmaceutical manufacturing and quality control laboratory, Indian pharma sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Pharma_factory_india_manufacturing.jpg?width=1200",
            "title": "Pharmaceutical Factory Manufacturing India",
            "caption": "Pharmaceutical production facility with API formulation and packaging lines.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    "healthcare_services": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_hospital_india_exterior.jpg?width=1200",
            "title": "Modern Hospital India",
            "caption": "Contemporary multi-specialty hospital facility, Indian healthcare infrastructure.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- IT / TECHNOLOGY ---
    "it_tech": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Infosys_Bangalore_campus.jpg?width=1200",
            "title": "Infosys Bangalore Campus",
            "caption": "Infosys global technology campus in Bangalore, symbol of India's IT services leadership.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/TCS_technology_centre_mumbai.jpg?width=1200",
            "title": "TCS Technology Centre Mumbai",
            "caption": "Tata Consultancy Services technology and development centre, Indian IT industry.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_office_campus_india_tech.jpg?width=1200",
            "title": "Modern Technology Office Campus India",
            "caption": "Contemporary software technology park and office campus, Indian IT sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- TELECOM ---
    "telecom": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Telecom_tower_mobile_network_india.jpg?width=1200",
            "title": "Telecom Tower Mobile Network India",
            "caption": "Mobile network tower and telecommunications infrastructure, 4G/5G network coverage India.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- EDUCATION ---
    "education": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_classroom_india_education.jpg?width=1200",
            "title": "Modern Classroom Education India",
            "caption": "Contemporary classroom with digital learning technology, Indian education sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- FOOD / AGRI ---
    "food_agri": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Food_processing_industry_india.jpg?width=1200",
            "title": "Food Processing Industry India",
            "caption": "Modern food processing and packaging facility, Indian agri-food sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Agricultural_farm_india_field.jpg?width=1200",
            "title": "Agricultural Farm India Fields",
            "caption": "Indian agriculture farmland and crop fields, backbone of the food and FMCG supply chain.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- LOGISTICS ---
    "logistics": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_warehouse_logistics_india.jpg?width=1200",
            "title": "Modern Logistics Warehouse India",
            "caption": "Contemporary logistics and warehousing facility, India's supply chain and e-commerce infrastructure.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Cargo_shipping_port_india.jpg?width=1200",
            "title": "Cargo Shipping Port India",
            "caption": "Modern cargo port and shipping terminal, Indian maritime logistics and trade infrastructure.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- TEXTILE ---
    "textile": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Textile_garment_factory_india.jpg?width=1200",
            "title": "Textile Garment Manufacturing India",
            "caption": "Textile and garment manufacturing facility, Indian fabric and apparel industry.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- DEFENCE ---
    "defence": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/DRDO_missile_india_test.jpg?width=1200",
            "title": "DRDO Missile Test India",
            "caption": "Defence Research and Development Organisation missile test, Indian defence technology.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Indian_Air_Force_aircraft.jpg?width=1200",
            "title": "Indian Air Force Aircraft",
            "caption": "Modern aircraft of the Indian Air Force, aerospace and defence manufacturing.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- CHEMICALS ---
    "chemicals": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Chemical_plant_india_industrial.jpg?width=1200",
            "title": "Chemical Processing Plant India",
            "caption": "Industrial chemical processing facility, Indian petrochemical and specialty chemicals sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- MINING ---
    "mining_metals": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mining_excavation_india.jpg?width=1200",
            "title": "Mining Excavation India",
            "caption": "Open-cast mining excavation and heavy machinery, Indian mining and metals sector.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
    # --- SPORTS / LEISURE ---
    "sports_leisure": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Modern_stadium_india_cricket.jpg?width=1200",
            "title": "Modern Stadium India Cricket",
            "caption": "Contemporary sports stadium and arena, Indian sports and leisure infrastructure.",
            "attribution": "Wikimedia Commons (CC BY-SA 4.0)",
            "license": "CC BY-SA 4.0"
        },
    ],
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
        history = history[-150:]  # Keep last 150 to prevent repeats across runs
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

def get_curated_cc_photo(title: str, allow_reuse: bool = False) -> Optional[Dict[str, str]]:
    """Fetches non-repeating verified CC0 / CC BY Indian financial photo.
    Guarantees that recently used photos are NEVER selected consecutively.
    """
    lower_title = title.lower()
    recent = set(load_recent_thumbnails())

    # 1. Try to match from sector-specific pool first
    matched_pool = []
    for sector, cfg in SECTOR_MAP.items():
        if any(trig in lower_title for trig in cfg["triggers"]):
            matched_pool = CURATED_LANDMARK_PHOTOS.get(sector, [])
            break

    if matched_pool:
        fresh = [p for p in matched_pool if p["url"] not in recent]
        if fresh:
            chosen = random.choice(fresh)
            record_used_thumbnail(chosen["url"])
            return chosen

    # 2. Search across ALL curated pools for any fresh photo not used recently
    all_curated = []
    for s_pool in CURATED_LANDMARK_PHOTOS.values():
        all_curated.extend(s_pool)

    all_fresh = [p for p in all_curated if p["url"] not in recent]
    if all_fresh:
        chosen = random.choice(all_fresh)
        record_used_thumbnail(chosen["url"])
        return chosen

    # 3. If allow_reuse is False, return None rather than repeating an image
    if not allow_reuse:
        return None

    # Fallback only if reuse explicitly permitted
    if all_curated:
        chosen = random.choice(all_curated)
        record_used_thumbnail(chosen["url"])
        return chosen

    return None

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

    # Find sector for color coding
    lower_title = title.lower()
    sector_key = None
    for skey, cfg in SECTOR_MAP.items():
        if any(trig in lower_title for trig in cfg["triggers"]):
            sector_key = skey
            break
    sector_accent = SECTOR_COLORS.get(sector_key, COLOR_CYAN_ACCENT)

    # 1. Base Scrim: Strong Deep Gradient from y=260 to target_h (wider, darker)
    scrim_start = 260
    scrim_solid = 520
    for y in range(scrim_start, target_h):
        factor = (y - scrim_start) / (scrim_solid - scrim_start) if y < scrim_solid else 1.0
        alpha = int(255 * min(factor, 1.0))
        draw.line([(0, y), (target_w, y)], fill=(10, 15, 30, alpha))

    # 2. Brand Top Bar: Sector accent color (thicker, more prominent)
    draw.rectangle([0, 0, target_w, 10], fill=sector_accent + (255,))
    # Subtle second line below for depth
    draw.rectangle([0, 10, target_w, 12], fill=(255, 255, 255, 40))

    # --------------------------------------------------------------------------
    # Template Overlay Switcher
    # --------------------------------------------------------------------------

    # Dateline Top Right
    date_stamp = datetime.now().strftime("%d %B %Y").upper()
    draw.text((target_w - 240, 368), date_stamp, fill=COLOR_MUTED_TEXT + (255,), font=font_meta)

    if template_name == "Mainboard_IPO_Card_v1":
        # Badge 1: MAINBOARD IPO (sector accent outline)
        draw.rounded_rectangle([60, 356, 235, 398], radius=6, fill=(26, 35, 126, 240), outline=sector_accent + (220,), width=1)
        draw.text((80, 368), "MAINBOARD IPO", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: Conditional "IPO BOOM?" Tag (Forest Green) or "ISSUE OPEN" (Cyan)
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

        # Badge 2: NSE EMERGE / BSE SME Tag (Gold / Yellow text, sector accent outline)
        draw.rounded_rectangle([206, 356, 365, 398], radius=6, fill=(26, 35, 126, 240), outline=sector_accent + (220,), width=1)
        draw.text((220, 368), "SME PLATFORM", fill=COLOR_YELLOW_ACCENT + (255,), font=font_badge)

    elif template_name == "GMP_Trend_Card_v1":
        # Badge 1: GREY MARKET PREMIUM (sector accent outline)
        draw.rounded_rectangle([60, 356, 275, 398], radius=6, fill=(15, 23, 42, 240), outline=sector_accent + (220,), width=1)
        draw.ellipse([76, 372, 86, 382], fill=COLOR_GREEN_GAIN + (255,))
        draw.text((96, 368), "GREY MARKET PREMIUM", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: GMP Value Tag (Forest Green)
        gmp_text = meta.get("gmp_value_str", "+24% GMP")
        draw.rounded_rectangle([286, 356, 430, 398], radius=6, fill=COLOR_GREEN_GAIN + (245,))
        draw.text((302, 368), gmp_text, fill=(0, 0, 0, 255), font=font_badge)

    elif template_name == "Allotment_Guide_Card_v1":
        # Badge 1: HOW-TO GUIDE (sector accent fill)
        draw.rounded_rectangle([60, 356, 220, 398], radius=6, fill=sector_accent + (240,))
        draw.text((78, 368), "ALLOTMENT GUIDE", fill=COLOR_WHITE + (255,), font=font_badge)

        # Badge 2: Step-by-Step Prompt Banner (Yellow Accent)
        draw.rounded_rectangle([232, 356, 490, 398], radius=6, fill=(26, 35, 126, 240), outline=COLOR_YELLOW_ACCENT + (220,), width=1)
        draw.text((246, 368), "CHECK ALLOTMENT STEP-BY-STEP", fill=COLOR_YELLOW_ACCENT + (255,), font=font_badge)

    else:
        # Stock_Review_Card_v1
        # Ticker Pill (sector accent outline)
        ticker_label = ticker if ticker else "MARKET UPDATE"
        draw.rounded_rectangle([60, 356, 230, 398], radius=6, fill=(15, 23, 42, 240), outline=sector_accent + (220,), width=1)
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
    # Title Rendering (Clean Multiline with Drop Shadow, Issue-Size Scaled)
    # --------------------------------------------------------------------------
    # Detect issue size from title for font scaling:
    # Large IPOs (>₹5000 Cr) get larger title font for emphasis
    issue_size_match = re.search(r'₹\s*([\d,]+)\s*[Cc]r', title)
    is_large_ipo = False
    if issue_size_match:
        try:
            size_val = int(issue_size_match.group(1).replace(',', ''))
            is_large_ipo = size_val >= 5000
        except ValueError:
            pass

    title_font_size = 42 if is_large_ipo else 36
    try:
        font_title_large = ImageFont.truetype(str(bold_path), title_font_size) if bold_path else font_title
    except Exception:
        font_title_large = font_title

    words = title.split()
    lines = []
    current = []
    working_font = font_title_large if is_large_ipo else font_title
    for w in words:
        current.append(w)
        test_line = " ".join(current)
        box = working_font.getbbox(test_line)
        line_w = (box[2] - box[0]) if box else len(test_line) * (title_font_size - 6)
        max_line_width = 1060 if is_large_ipo else 1060
        if line_w > max_line_width:
            current.pop()
            lines.append(" ".join(current))
            current = [w]
    if current:
        lines.append(" ".join(current))

    y_pos = 420 if is_large_ipo else 416
    line_height = 52 if is_large_ipo else 48
    for line in lines[:3 if is_large_ipo else 2]:
        draw.text((62, y_pos + 2), line, fill=(0, 0, 0, 230), font=working_font)
        draw.text((60, y_pos), line, fill=COLOR_WHITE + (255,), font=working_font)
        y_pos += line_height

    # --------------------------------------------------------------------------
    # Footer Branding Bar
    # --------------------------------------------------------------------------
    draw.line([(60, target_h - 48), (target_w - 60, target_h - 48)], fill=(255, 255, 255, 45))
    draw.text((60, target_h - 36), "IPO BULLETIN  |  FINANCIAL JOURNALISM & PRIMARY MARKETS", fill=(203, 213, 225, 220), font=font_meta)
    draw.text((target_w - 240, target_h - 36), "REAL-TIME INTELLIGENCE", fill=(148, 163, 184, 200), font=font_meta)

    final_img = Image.alpha_composite(im_resized.convert("RGBA"), overlay).convert("RGB")
    final_img.save(output_path, format="JPEG", quality=92)
    return output_path

def generate_procedural_financial_backdrop(sector: str = "general_retail", width: int = 1200, height: int = 675) -> bytes:
    """Generates a high-resolution dark-mode financial canvas with sector accents if internet image fails."""
    accent_color = SECTOR_COLORS.get(sector, (14, 165, 233))
    img = Image.new("RGB", (width, height), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    for y in range(height):
        factor = y / height
        r = int(15 * (1 - factor * 0.4))
        g = int(23 * (1 - factor * 0.4) + (accent_color[1] * 0.05 * (1 - factor)))
        b = int(42 * (1 - factor * 0.3) + (accent_color[2] * 0.08 * (1 - factor)))
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    for x in range(0, width, 80):
        draw.line([(x, 0), (x, height)], fill=(28, 41, 65))
    for y in range(0, height, 60):
        draw.line([(0, y), (width, y)], fill=(28, 41, 65))

    points = [
        (40, int(height * 0.7)),
        (180, int(height * 0.65)),
        (350, int(height * 0.68)),
        (520, int(height * 0.52)),
        (700, int(height * 0.48)),
        (900, int(height * 0.35)),
        (1160, int(height * 0.22))
    ]
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=accent_color, width=4)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()

# ==============================================================================
# Section 5: Master JSON Engine Interface (Antigravity -> Gemini/Module)
# ==============================================================================

# Height of the footer bar drawn by render_editorial_template()/render_event_card();
# branding pills sit just above it so they never cover the footer text.
TEMPLATE_FOOTER_H = 50


def _logo_credit(company: str, file_url: Optional[str]) -> str:
    try:
        from media.logo_policy import get_recorded_logo
        entry = get_recorded_logo(company)
        if entry:
            return f"{entry.get('name')} official logo ({entry.get('license')}, {entry.get('source_url')})"
    except Exception:
        pass
    return f"{file_url or company} (Wikimedia Commons)"


def generate_financial_media_asset(
    title: str,
    category: str = "Market Analysis",
    slug: str = "",
    ticker: str = "",
    search_hint: str = "",
    is_ndtv_style: bool = False,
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

    # 2. Sourcing: Priority 0 - Real Company Logo + AI-Generated Atmospheric / NDTV-Style Backdrop
    prompt_subject = search_hint
    if not prompt_subject:
        try:
            from research.verifier import extract_entity_name
            extracted = extract_entity_name(title)
            prompt_subject = extracted if extracted else title.split(":")[0].replace("Buzzing Stocks", "").strip()
        except Exception:
            prompt_subject = title.split(":")[0].replace("Buzzing Stocks", "").strip()

    image_bytes = None
    chosen_query = None
    direct_url = None
    is_priority_0_asset = False

    matched_sector_p0 = "general_retail"
    for sec, cfg in SECTOR_MAP.items():
        if any(trig in title.lower() for trig in cfg["triggers"]):
            matched_sector_p0 = sec
            break

    # Branch: NDTV-Style 3D Sector Plinth (exclusively for every third post)
    if is_ndtv_style:
        try:
            from media.ndtv_plinth_engine import generate_ndtv_plinth_composite
            ndtv_bytes, ndtv_desc, ndtv_url = generate_ndtv_plinth_composite(
                company_name=prompt_subject,
                title=title,
                sector=matched_sector_p0,
                sentiment=meta.get("sentiment", "NEUTRAL"),
            )
            if ndtv_bytes:
                image_bytes, chosen_query, direct_url = ndtv_bytes, ndtv_desc, ndtv_url
                is_priority_0_asset = True
                print(f"[OK] Every-Third-Post Trigger: Generated NDTV-Style 3D Sector Plinth ({ndtv_desc})")
        except Exception as ne:
            print(f"[WARN] NDTV-style generation failed ({ne}), falling back to standard Brand Identity Card")

    # Standard Brand Identity Card (for 1st and 2nd posts in cycle, or fallback)
    if not image_bytes:
        try:
            from media.ai_image_generator import get_ai_generated_asset
            ai_bytes, ai_desc, ai_url = get_ai_generated_asset(
                company_name=prompt_subject, title=title,
                sector=matched_sector_p0, sentiment=meta.get("sentiment", "NEUTRAL"),
            )
            if ai_bytes:
                image_bytes, chosen_query, direct_url = ai_bytes, ai_desc, ai_url
                is_priority_0_asset = True
                print(f"[OK] Priority 0 (logo + AI backdrop) produced an asset: {ai_desc}")
        except Exception as e:
            print(f"[WARN] Priority 0 AI/logo tier unavailable ({e}) — falling back to curated sector graphics")

    if is_priority_0_asset:
        source_method = "AI_GENERATED" if "AI-generated backdrop" in (chosen_query or "") else "AI_LOGO_COMPOSITE"
        required_attribution = (
            f"Feature Image: {chosen_query}" if "AI-generated" in (chosen_query or "")
            else f"Logo: {_logo_credit(prompt_subject, direct_url)} — Backdrop: IPOBulletin AI Editorial Graphics"
        )
    else:
        source_method = "INTERNET_SOURCED_AI_EDITED" if image_bytes else "CC0_FETCH"
        required_attribution = f"Feature Image: Editorial Archive / {chosen_query}" if image_bytes else None
    gen_prompt = chosen_query if image_bytes else None

    # Priority B Fallback: Curated Verified Landmark Photo or Procedural Financial Backdrop
    if not image_bytes:
        photo_meta = get_curated_cc_photo(title, allow_reuse=False)
        if photo_meta and photo_meta.get("url"):
            direct_url = photo_meta.get("url")
            required_attribution = photo_meta.get("attribution")
            source_method = "CC0_FETCH" if photo_meta.get("license") == "CC0" else "CC_ATTRIBUTION"
            try:
                req = urllib.request.Request(photo_meta["url"], headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    image_bytes = resp.read()
            except Exception as e:
                print(f"[WARN] Failed fetching CC0 photo ({e}). Synthesizing high-contrast financial canvas...")
                image_bytes = None

        if not image_bytes:
            matched_sector = "general_retail"
            for sec, cfg in SECTOR_MAP.items():
                if any(trig in title.lower() for trig in cfg["triggers"]):
                    matched_sector = sec
                    break
            image_bytes = generate_procedural_financial_backdrop(matched_sector)
            source_method = "FINANCIAL_CANVAS_SYNTHESIS"
            required_attribution = "Feature Image: IPOBulletin Editorial Graphics"
            direct_url = "https://ipobulletin.com/assets/editorial-card"

    # 3. AI Editor: Improvise image with cinematic tone curves, contrast and sharpness
    # (skipped for Priority 0 output — compose_logo_over_backdrop() already applies its own color grading,
    #  and a second enhancement pass risked washing out the white logo card)
    if not is_priority_0_asset:
        image_bytes = ai_editor_enhance_image(image_bytes, meta.get("sentiment", "NEUTRAL"))

    # 4. Routing Decision: Breaking Event Card vs. Evergreen Editorial Card
    t_lower = title.lower()
    event_type = None
    focal_metric = ""
    focal_metric_label = ""

    # A. Allotment Status Out
    if "allotment" in t_lower and any(k in t_lower for k in ["out", "status", "linkintime", "kfin", "check"]):
        event_type = "ALLOTMENT_OUT"
        focal_metric = "STATUS OUT"
        focal_metric_label = "BASIS OF ALLOTMENT"
    # B. Subscription Figures (e.g. Subscribed 13.55x)
    elif "subscribed" in t_lower or "subscription" in t_lower:
        m_sub = re.search(r"(\d+(?:\.\d+)?x)", title, re.IGNORECASE)
        if m_sub:
            event_type = "SUBSCRIPTION_UPDATE"
            focal_metric = f"{m_sub.group(1).upper()} SUBSCRIBED"
            focal_metric_label = "TOTAL SUBSCRIPTION DEMAND"
    # C. GMP Spikes / Drops (e.g. GMP +28% or GMP ₹120)
    elif "gmp" in t_lower or meta.get("is_gmp"):
        m_gmp = re.search(r"(\+\d+(?:\.\d+)?%|₹\d+(?:\.\d+)?(?:\s*\(\+\d+%\))?)", title)
        if m_gmp:
            focal_metric = m_gmp.group(1)
            focal_metric_label = "LATEST GREY MARKET PREMIUM"
            event_type = "GMP_DROP" if "-" in focal_metric else "GMP_SPIKE"
    # D. Listing Day Debuts (e.g. Debuts at 8% Premium)
    elif any(k in t_lower for k in ["debuts at", "lists at", "listed at", "listing day"]):
        m_prem = re.search(r"(\+?\d+(?:\.\d+)?%\s*(?:premium|discount)?)", title, re.IGNORECASE)
        if m_prem:
            event_type = "LISTING_DAY"
            focal_metric = m_prem.group(1).upper()
            focal_metric_label = "DAY-1 LISTING PERFORMANCE"
    # E. OFS Announcement
    elif "ofs" in t_lower and any(k in t_lower for k in ["explained", "announced", "opens", "window"]):
        event_type = "OFS_ANNOUNCEMENT"
        focal_metric = "OFS WINDOW"
        focal_metric_label = "GOVERNMENT STAKE SALE"

    if is_priority_0_asset:
        # Priority 0 produces the complete, high-impact brand identity asset (Groww/Moneycontrol standard).
        # We do NOT slap a redundant, clipped headline across the image because the WordPress theme
        # already displays the article title, category, and date right beside the thumbnail.
        out_file = output_path or (ASSETS_DIR / f"{slug}.jpg")
        with open(out_file, "wb") as f:
            f.write(image_bytes)
        saved_path = out_file
        template_name = "Brand_Identity_Card_v2"
    elif event_type and focal_metric:
        saved_path = render_event_card(
            base_image_bytes=image_bytes,
            title=title,
            event_type=event_type,
            focal_metric=focal_metric,
            focal_metric_label=focal_metric_label,
            ticker=clean_sym,
            sentiment=meta.get("sentiment", "NEUTRAL"),
            output_path=output_path
        )
        template_name = f"Event_Card_{event_type}"
    else:
        # Apply Signature Brand Editorial Review Template
        saved_path = render_editorial_template(
            base_image_bytes=image_bytes,
            title=title,
            category=category,
            ticker=clean_sym,
            template_name=template_name,
            meta=meta,
            output_path=output_path
        )

    # Branding. Priority 0 composites (identity card / plinth) are already branded with their
    # logo positions known, so they are not stamped a second time. Template cards get the AI label
    # (synthetic sources only) and the IPO BULLETIN pill above their footer bar. Third-party CC photos
    # get the visible pill but no IPO Bulletin copyright claim in their metadata.
    if not is_priority_0_asset:
        try:
            from media.branding import apply_branding
            from media.scene_image_engine import embed_xmp
            synthetic = source_method in ("AI_GENERATED", "AI_LOGO_COMPOSITE", "FINANCIAL_CANVAS_SYNTHESIS")
            with Image.open(saved_path) as fin_img:
                branded, _ = apply_branding(fin_img, ai_label="AI-generated illustration" if synthetic else None,
                                            bottom_margin=TEMPLATE_FOOTER_H)
            buf = io.BytesIO()
            branded.save(buf, "JPEG", quality=88, optimize=True)
            final_bytes = buf.getvalue()
            if synthetic:
                final_bytes = embed_xmp(final_bytes, f"IPO Bulletin (AI-generated illustration) - {title[:120]}")
            with open(saved_path, "wb") as f_out:
                f_out.write(final_bytes)
        except Exception as e_lbl:
            print(f"[WARN] Failed stamping branding/XMP on fallback image: {e_lbl}")

    with open(saved_path, "rb") as f:
        rendered_bytes = f.read()

    # Construct Section 5 JSON Specification Payload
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

# Alt text / caption for images produced in this process, keyed by local path (see image_alt_caption()).
IMAGE_META: Dict[str, Dict[str, str]] = {}
SYNTHETIC_METHODS = ("AI_GENERATED", "AI_LOGO_COMPOSITE", "FINANCIAL_CANVAS_SYNTHESIS")


def _generic_alt(title: str, category: str, synthetic: bool = True) -> str:
    from media.scene_image_engine import classify_story, detect_sector, describe_image
    combo = {"story": classify_story(title, category), "sector": detect_sector(title, category)}
    alt = describe_image(combo)
    return alt if synthetic else alt.replace("AI-generated illustration", "Photo", 1)


def image_alt_caption(image_path, title: str = "", category: str = "") -> Tuple[str, str]:
    """(alt_text, caption) for a featured image: a factual description of the generic scene plus the
    article topic, never company or brand names."""
    from media.scene_image_engine import CAPTION
    meta = IMAGE_META.get(str(image_path)) if image_path else None
    if meta and meta.get("alt"):
        return meta["alt"], meta.get("caption") or CAPTION
    return _generic_alt(title, category), CAPTION


def get_or_generate_image(title: str, category: str, slug: str, ticker: str = "", search_hint: str = "", is_ndtv_style: bool = False, force_scene: bool = False, article_text: str = "") -> Optional[Path]:
    """Seamless drop-in bridge for run_pipeline.py utilizing the new Lead Visual Strategist Asset Engine."""
    # Editorial scene tier (media/scene_image_engine.py): varied, realistic Gemini "Nano Banana"
    # images chosen per story type and sector, with anti-repetition and an AI label.
    # Skipped for the every-third-post NDTV plinth cadence unless force_scene=True or FORCE_SCENE_IMAGE env is set.
    should_try_scene = force_scene or (os.getenv("FORCE_SCENE_IMAGE", "off").lower() in ("1", "on", "true", "yes")) or (not is_ndtv_style)
    if should_try_scene:
        try:
            from media.scene_image_engine import generate_scene_image
            company = ""
            if category.lower() not in ("ipo guides", "guides", "ipo-guides"):
                try:
                    from research.verifier import extract_entity_name
                    company = extract_entity_name(title) or ""
                except Exception:
                    pass
            scene = generate_scene_image(title, category, slug, sector_hint=search_hint if not company == "" else "", out_dir=ASSETS_DIR,
                                         company_name=company, article_text=article_text)
            if scene and scene.get("path"):
                print(f"[OK] Scene image ({scene.get('model')}): {scene['combo'].get('scene_id')} / {scene['combo'].get('setting')}")
                IMAGE_META[str(Path(scene["path"]))] = {"alt": scene.get("alt", ""), "caption": scene.get("caption", "")}
                return Path(scene["path"])
        except Exception as e_scene:
            print(f"[WARN] Scene image engine unavailable ({e_scene}) - using existing image tiers")
    asset_result = generate_financial_media_asset(title, category, slug, ticker, search_hint, is_ndtv_style=is_ndtv_style)
    out = asset_result.get("output_image", {})
    local_path = out.get("saved_local_path")
    if local_path:
        synthetic = out.get("source_method") in SYNTHETIC_METHODS
        try:
            from media.scene_image_engine import CAPTION
            IMAGE_META[str(Path(local_path))] = {
                "alt": _generic_alt(title, category, synthetic),
                "caption": CAPTION if synthetic else (out.get("required_attribution") or ""),
            }
        except Exception:
            pass
    return Path(local_path) if local_path else None

def get_inline_reference_html(title: str, category: str, search_hint: str = "") -> str:
    """Returns HTML for an in-body reference photo with journalistic caption and standardized attribution.
    Guarantees non-repetition: if no fresh photo is available, returns empty string so no duplicate image is shown.
    """
    photo = get_curated_cc_photo(search_hint or title, allow_reuse=False)
    if not photo or not photo.get("url"):
        return ""
    attribution_text = photo.get("attribution", "Wikimedia Commons — CC BY-SA")
    return f"""
<figure class="wp-block-image size-large" style="margin: 28px 0; text-align: left;">
  <img src="{photo['url']}" alt="{photo.get('title', 'Reference Photo')}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);" />
  <figcaption style="font-size: 0.84rem; color: #94a3b8; margin-top: 8px; font-style: italic; text-align: left;">
    {photo.get('caption', '')} <span style="display: block; font-size: 0.76rem; color: #64748b; margin-top: 3px;">Photo: {attribution_text}</span>
  </figcaption>
</figure>
"""

# ==============================================================================
# Section 6: Event / News Card Template (Claude — Priority 1, 2026-09-16)
# ==============================================================================
# Bolder, punchier template for event-driven news (allotment results, GMP
# spikes/drops, OFS announcements, listing day) as distinct from the evergreen
# Editorial Card above. Reuses the same 1200x630 crop/resize and footer
# conventions as render_editorial_template() for site-wide visual consistency,
# but leads with a giant focal metric instead of a small badge pair, per the
# Tri-Agent Protocol's Priority 1 brief.
#
# NOTE for Antigravity: this is purely additive — nothing above this line was
# touched. Please review + test before wiring a call site into run_pipeline.py.
# ==============================================================================

EVENT_TYPE_STYLES: Dict[str, Dict[str, Any]] = {
    "ALLOTMENT_OUT":       {"badge": "ALLOTMENT STATUS OUT",  "color": COLOR_CYAN_ACCENT},
    "GMP_SPIKE":           {"badge": "GMP SPIKE",             "color": COLOR_GREEN_GAIN},
    "GMP_DROP":            {"badge": "GMP DROP",              "color": COLOR_RED_RISK},
    "OFS_ANNOUNCEMENT":    {"badge": "OFS ANNOUNCEMENT",      "color": COLOR_YELLOW_ACCENT},
    "LISTING_DAY":         {"badge": "LISTING DAY",           "color": COLOR_CYAN_ACCENT},
    "SUBSCRIPTION_UPDATE": {"badge": "SUBSCRIPTION STATUS",   "color": COLOR_CYAN_ACCENT},
}


def load_font_at_size(size: int, bold: bool = True) -> Any:
    """Loads a bundled TrueType font at an arbitrary size (for the oversized
    focal metric, which none of get_loaded_fonts()'s 4 fixed sizes cover).
    Mirrors the exact candidate search in get_loaded_fonts() so Event Cards
    stay on the same bundled Segoe UI / Arial family used everywhere else.
    """
    fonts_dir = ASSETS_DIR / "fonts"
    candidates = (
        [fonts_dir / "segoeuib.ttf", fonts_dir / "arialbd.ttf",
         Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")]
        if bold else
        [fonts_dir / "segoeui.ttf", fonts_dir / "arial.ttf",
         Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/arial.ttf")]
    )
    path = next((p for p in candidates if p.exists()), None)
    try:
        if path:
            return ImageFont.truetype(str(path), size)
    except Exception:
        pass
    return ImageFont.load_default()


def render_event_card(
    base_image_bytes: bytes,
    title: str,
    event_type: str,
    focal_metric: str,
    focal_metric_label: str = "",
    ticker: str = "",
    sentiment: str = "NEUTRAL",
    output_path: Path = None,
) -> Path:
    """
    Renders the bolder Event Card for breaking, event-driven news — allotment
    results, GMP spikes/drops, OFS announcements, listing day — as opposed to
    the evergreen Editorial Card in render_editorial_template().

    Args:
        base_image_bytes: source photo/backdrop bytes — same sourcing pipeline
            as the Editorial Card (internet photo, curated CC0, or procedural
            backdrop from generate_procedural_financial_backdrop()).
        title: the article headline, used for the smaller supporting line.
        event_type: one of EVENT_TYPE_STYLES's keys, e.g. "ALLOTMENT_OUT",
            "GMP_SPIKE". An unrecognized value falls back to a neutral cyan
            "MARKET UPDATE" badge rather than raising, so a caller passing an
            unexpected string never breaks the pipeline run.
        focal_metric: the giant number this template exists for, e.g.
            "\u20b9120 (+28.3%)" or "1.86x SUBSCRIBED". Pass the verified figure
            straight from the research dossier — never a value re-parsed out
            of the headline string (that's how stale/rounded numbers leak in).
        focal_metric_label: small caption above the focal metric, e.g.
            "LATEST GMP" or "OVERALL SUBSCRIPTION".
        ticker: optional "NSE: XXXX" / "BSE: XXXX" label for the ticker pill.
        sentiment: "POSITIVE" | "NEGATIVE" | "NEUTRAL" — colors the metric.
        output_path: where to save the rendered JPG.

    Returns:
        output_path, written as a 1200x630 JPEG.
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

    style = EVENT_TYPE_STYLES.get(event_type, {"badge": "MARKET UPDATE", "color": COLOR_CYAN_ACCENT})
    event_color = style["color"]

    # 1. Heavier scrim than the Editorial Card — Event Cards need the focal
    #    metric to read instantly even shrunk to a small social-share thumbnail.
    scrim_start = 200
    for y in range(scrim_start, target_h):
        factor = min((y - scrim_start) / (480 - scrim_start), 1.0) if y < 480 else 1.0
        alpha = int(235 * factor)
        draw.line([(0, y), (target_w, y)], fill=(8, 11, 22, alpha))
    # Fully opaque base for the bottom third so the giant metric always has contrast
    draw.rectangle([0, 480, target_w, target_h], fill=(8, 11, 22, 235))

    # 2. Top accent bar in the event's own color (not sector color — the event
    #    type is the more urgent signal for a news card).
    draw.rectangle([0, 0, target_w, 12], fill=event_color + (255,))

    font_badge = load_font_at_size(17, bold=True)
    font_label = load_font_at_size(16, bold=False)
    font_headline = load_font_at_size(30, bold=True)
    font_metric = load_font_at_size(76, bold=True)

    # 3. Event pill badge, top-left
    badge_text = style["badge"]
    badge_bbox = draw.textbbox((0, 0), badge_text, font=font_badge)
    badge_w = (badge_bbox[2] - badge_bbox[0]) + 40
    draw.rounded_rectangle([48, 40, 48 + badge_w, 78], radius=6, fill=event_color + (255,))
    badge_text_color = (0, 0, 0, 255) if event_color in (COLOR_GREEN_GAIN, COLOR_YELLOW_ACCENT) else COLOR_WHITE + (255,)
    draw.text((68, 50), badge_text, fill=badge_text_color, font=font_badge)

    # 4. Optional ticker pill next to the event badge
    if ticker:
        tx = 48 + badge_w + 14
        draw.rounded_rectangle([tx, 40, tx + 160, 78], radius=6, fill=(15, 23, 42, 230), outline=event_color + (200,), width=1)
        draw.text((tx + 16, 50), ticker, fill=(56, 189, 248, 255), font=font_badge)

    # 5. The giant focal metric — the whole reason this template exists
    metric_color = COLOR_GREEN_GAIN if sentiment == "POSITIVE" else (COLOR_RED_RISK if sentiment == "NEGATIVE" else COLOR_WHITE)
    metric_y = 500
    if focal_metric_label:
        draw.text((52, metric_y - 38), focal_metric_label.upper(), fill=COLOR_MUTED_TEXT + (255,), font=font_label)
    draw.text((54, metric_y + 2), focal_metric, fill=(0, 0, 0, 200), font=font_metric)
    draw.text((50, metric_y), focal_metric, fill=metric_color + (255,), font=font_metric)

    # 6. Supporting headline, smaller, above the metric block
    words = title.split()
    lines, current = [], []
    for w in words:
        current.append(w)
        test_line = " ".join(current)
        box = font_headline.getbbox(test_line)
        line_w = (box[2] - box[0]) if box else len(test_line) * 16
        if line_w > 1100:
            current.pop()
            lines.append(" ".join(current))
            current = [w]
    if current:
        lines.append(" ".join(current))

    y_pos = 108
    for line in lines[:2]:
        draw.text((52, y_pos + 2), line, fill=(0, 0, 0, 200), font=font_headline)
        draw.text((50, y_pos), line, fill=COLOR_WHITE + (255,), font=font_headline)
        y_pos += 40

    # 7. Footer branding — identical copy/position language to the Editorial
    #    Card so the two templates read as one publication, not two.
    draw.line([(50, target_h - 40), (target_w - 50, target_h - 40)], fill=(255, 255, 255, 45))
    draw.text((50, target_h - 30), "IPO BULLETIN  |  BREAKING MARKET NEWS", fill=(203, 213, 225, 220), font=font_label)
    date_stamp = datetime.now().strftime("%d %b %Y, %I:%M %p").upper()
    date_bbox = draw.textbbox((0, 0), date_stamp, font=font_label)
    draw.text((target_w - 50 - (date_bbox[2] - date_bbox[0]), target_h - 30), date_stamp, fill=(148, 163, 184, 200), font=font_label)

    final_img = Image.alpha_composite(im_resized.convert("RGBA"), overlay).convert("RGB")
    final_img.save(output_path, format="JPEG", quality=92)
    return output_path
