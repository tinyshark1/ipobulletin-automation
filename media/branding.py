"""
Visible IPO Bulletin branding for every published image.

* Bottom-left: the "AI-generated illustration" label (AI / synthetic images only).
* Bottom-right: the brand pill "IPO BULLETIN | ipobulletin.com", opaque white text on a
  ~55% black rounded background. If that corner would touch the AI label or a logo, the pill
  moves to the next free corner (top-right, top-left, bottom-left); it is never drawn on a logo.
* Optional faint diagonal tiled "IPO BULLETIN" layer, opacity WATERMARK_TILE_OPACITY
  (default 0.06, 0 disables). Never drawn on images that contain a company logo.
* add_logo_inset(): a small, unmodified official logo on a white rounded card, top-left.

All sizes scale with image width (designed at 1200x675).
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"

BRAND_TEXT = "IPO BULLETIN | ipobulletin.com"
TILE_TEXT = "IPO BULLETIN"
PILL_BG_ALPHA = 140          # ~55% black
PILL_TEXT = (255, 255, 255, 255)
LABEL_BG_ALPHA = 150
DEFAULT_TILE_OPACITY = 0.06
LOGO_INSET_MAX_W_FRAC = 0.14

Box = Tuple[int, int, int, int]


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


def _scale(size: Tuple[int, int]) -> float:
    return max(0.5, size[0] / 1200.0)


def _text_size(text: str, font) -> Tuple[int, int]:
    try:
        l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=font)
        return r, b
    except Exception:
        return len(text) * 10, 20


def _pill_dims(text: str, size: Tuple[int, int]) -> Tuple[int, int, object, int, int]:
    s = _scale(size)
    font = _font(max(10, int(20 * s)))
    tw, th = _text_size(text, font)
    pad_x, pad_y = int(14 * s), int(8 * s)
    return tw + 2 * pad_x, th + 2 * pad_y, font, pad_x, pad_y


def _margin(size: Tuple[int, int]) -> int:
    return int(20 * _scale(size))


def label_box(size: Tuple[int, int], text: str, bottom_margin: int = 0) -> Optional[Box]:
    """Where the AI label goes (bottom-left)."""
    if not text:
        return None
    w, h, *_ = _pill_dims(text, size)
    m = _margin(size)
    y1 = size[1] - m - bottom_margin
    return (m, y1 - h, m + w, y1)


def pill_corner_boxes(size: Tuple[int, int], bottom_margin: int = 0) -> List[Tuple[str, Box]]:
    """Candidate pill positions in preference order."""
    w, h, *_ = _pill_dims(BRAND_TEXT, size)
    W, H = size
    m = _margin(size)
    yb = H - m - bottom_margin
    return [
        ("bottom-right", (W - m - w, yb - h, W - m, yb)),
        ("top-right", (W - m - w, m, W - m, m + h)),
        ("top-left", (m, m, m + w, m + h)),
        ("bottom-left", (m, yb - h, m + w, yb)),
    ]


def boxes_overlap(a: Optional[Box], b: Optional[Box], gap: int = 0) -> bool:
    if not a or not b:
        return False
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def choose_pill_box(size: Tuple[int, int], avoid: Iterable[Optional[Box]], bottom_margin: int = 0,
                    gap: int = 8) -> Tuple[Optional[str], Optional[Box]]:
    avoid = [a for a in avoid if a]
    W, H = size
    for corner, box in pill_corner_boxes(size, bottom_margin):
        if box[0] < 0 or box[1] < 0 or box[2] > W or box[3] > H:
            continue
        if not any(boxes_overlap(box, a, gap) for a in avoid):
            return corner, box
    return None, None


def tile_opacity() -> float:
    try:
        v = float(os.getenv("WATERMARK_TILE_OPACITY", str(DEFAULT_TILE_OPACITY)))
    except ValueError:
        v = DEFAULT_TILE_OPACITY
    return min(max(v, 0.0), 1.0)


def _draw_pill(layer: Image.Image, box: Box, text: str, bg_alpha: int, fill) -> None:
    d = ImageDraw.Draw(layer)
    _, _, font, pad_x, pad_y = _pill_dims(text, layer.size)
    d.rounded_rectangle(box, radius=int(12 * _scale(layer.size)), fill=(0, 0, 0, bg_alpha))
    d.text((box[0] + pad_x, box[1] + pad_y - int(2 * _scale(layer.size))), text, font=font, fill=fill)


def tiled_layer(size: Tuple[int, int], opacity: float) -> Image.Image:
    """Transparent layer with faint diagonal repeated TILE_TEXT."""
    W, H = size
    s = _scale(size)
    diag = int(math.hypot(W, H)) + 10
    big = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    font = _font(max(10, int(28 * s)))
    tw, th = _text_size(TILE_TEXT, font)
    step_x, step_y = tw + int(120 * s), th + int(110 * s)
    alpha = int(round(255 * opacity))
    for row, y in enumerate(range(0, diag, step_y)):
        offset = (step_x // 2) if row % 2 else 0
        for x in range(-step_x, diag, step_x):
            d.text((x + offset, y), TILE_TEXT, font=font, fill=(255, 255, 255, alpha))
    big = big.rotate(30, resample=Image.BICUBIC)
    left, top = (diag - W) // 2, (diag - H) // 2
    return big.crop((left, top, left + W, top + H))


TAG_BG = (15, 23, 42, 230)          # house navy (#0f172a), as on the IPO calendar pages
TAG_NAME = (255, 255, 255, 255)
TAG_ACCENT = (56, 189, 248, 255)    # house sky blue (#38bdf8)


def _tag_parts(text: str):
    name, _, tag = (text or "").partition(" · ")
    return name.strip(), tag.strip()


def story_tag_box(size: Tuple[int, int], text: str, above: Optional[Box]) -> Optional[Box]:
    """Bottom-left, just above the AI label: the company / topic and the story ('BLUE ORIGIN · IPO')."""
    if not text:
        return None
    s = _scale(size)
    font = _font(max(12, int(30 * s)))
    tw, th = _text_size(text, font)
    pad_x, pad_y = int(18 * s), int(10 * s)
    m = _margin(size)
    y1 = (above[1] - int(8 * s)) if above else size[1] - m
    return (m, y1 - th - 2 * pad_y, m + tw + 2 * pad_x, y1)


def draw_story_tag(layer: Image.Image, box: Box, text: str) -> None:
    """Accurate, readable text composited with PIL (never drawn by the image model): name in white, story in accent."""
    s = _scale(layer.size)
    font = _font(max(12, int(30 * s)))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=int(10 * s), fill=TAG_BG)
    name, tag = _tag_parts(text)
    x, y = box[0] + int(18 * s), box[1] + int(10 * s) - int(3 * s)
    for part, fill in ((name, TAG_NAME), (" · " + tag if tag else "", TAG_ACCENT)):
        if part:
            d.text((x, y), part, font=font, fill=fill)
            x += _text_size(part, font)[0]


def apply_branding(img: Image.Image, ai_label: Optional[str] = None, logo_boxes: Sequence[Box] = (),
                   bottom_margin: int = 0, tile: bool = True, story_tag: str = "") -> Tuple[Image.Image, Dict]:
    """
    Draws tile (optional) + AI label + brand pill. Returns (RGB image, layout).
    logo_boxes: every area holding a company logo. When non-empty the tile is skipped and the
    pill avoids those areas.
    """
    img = img.convert("RGBA")
    size = img.size
    layout: Dict = {"label": None, "pill": None, "pill_corner": None, "tile": False}

    opacity = tile_opacity()
    if tile and opacity > 0 and not logo_boxes:
        img = Image.alpha_composite(img, tiled_layer(size, opacity))
        layout["tile"] = True

    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    lbox = label_box(size, ai_label or "", bottom_margin)
    if lbox:
        _draw_pill(layer, lbox, ai_label, LABEL_BG_ALPHA, (255, 255, 255, 235))
        layout["label"] = lbox

    tbox = story_tag_box(size, story_tag, lbox)
    if tbox:
        draw_story_tag(layer, tbox, story_tag)
        layout["story_tag"] = tbox

    corner, pbox = choose_pill_box(size, [lbox, tbox, *logo_boxes], bottom_margin)
    if pbox:
        _draw_pill(layer, pbox, BRAND_TEXT, PILL_BG_ALPHA, PILL_TEXT)
        layout["pill"], layout["pill_corner"] = pbox, corner
    else:
        print("[BRAND] no free corner for the IPO BULLETIN pill (logo/label in the way); pill skipped")
    return Image.alpha_composite(img, layer).convert("RGB"), layout


def add_logo_inset(img: Image.Image, logo_bytes: bytes) -> Tuple[Image.Image, Optional[Box]]:
    """
    Pastes an unmodified official logo (uniform scale only) on a white rounded card in the
    top-left corner. Card width is at most LOGO_INSET_MAX_W_FRAC of the image width.
    Returns (image, card box) or (image, None) when the logo cannot be read.
    """
    import io
    from media.logo_policy import scale_logo
    try:
        logo = Image.open(io.BytesIO(logo_bytes))
        logo.load()
    except Exception as e:
        print(f"[BRAND] logo inset skipped, unreadable logo: {e}")
        return img, None
    logo = logo.convert("RGBA")
    W, H = img.size
    s = _scale(img.size)
    pad, m = max(4, int(10 * s)), _margin(img.size)
    max_card_w = int(W * LOGO_INSET_MAX_W_FRAC)
    logo = scale_logo(logo, W, H, max_w_frac=(max_card_w - 2 * pad) / float(W), max_h_frac=0.10)
    box = (m, m, m + logo.width + 2 * pad, m + logo.height + 2 * pad)
    base = img.convert("RGBA")
    card = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle(box, radius=int(10 * s), fill=(255, 255, 255, 255))
    base = Image.alpha_composite(base, card)
    base.alpha_composite(logo, (box[0] + pad, box[1] + pad))
    return base.convert("RGB"), box
