"""AI Image Generation, Human-Captured Indian Photography & Stitched Thumbnails Engine."""

import io
import json
import random
import re
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
from config import ASSETS_DIR, DATA_DIR

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
USED_THUMBNAILS_FILE = DATA_DIR / "used_thumbnails.json"

# Curated repository of verified authentic Indian financial landmarks & industry photos
INDIAN_FINANCIAL_PHOTOS: Dict[str, List[Dict[str, str]]] = {
    "railways_psu": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Vande_Bharat_Express_train.jpg?width=1200",
            "title": "Vande Bharat Express Indian Railways",
            "caption": "India's modern railway capital expenditure and PSU infrastructure expansion driving public sector market valuations.",
        },
    ],
    "metals_mining_steel": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Tata%20Steel%20view%202.png?width=1200",
            "title": "Tata Steel Industrial Plant Jamshedpur",
            "caption": "Heavy industry and steel manufacturing operations reflecting India's industrial cycle and domestic infrastructure demand.",
        },
    ],
    "it_tech_hitec": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Hyderabad-HitecCity%20Cyber%20Tower%202002%200023.jpg?width=1200",
            "title": "Cyber Towers HITEC City Hyderabad",
            "caption": "Hyderabad's technology corridor housing top global capability centers and Indian tech giants.",
        },
    ],
    "banking_currency": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_reserve_bank_of_india_01.jpg?width=1200",
            "title": "Reserve Bank of India (RBI) Headquarters Mumbai",
            "caption": "The Reserve Bank of India, regulating monetary policy, systemic liquidity, and banking credit growth.",
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/1000_Indian_Rupee_Currency_Note_signed_by_K._R._Puri_.png?width=1200",
            "title": "Indian Rupee Capital Inflows",
            "caption": "Retail SIP commitments and institutional domestic capital flows anchoring Indian equity markets.",
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Mumbai%2C_India_%284446%29.jpg?width=1200",
            "title": "Nariman Point Financial Skyline Mumbai",
            "caption": "Mumbai's historic Nariman Point institutional district, home to leading merchant bankers and brokerage desks.",
        },
    ],
    "auto_manufacturing": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Bandra_Worli_Sea_Link_Mumbai.jpg?width=1200",
            "title": "Indian Urban & Industrial Transport Infrastructure",
            "caption": "Expressway and logistics infrastructure supporting automobile supply chains and commercial transport.",
        },
    ],
    "pharma_healthcare": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Hyderabad-HitecCity%20Cyber%20Tower%202002%200023.jpg?width=1200",
            "title": "Life Sciences & Technology Park India",
            "caption": "Modern formulation laboratories and API manufacturing centers driving pharmaceutical exports.",
        },
    ],
    "energy_infrastructure": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Bandra_Worli_Sea_Link_Mumbai.jpg?width=1200",
            "title": "Bandra-Worli Sea Link Mumbai",
            "caption": "Urban infrastructure marvel connecting Mumbai's commercial hubs, reflecting engineering capital expenditure.",
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/AMP%20Energy%20Bhadla%20Solar%20Power%20Plant%20-%2053699816551.jpg?width=1200",
            "title": "Utility Scale Solar Power Park India",
            "caption": "Renewable energy installations supporting India's green transition and power capacity additions.",
        },
    ],
    "exchanges_bse_nse": [
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/BSE_%2813050422343%29.jpg?width=1200",
            "title": "BSE Phiroze Jeejeebhoy Towers Sunset",
            "caption": "The historic 29-storey Phiroze Jeejeebhoy Towers on Dalal Street, Mumbai, the heartbeat of Indian capital markets.",
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/%27BULL_OF_DALAL_STREET%27_at_Kala_Ghoda_Festival..JPG?width=1200",
            "title": "The Bull of Dalal Street Mumbai",
            "caption": "The celebrated Bull sculpture symbolizing the enduring growth and resilience of Indian equities.",
        },
        {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/SEBI_Bhavan.jpg?width=1200",
            "title": "SEBI Bhavan Headquarters BKC",
            "caption": "Securities and Exchange Board of India (SEBI) headquarters, safeguarding investor interests and capital market integrity.",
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
        history = history[-30:]  # Keep last 30
        with open(USED_THUMBNAILS_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f)
    except Exception as e:
        print(f"[INFO] Failed to record thumbnail history: {e}")

def generate_ai_financial_photo(prompt_query: str) -> Optional[bytes]:
    """
    Generates an authentic, human-captured-style financial documentary photo
    specifically for the company, stock, or story using high-speed Flux/Turbo AI.
    """
    # Clean query to avoid breaking URL
    clean_query = re.sub(r'[^a-zA-Z0-9\s]', ' ', prompt_query).strip()[:70]
    seed = random.randint(100, 999999)
    ai_prompt = (
        f"Authentic documentary editorial photograph of {clean_query} in India, "
        f"modern Indian corporate or industrial scene, daylight, 35mm lens, "
        f"cinematic photojournalism, realistic human captured, natural lighting, high resolution, no text, no watermark"
    )
    
    # Try turbo model first (5-8s latency)
    encoded_prompt = urllib.parse.quote(ai_prompt)
    url_turbo = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true&model=turbo&seed={seed}"
    req = urllib.request.Request(url_turbo, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = resp.read()
            if len(data) > 10000:
                return data
    except Exception as e:
        print(f"[INFO] Turbo AI generation failed ({e}), trying standard Flux...")

    # Fallback to standard Flux model
    url_flux = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true&seed={seed}"
    req_flux = urllib.request.Request(url_flux, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req_flux, timeout=35) as resp:
            data = resp.read()
            if len(data) > 10000:
                return data
    except Exception as e:
        print(f"[INFO] AI image generation fallback to curated library: {e}")
    return None

def get_relatable_indian_photo(title: str, category_key: str) -> Dict[str, str]:
    """Selects an authentic Indian photo avoiding any recently used images."""
    lower_title = title.lower()
    recent = load_recent_thumbnails()

    pool: List[Dict[str, str]] = []

    # 1. Sector-specific matching
    if any(k in lower_title for k in ["railway", "irfc", "rvnl", "train", "locomotive"]):
        pool = INDIAN_FINANCIAL_PHOTOS["railways_psu"]
    elif any(k in lower_title for k in ["steel", "tata steel", "coal", "mining", "metal", "iron", "nalco", "aluminium"]):
        pool = INDIAN_FINANCIAL_PHOTOS["metals_mining_steel"]
    elif any(k in lower_title for k in ["infy", "infosys", "tcs", "tech", "software", "hcl", "wipro"]):
        pool = INDIAN_FINANCIAL_PHOTOS["it_tech_hitec"]
    elif any(k in lower_title for k in ["bank", "sbi", "hdfc", "icici", "rbi", "rupee", "fund", "pms"]):
        pool = INDIAN_FINANCIAL_PHOTOS["banking_currency"]
    elif any(k in lower_title for k in ["auto", "motor", "hero", "bajaj", "maruti", "two wheeler"]):
        pool = INDIAN_FINANCIAL_PHOTOS["auto_manufacturing"]
    elif any(k in lower_title for k in ["pharma", "usfda", "drug", "wanbury", "rallis", "cipla"]):
        pool = INDIAN_FINANCIAL_PHOTOS["pharma_healthcare"]
    elif any(k in lower_title for k in ["power", "solar", "energy", "port", "infra", "sea link"]):
        pool = INDIAN_FINANCIAL_PHOTOS["energy_infrastructure"]
    elif any(k in lower_title for k in ["nse", "bse", "sensex", "nifty", "dalal street", "sebi", "bull"]):
        pool = INDIAN_FINANCIAL_PHOTOS["exchanges_bse_nse"]
    else:
        # Combined general pool
        pool = [p for cat in INDIAN_FINANCIAL_PHOTOS.values() for p in cat]

    # Filter out recently used URLs
    fresh_candidates = [p for p in pool if p["url"] not in recent]
    if fresh_candidates:
        selected = random.choice(fresh_candidates)
    else:
        selected = random.choice(pool)

    record_used_thumbnail(selected["url"])
    return selected

def create_stitched_editorial_thumbnail(
    image_bytes: bytes,
    article_title: str,
    category_name: str,
    ticker_display: str,
    output_path: Path
) -> Optional[Path]:
    """Stitches editorial branding, stock ticker badge, current dateline, and title with HD typography."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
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

        # Scrim with deep smooth gradient from y=280 to target_h
        scrim_start = 280
        scrim_solid = 520
        for y in range(scrim_start, target_h):
            if y < scrim_solid:
                factor = (y - scrim_start) / (scrim_solid - scrim_start)
                alpha = int(248 * factor)
            else:
                alpha = 248
            draw.line([(0, y), (target_w, y)], fill=(9, 13, 22, alpha))

        # Brand top cyan bar
        draw.rectangle([0, 0, target_w, 8], fill=(14, 165, 233, 255))

        # Load crisp TrueType fonts (bundled in assets/fonts or system)
        fonts_dir = ASSETS_DIR / "fonts"
        bold_font_path = fonts_dir / "segoeuib.ttf" if (fonts_dir / "segoeuib.ttf").exists() else fonts_dir / "arialbd.ttf"
        reg_font_path = fonts_dir / "segoeui.ttf" if (fonts_dir / "segoeui.ttf").exists() else fonts_dir / "arial.ttf"

        try:
            if bold_font_path.exists():
                font_title = ImageFont.truetype(str(bold_font_path), 36)
                font_badge = ImageFont.truetype(str(bold_font_path), 15)
                font_date = ImageFont.truetype(str(bold_font_path), 15)
                font_footer = ImageFont.truetype(str(reg_font_path), 14)
            else:
                font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 36)
                font_badge = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
                font_date = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
                font_footer = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
        except Exception:
            try:
                font_title = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
                font_badge = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 15)
                font_date = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 15)
                font_footer = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
            except Exception:
                font_title = font_badge = font_date = font_footer = ImageFont.load_default()

        # 1. Ticker Badge Pill
        ticker_label = ticker_display if ticker_display else "MARKET UPDATE"
        # Measure badge width
        ticker_bbox = font_badge.getbbox(ticker_label)
        ticker_text_w = (ticker_bbox[2] - ticker_bbox[0]) if ticker_bbox else 100
        pill_w = ticker_text_w + 50
        draw.rounded_rectangle([60, 360, 60 + pill_w, 402], radius=6, fill=(15, 23, 42, 235), outline=(56, 189, 248, 220), width=1)
        # Green live dot
        draw.ellipse([74, 376, 84, 386], fill=(34, 197, 94, 255))
        draw.text((92, 372), ticker_label, fill=(56, 189, 248, 255), font=font_badge)

        # 2. Category Badge
        cat_bbox = font_badge.getbbox(category_name.upper())
        cat_text_w = (cat_bbox[2] - cat_bbox[0]) if cat_bbox else 120
        cat_pill_x = 70 + pill_w + 10
        cat_pill_w = cat_text_w + 28
        draw.rounded_rectangle([cat_pill_x, 360, cat_pill_x + cat_pill_w, 402], radius=6, fill=(14, 165, 233, 240))
        draw.text((cat_pill_x + 14, 372), category_name.upper(), fill=(255, 255, 255, 255), font=font_badge)

        # 3. Current dateline
        date_stamp = datetime.now().strftime("%d %B %Y").upper()
        draw.text((target_w - 240, 372), date_stamp, fill=(148, 163, 184, 255), font=font_date)

        # 4. Left-aligned multiline title
        words = article_title.split()
        lines = []
        current = []
        for w in words:
            current.append(w)
            test_line = " ".join(current)
            line_box = font_title.getbbox(test_line)
            line_w = (line_box[2] - line_box[0]) if line_box else len(test_line) * 18
            if line_w > 1060:
                current.pop()
                lines.append(" ".join(current))
                current = [w]
        if current:
            lines.append(" ".join(current))

        y_pos = 422
        for line in lines[:2]:
            draw.text((62, y_pos + 2), line, fill=(0, 0, 0, 220), font=font_title)
            draw.text((60, y_pos), line, fill=(255, 255, 255, 255), font=font_title)
            y_pos += 48

        # 5. Footer divider and source attribution
        draw.line([(60, target_h - 48), (target_w - 60, target_h - 48)], fill=(255, 255, 255, 45))
        draw.text((60, target_h - 36), "IPO BULLETIN  |  FINANCIAL JOURNALISM & PRIMARY MARKETS", fill=(203, 213, 225, 220), font=font_footer)
        draw.text((target_w - 240, target_h - 36), "REAL-TIME INTELLIGENCE", fill=(148, 163, 184, 200), font=font_footer)

        final_img = Image.alpha_composite(im_resized.convert("RGBA"), overlay).convert("RGB")
        final_img.save(output_path, format="JPEG", quality=92)
        return output_path

    except Exception as e:
        print(f"[WARN] Error creating stitched thumbnail: {e}")
        return None

def get_or_generate_image(title: str, category: str, slug: str, ticker: str = "", search_hint: str = "") -> Optional[Path]:
    """Master entry point: generates unique AI financial image or rotates fresh photo, stitching branding."""
    output_filename = f"{slug[:40]}.jpg"
    output_path = ASSETS_DIR / output_filename

    # Clean ticker string (e.g. 'IRFC.NS' -> 'NSE: IRFC', 'NUKLEUS.BO' -> 'BSE: NUKLEUS')
    if ticker.startswith("^"):
        idx_name = ticker.replace("^", "")
        if idx_name == "NSEI":
            ticker_display = "INDEX: NIFTY 50"
        elif idx_name == "BSESN":
            ticker_display = "INDEX: SENSEX"
        elif idx_name == "NSEBANK":
            ticker_display = "INDEX: BANK NIFTY"
        else:
            ticker_display = f"INDEX: {idx_name}"
    elif ticker.endswith(".BO"):
        ticker_display = f"BSE: {ticker[:-3]}"
    elif ticker.endswith(".NS"):
        ticker_display = f"NSE: {ticker[:-3]}"
    elif ticker:
        ticker_display = f"NSE: {ticker}"
    else:
        ticker_display = "MARKET UPDATE"

    # 1. Try AI Image Generation tailored to the stock/company
    prompt_subject = search_hint or title.split(":")[0].replace("Buzzing Stocks", "").strip()
    image_bytes = generate_ai_financial_photo(prompt_subject)

    # 2. If AI offline/timeout, fetch non-repeating curated Indian photo
    if not image_bytes:
        photo_info = get_relatable_indian_photo(title, category.lower())
        try:
            req = urllib.request.Request(photo_info["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=12) as resp:
                image_bytes = resp.read()
        except Exception as e:
            print(f"[WARN] Failed fetching fallback photo: {e}")
            return None

    return create_stitched_editorial_thumbnail(image_bytes, title, category, ticker_display, output_path)

def get_inline_reference_html(title: str, category: str, search_hint: str = "") -> str:
    """Returns HTML for an in-body reference photo with descriptive journalistic caption."""
    photo = get_relatable_indian_photo(search_hint or title, category.lower())
    return f"""
<figure class="wp-block-image size-large" style="margin: 28px 0; text-align: left;">
  <img src="{photo['url']}" alt="{photo['title']}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);" />
  <figcaption style="font-size: 0.84rem; color: #94a3b8; margin-top: 8px; font-style: italic; text-align: left;">
    {photo['caption']} <em>(Documentary Reference Photo: Wikimedia Commons / Indian Financial Media)</em>
  </figcaption>
</figure>
"""
