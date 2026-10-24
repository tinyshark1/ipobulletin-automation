"""
Generate a crisp, high-resolution 1200x675 PNG for the neutral IPO Guides category image.
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "wp-theme" / "ipobulletin-v4" / "assets" / "images" / "category-guides.png"

def generate_guides_png():
    width, height = 1200, 675
    im = Image.new("RGBA", (width, height), (11, 19, 43, 255))
    draw = ImageDraw.Draw(im)

    # 1. Subtle horizontal and vertical grid lines
    grid_color = (51, 65, 85, 60)
    for y in range(0, height, 135):
        draw.line([(0, y), (width, y)], fill=grid_color, width=1)
    for x in range(0, width, 240):
        draw.line([(x, 0), (x, height)], fill=grid_color, width=1)

    # 2. Concentric radial glow circles in center
    cx, cy = 600, 310
    draw.ellipse([cx - 220, cy - 220, cx + 220, cy + 220], fill=(13, 148, 136, 15), outline=(13, 148, 136, 30), width=1)
    draw.ellipse([cx - 160, cy - 160, cx + 160, cy + 160], fill=(13, 148, 136, 25), outline=(20, 184, 166, 60), width=2)
    draw.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=(15, 23, 42, 220), outline=(20, 184, 166, 120), width=2)

    # 3. Knowledge / Book / Educational Guide Schematic
    # Left page & Right page
    draw.polygon([(cx - 80, cy - 45), (cx - 10, cy - 35), (cx - 10, cy + 55), (cx - 80, cy + 45)], fill=(30, 41, 59, 240), outline=(100, 116, 139, 255))
    draw.polygon([(cx + 10, cy - 35), (cx + 80, cy - 45), (cx + 80, cy + 45), (cx + 10, cy + 55)], fill=(30, 41, 59, 240), outline=(100, 116, 139, 255))
    # Center spine
    draw.line([(cx, cy - 40), (cx, cy + 60)], fill=(20, 184, 166, 255), width=3)

    # Page text lines
    line_col = (148, 163, 184, 200)
    for dy in [-20, 0, 20]:
        draw.line([(cx - 65, cy + dy), (cx - 25, cy + dy)], fill=line_col, width=2)
        draw.line([(cx + 25, cy + dy), (cx + 65, cy + dy)], fill=line_col, width=2)

    # 4. Bottom Category Pill Badge
    pill_w, pill_h = 240, 38
    px1, py1 = cx - pill_w // 2, 510
    px2, py2 = px1 + pill_w, py1 + pill_h
    draw.rounded_rectangle([px1, py1, px2, py2], radius=19, fill=(30, 41, 59, 240), outline=(13, 148, 136, 255), width=2)
    draw.ellipse([px1 + 18, py1 + 14, px1 + 28, py1 + 24], fill=(20, 184, 166, 255))

    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    draw.text((px1 + 40, py1 + 9), "IPO GUIDES & ANALYSIS", fill=(241, 245, 249, 255), font=font)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rgb_im = im.convert("RGB")
    rgb_im.save(OUT_PATH, "PNG", optimize=True)
    print(f"Generated {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")

if __name__ == "__main__":
    generate_guides_png()
