"""
NDTV Profit-Style 3D Sector Plinth & Photorealistic Landscape Engine for IPO Bulletin.
Produces cinematic, hyper-realistic physical industry composites with 3D concrete/stone logo plinths.
Strictly zero burned-in headline text to guarantee 100% legibility on feeds, mobile, and Discover.
"""

import io
import re
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Tuple, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import sys
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

TARGET_W, TARGET_H = 1200, 630
USER_AGENT = "IPOBulletinMediaBot/1.0 (https://ipobulletin.com; editorial@ipobulletin.com)"

from media.ai_image_generator import fetch_company_logo, generate_pollinations_image, generate_gemini_image
from media.featured_image import load_font_at_size

# Cinematic, photorealistic sector scene prompts (mirroring NDTV Profit's physical landscape style)
SECTOR_SCENE_PROMPTS = {
    "power_steel": (
        "Cinematic photorealistic landscape of Indian power generation infrastructure, "
        "massive hydroelectric dam spillway with rushing white water, cooling towers with gentle steam plume, "
        "wind turbines and solar panel arrays across green hills with high-voltage electrical transmission towers, "
        "clear blue sky with light clouds, realistic documentary editorial photography, 8k, photorealistic"
    ),
    "automotive": (
        "Cinematic photorealistic automotive industry landscape, high-tech robotic vehicle manufacturing assembly plant, "
        "modern high-speed automotive proving ground test track, futuristic electric vehicle charging hub under bright daylight, "
        "8k editorial documentary photography, photorealistic"
    ),
    "exchanges": (
        "Cinematic photorealistic Indian financial district, iconic Mumbai Dalal Street stock exchange towers, "
        "futuristic glass skyscrapers with reflections, institutional financial architecture under crisp morning sunlight, "
        "8k documentary photography, photorealistic"
    ),
    "banking": (
        "Cinematic photorealistic financial capital district, modern glass bank headquarters, "
        "state-of-the-art fintech campus and digital financial center under clear blue sky, "
        "8k editorial photography, photorealistic"
    ),
    "railways": (
        "Cinematic photorealistic Indian infrastructure transport corridor, high-speed Vande Bharat train tracks, "
        "modern electric freight corridor rail network crossing massive suspension bridges, container freight logistics hub, "
        "8k documentary photography, photorealistic"
    ),
    "defence": (
        "Cinematic photorealistic defense and aerospace engineering facility, modern military aviation hangar, "
        "naval shipyard dry-dock with naval vessels, radar surveillance tracking installation, "
        "8k photorealistic documentary photography"
    ),
    "pharma": (
        "Cinematic photorealistic pharmaceutical research facility, state-of-the-art sterile biotechnology cleanroom laboratory, "
        "automated medicine packaging robotics, modern glass research and development campus, "
        "8k ultra-detailed documentary photography"
    ),
    "it_tech": (
        "Cinematic photorealistic technology park campus, cutting-edge semiconductor fabrication cleanroom, "
        "optical fiber data center architecture, modern glass tech offices, "
        "8k editorial photography, photorealistic"
    ),
    "oil": (
        "Cinematic photorealistic energy landscape, massive offshore deep-sea oil drilling platform in ocean waters, "
        "modern petroleum refinery distillation towers and storage tanks against atmospheric twilight sky, "
        "8k documentary photography"
    ),
    "general_retail": (
        "Cinematic photorealistic modern industrial facility, futuristic smart manufacturing architecture with solar rooftop, "
        "high-tech logistics warehouse park under clear dynamic sky, 8k photorealistic editorial photography"
    )
}

# Top sector peers for multi-plinth comparisons (when story covers broader industry themes)
SECTOR_PEERS = {
    "power_steel": ["Adani Energy", "NTPC", "Tata Power", "JSW Energy"],
    "automotive": ["Tata Motors", "Mahindra", "Maruti Suzuki", "Hyundai"],
    "banking": ["HDFC Bank", "State Bank of India", "ICICI Bank", "Axis Bank"],
    "it_tech": ["TCS", "Infosys", "Wipro", "HCL Tech"],
    "defence": ["HAL", "BEL", "Mazagon Dock", "BHEL"],
    "railways": ["IRFC", "RVNL", "RailTel", "IRCON"],
    "pharma": ["Sun Pharma", "Dr Reddy", "Cipla", "Lupin"],
    "oil": ["Reliance", "ONGC", "IOCL", "BPCL"],
    "exchanges": ["NSE", "BSE", "MCX", "SEBI"],
}

def create_3d_concrete_plinth(width: int, height: int, logo_bytes: Optional[bytes] = None, label: str = "",
                              logo_box_out: Optional[list] = None) -> Image.Image:
    """Renders an NDTV-style 3D concrete / limestone plinth with official logo or crisp typography.
    The logo is only scaled (identification size, see media/logo_policy.py), never altered.
    When a logo is placed, its box (relative to the returned image) is appended to logo_box_out."""
    top_h = 18  # 3D perspective depth for top plane
    block_img = Image.new("RGBA", (width, height + top_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(block_img)

    # 1. Top face (3D perspective plane)
    top_poly = [
        (8, top_h),
        (22, 0),
        (width - 22, 0),
        (width - 8, top_h)
    ]
    draw.polygon(top_poly, fill=(244, 247, 251, 255))
    draw.line([(22, 0), (width - 22, 0)], fill=(255, 255, 255, 230), width=2)

    # 2. Front face (Concrete/Stone block)
    front_rect = [8, top_h, width - 8, top_h + height]
    draw.rectangle(front_rect, fill=(234, 238, 243, 255))
    
    # Realistic chamfered borders
    draw.line([(8, top_h), (width - 8, top_h)], fill=(255, 255, 255, 220), width=2)
    draw.line([(8, top_h), (8, top_h + height)], fill=(205, 213, 222, 255), width=2)
    draw.line([(width - 8, top_h), (width - 8, top_h + height)], fill=(175, 184, 196, 255), width=2)
    draw.line([(8, top_h + height), (width - 8, top_h + height)], fill=(145, 154, 168, 255), width=2)

    # 3. Embed Logo
    has_logo = False
    if logo_bytes:
        try:
            from media.logo_policy import scale_logo
            l_im = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
            l_im = scale_logo(l_im, TARGET_W, TARGET_H,
                              max_w_frac=min(0.14, (width - 44) / TARGET_W),
                              max_h_frac=min(0.12, (height - 34) / TARGET_H))
            lx = (width - l_im.width) // 2
            ly = top_h + (height - l_im.height) // 2
            block_img.alpha_composite(l_im, (lx, ly))
            if logo_box_out is not None:
                logo_box_out.append((lx, ly, lx + l_im.width, ly + l_im.height))
            has_logo = True
        except Exception:
            has_logo = False

    # 4. Wordmark Fallback
    if not has_logo and label:
        words = label.upper().split()
        clean_label = " ".join(words[:4])
        font_size = 22 if len(clean_label) <= 14 else (18 if len(clean_label) <= 22 else 15)
        font_main = load_font_at_size(font_size, bold=True)
        
        # Split into 2 lines if needed
        if len(clean_label) > 15 and len(words) >= 2:
            mid = len(words) // 2
            line1 = " ".join(words[:mid])
            line2 = " ".join(words[mid:])
            draw.text((width // 2, top_h + height // 2 - 12), line1, fill=(15, 23, 42), font=font_main, anchor="mm")
            draw.text((width // 2, top_h + height // 2 + 14), line2, fill=(15, 23, 42), font=font_main, anchor="mm")
        else:
            draw.text((width // 2, top_h + height // 2), clean_label, fill=(15, 23, 42), font=font_main, anchor="mm")

    return block_img

def generate_ndtv_plinth_composite(
    company_name: str,
    title: str,
    sector: str = "general_retail",
    sentiment: str = "NEUTRAL",
    layout_out: Optional[dict] = None,
) -> Tuple[Optional[bytes], str, Optional[str]]:
    """
    Generates a full NDTV Profit-style featured image:
    1. Realistic sector landscape backdrop (top 65%).
    2. Grounded 3D concrete logo plinths in lower foreground.
    3. Attribution caption: 'Source: AI Generated / IPO Bulletin Intelligence'.
    """
    from content.dedup import is_entity_match

    # 1. Determine companies to feature on the plinths
    t_lower = title.lower()
    is_sector_story = any(k in t_lower for k in [
        "sector", "stocks", "peers", "industry", "rally", "surge", "deburs", "debuts",
        "market watch", "power", "defense", "railway", "banking", "oil", "pharma"
    ])
    
    companies = []
    if company_name and len(company_name) >= 3 and company_name.lower() not in ["stock market", "market analysis", "buzzing stocks"]:
        companies.append(company_name)

    if is_sector_story and sector in SECTOR_PEERS:
        for p in SECTOR_PEERS[sector]:
            if not any(is_entity_match(p, c) for c in companies):
                companies.append(p)
            if len(companies) >= 4:
                break
    elif not companies:
        companies = SECTOR_PEERS.get(sector, ["Dalal Street", "NSE", "BSE", "SEBI"])[:4]

    # Limit to max 4 plinths
    companies = companies[:4]

    # 2. Fetch or generate photorealistic sector landscape
    prompt = SECTOR_SCENE_PROMPTS.get(sector, SECTOR_SCENE_PROMPTS["general_retail"])
    bg_bytes = generate_pollinations_image(prompt)
    if not bg_bytes:
        bg_bytes = generate_gemini_image(prompt)
    
    if not bg_bytes:
        # Resilient fallback: curated landmark photo or procedural financial backdrop
        try:
            from media.featured_image import get_curated_cc_photo, generate_procedural_financial_backdrop
            photo_meta = get_curated_cc_photo(title)
            if photo_meta and photo_meta.get("url"):
                req = urllib.request.Request(photo_meta["url"], headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    bg_bytes = resp.read()
            if not bg_bytes:
                bg_bytes = generate_procedural_financial_backdrop(sector)
        except Exception:
            from media.featured_image import generate_procedural_financial_backdrop
            bg_bytes = generate_procedural_financial_backdrop(sector)

    if not bg_bytes:
        return None, "Landscape generation failed", None

    try:
        im = Image.open(io.BytesIO(bg_bytes)).convert("RGBA").resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)
    except Exception as e:
        print(f"[NDTV_PLINTH] Failed opening backdrop image: {e}")
        return None, "Invalid image data", None

    # 3. Create rugged foreground embankment (dark gravel / rocky terrain)
    scrim = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    for y in range(410, TARGET_H):
        alpha = int(225 * ((y - 410) / (TARGET_H - 410.0)))
        sdraw.line([(0, y), (TARGET_W, y)], fill=(18, 22, 28, alpha))
    im = Image.alpha_composite(im, scrim)

    # 4. Compute plinth block dimensions & spacing
    n = len(companies)
    spacing = 18 if n > 2 else 28
    total_padding = 40
    avail_w = TARGET_W - (2 * total_padding) - ((n - 1) * spacing)
    block_w = min(260 if n >= 4 else (340 if n == 3 else (440 if n == 2 else 540)), avail_w // n)
    block_h = 160 if n >= 4 else (175 if n == 3 else 190)
    total_blocks_w = (n * block_w) + ((n - 1) * spacing)
    start_x = (TARGET_W - total_blocks_w) // 2
    base_y = TARGET_H - block_h - 40

    primary_logo_url = None
    logo_boxes = []

    # 5. Render and composite each 3D concrete plinth
    for i, comp in enumerate(companies):
        bx = start_x + (i * (block_w + spacing))
        
        logo_res = fetch_company_logo(comp)
        l_bytes = logo_res[0] if logo_res else None
        if i == 0 and logo_res:
            primary_logo_url = logo_res[1]

        placed = []
        plinth = create_3d_concrete_plinth(block_w, block_h, logo_bytes=l_bytes, label=comp, logo_box_out=placed)
        logo_boxes += [(bx + b[0], base_y + b[1], bx + b[2], base_y + b[3]) for b in placed]

        # Soft ground contact shadow
        shadow = Image.new("RGBA", (block_w + 30, 40), (0, 0, 0, 0))
        sh_draw = ImageDraw.Draw(shadow)
        sh_draw.ellipse([5, 5, block_w + 25, 35], fill=(0, 0, 0, 165))
        shadow = shadow.filter(ImageFilter.GaussianBlur(8))
        im.alpha_composite(shadow, (bx - 15, base_y + block_h - 12))

        # Composite block onto terrain
        im.alpha_composite(plinth, (bx, base_y))

    # 6. Branding: AI label, IPO BULLETIN pill in a corner clear of every logo (no tile over logos)
    final_rgb = im.convert("RGB")
    embed_xmp = None
    try:
        from media.branding import apply_branding
        from media.scene_image_engine import embed_xmp
        final_rgb, layout = apply_branding(final_rgb, ai_label="AI-generated illustration", logo_boxes=logo_boxes)
        layout["logos"] = logo_boxes
        if layout_out is not None:
            layout_out.update(layout)
    except Exception as e:
        print(f"[NDTV_PLINTH] Branding failed: {e}")

    buf = io.BytesIO()
    final_rgb.save(buf, format="JPEG", quality=92, optimize=True)
    out_bytes = buf.getvalue()
    if embed_xmp:
        out_bytes = embed_xmp(out_bytes, f"IPO Bulletin AI Editorial illustration - {title[:120]}")
    return out_bytes, f"NDTV-Style 3D Sector Plinth ({', '.join(companies)})", primary_logo_url

if __name__ == "__main__":
    print("Testing NDTV Plinth Engine...")
    b, desc, url = generate_ndtv_plinth_composite("NTPC Green Energy", "Power Sector Boom: Top 4 Utilities in Focus", "power_steel")
    if b:
        out = Path("data/test_ndtv_engine_output.jpg")
        out.write_bytes(b)
        print(f"[OK] Generated: {out} ({desc})")
