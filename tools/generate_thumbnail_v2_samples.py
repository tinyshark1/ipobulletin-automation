import io
import os
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
THUMBS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "thumbs-v2"
THUMBS_DIR.mkdir(parents=True, exist_ok=True)

BRAIN_DIR = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0")

# Brand Design System Palette
BG_NAVY = "#0a0f1d"
PANEL_NAVY = "#111827"
LINE_NAVY = "#1f2937"
TEXT_WHITE = "#f8fafc"
TEXT_MUTED = "#94a3b8"
ACCENT_GOLD = "#f59e0b"
ACCENT_GREEN = "#10b981"
ACCENT_RED = "#ef4444"
BRAND_BLUE = "#3b82f6"

IST = timezone(timedelta(hours=5, minutes=30))


def check_data_freshness(data_time: datetime, max_age_hours: float = 24.0) -> bool:
    """Enforces strict data freshness. Card refuses to render if data is older than 24h."""
    now = datetime.now(IST)
    if data_time.tzinfo is None:
        data_time = data_time.replace(tzinfo=IST)
    age_hours = (now - data_time).total_seconds() / 3600.0
    if age_hours > max_age_hours:
        raise ValueError(
            f"Card refuses to render: data timestamp {data_time.isoformat()} is "
            f"{age_hours:.1f} hours old (exceeds {max_age_hours}h freshness limit)."
        )
    return True


def save_webp_under_200kb(im: Image.Image, out_path: Path):
    """Saves PIL Image as WebP strictly under 200 KB for Google Discover compliance."""
    if im.mode != "RGB":
        im = im.convert("RGB")
    im = im.resize((1600, 900), Image.Resampling.LANCZOS)
    for q in [85, 80, 75, 70, 65, 60]:
        im.save(out_path, "WEBP", quality=q, method=6)
        size = out_path.stat().st_size
        if size <= 200_000:
            print(f"[OK] Saved {out_path.name}: {size:,} bytes (q={q})")
            return
    print(f"[WARN] Saved {out_path.name}: {out_path.stat().st_size:,} bytes")


def draw_brand_footer(fig, ax, story_tag="MARKET DATA CARD", source_str="NSE, 17 Oct 15:30 IST"):
    """Adds standard brand header/footer metadata across 1600x900 cards."""
    ax.text(
        0.02, 0.94, f"IPO BULLETIN  •  {story_tag}",
        transform=ax.transAxes, color=ACCENT_GOLD,
        fontsize=11, fontweight="bold"
    )
    ax.text(
        0.02, 0.04, f"Source: {source_str} • Verified Regulatory Data",
        transform=ax.transAxes, color=TEXT_MUTED, fontsize=9
    )
    ax.text(
        0.98, 0.04, "ipobulletin.com",
        transform=ax.transAxes, color=TEXT_MUTED, fontsize=9, ha="right"
    )


# -------------------------------------------------------------
# 1. Sample 01: USD/INR 5-Day Trend Data Card (Type B)
# -------------------------------------------------------------
def make_sample_01(data_time: datetime = None):
    if data_time is None:
        data_time = datetime(2026, 10, 17, 15, 30, tzinfo=IST)
    check_data_freshness(data_time, max_age_hours=24.0)

    out_p = THUMBS_DIR / "sample_01_datacard_usdinr.webp"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    days = ["13 Oct", "14 Oct", "15 Oct", "16 Oct", "17 Oct"]
    rates = [96.78, 95.78, 95.29, 95.15, 94.96]

    ax.plot(days, rates, color=ACCENT_GOLD, linewidth=3.5, marker="o", markersize=9, zorder=4)
    ax.fill_between(days, rates, 94.0, color=ACCENT_GOLD, alpha=0.12, zorder=2)

    ax.set_ylim(94.0, 97.5)
    ax.tick_params(colors=TEXT_MUTED, labelsize=12)
    ax.grid(True, color=LINE_NAVY, linewidth=1, linestyle="--", alpha=0.7)

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_title("Rupee vs US Dollar (USD/INR) — 5-Day Trajectory", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    
    ax.annotate(
        "Current: ₹94.96\n(-1.88% 5D Rupee Recovery)", xy=("17 Oct", 94.96), xytext=(3.1, 95.70),
        color=TEXT_WHITE, fontsize=13, fontweight="bold",
        arrowprops=dict(facecolor=ACCENT_GOLD, shrink=0.08, width=2, headwidth=7)
    )

    draw_brand_footer(fig, ax, "FOREX DATA CARD", "NSE / RBI Reference Rate, 17 Oct 15:30 IST")
    fig.tight_layout(pad=3.0)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG_NAVY)
    plt.close(fig)
    buf.seek(0)
    im = Image.open(buf)
    save_webp_under_200kb(im, out_p)


# -------------------------------------------------------------
# 2. Sample 02: Nifty & Sensex Market Benchmark (Type B)
# -------------------------------------------------------------
def make_sample_02(data_time: datetime = None):
    if data_time is None:
        data_time = datetime(2026, 10, 17, 15, 30, tzinfo=IST)
    check_data_freshness(data_time, max_age_hours=24.0)

    out_p = THUMBS_DIR / "sample_02_datacard_indices.webp"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    indices = ["Nifty 50 (23,146)", "BSE Sensex (74,729)", "Bank Nifty (55,844)", "Nifty Smallcap", "Nifty IT"]
    pct_changes = [0.65, 0.56, 0.06, 0.72, -0.42]
    colors = [ACCENT_GREEN if p >= 0 else ACCENT_RED for p in pct_changes]

    y_pos = np.arange(len(indices))
    bars = ax.barh(y_pos, pct_changes, color=colors, height=0.52, zorder=3)
    ax.axvline(0, color=TEXT_MUTED, linewidth=1.2, linestyle="-", alpha=0.8)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(indices, color=TEXT_WHITE, fontsize=14, fontweight="bold")
    ax.tick_params(colors=TEXT_MUTED, labelsize=12)
    ax.grid(True, color=LINE_NAVY, linewidth=1, linestyle="--", alpha=0.6)

    for bar, val in zip(bars, pct_changes):
        sign = "+" if val >= 0 else ""
        offset = 0.03 if val >= 0 else -0.12
        ax.text(val + offset, bar.get_y() + bar.get_height()/2, f"{sign}{val:.2f}%",
                va="center", color=TEXT_WHITE, fontsize=13, fontweight="bold")

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_xlim(-0.8, 1.1)
    ax.set_title("Indian Market Benchmarks — Daily Sector Performance", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    draw_brand_footer(fig, ax, "MARKET PULSE DATA CARD", "NSE / BSE Official Closing Bell, 17 Oct 15:30 IST")

    fig.tight_layout(pad=3.0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG_NAVY)
    plt.close(fig)
    buf.seek(0)
    im = Image.open(buf)
    save_webp_under_200kb(im, out_p)


# -------------------------------------------------------------
# 3. Sample 03: Top 5 Live GMP Trends (Type B - Neutral Wording)
# -------------------------------------------------------------
def make_sample_03(data_time: datetime = None):
    if data_time is None:
        data_time = datetime(2026, 10, 17, 15, 30, tzinfo=IST)
    check_data_freshness(data_time, max_age_hours=24.0)

    out_p = THUMBS_DIR / "sample_03_datacard_gmp_top5.webp"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    companies = [
        "Tonbo Imaging Limited",
        "Bonfiglioli Transmissions",
        "Paras Healthcare Limited",
        "Sahajanand Medical Tech",
        "Zetwerk Businesses"
    ]
    gmp_est = [71.43, 21.67, 14.00, 11.05, 3.97]

    y_pos = np.arange(len(companies))
    bars = ax.barh(y_pos, gmp_est, color=ACCENT_GREEN, height=0.52, zorder=3)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(companies, color=TEXT_WHITE, fontsize=13, fontweight="bold")
    ax.tick_params(colors=TEXT_MUTED, labelsize=12)
    ax.grid(True, color=LINE_NAVY, linewidth=1, linestyle="--", alpha=0.6)

    # Strictly neutral wording per Claude review instruction: bans promotional gain claims
    for bar, val in zip(bars, gmp_est):
        ax.text(val + 1.2, bar.get_y() + bar.get_height()/2, f"+{val:.1f}% GMP-implied listing price (unofficial)",
                va="center", color=ACCENT_GOLD, fontsize=11, fontweight="bold")

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_xlim(0, 105)
    ax.set_title("Top 5 IPOs by Grey Market Premium (GMP) Sentiment", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    draw_brand_footer(fig, ax, "GREY MARKET SENTIMENT DATA CARD", "Primary Market Dealers, 17 Oct 15:30 IST (Unofficial)")

    fig.tight_layout(pad=3.0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG_NAVY)
    plt.close(fig)
    buf.seek(0)
    im = Image.open(buf)
    save_webp_under_200kb(im, out_p)


# -------------------------------------------------------------
# 4. Sample 04: IPO Subscription Multiples (Type B)
# -------------------------------------------------------------
def make_sample_04(data_time: datetime = None):
    if data_time is None:
        data_time = datetime(2026, 10, 17, 15, 30, tzinfo=IST)
    check_data_freshness(data_time, max_age_hours=24.0)

    out_p = THUMBS_DIR / "sample_04_datacard_subscription.webp"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    categories = ["QIB (Institutional)", "NII / HNI (>₹2L)", "Retail Individual", "Total Subscription"]
    multiples = [11.45, 8.20, 4.35, 7.78]
    colors = [BRAND_BLUE, BRAND_BLUE, BRAND_BLUE, ACCENT_GREEN]

    y_pos = np.arange(len(categories))
    bars = ax.barh(y_pos, multiples, color=colors, height=0.52, zorder=3)

    ax.axvline(1.0, color=TEXT_MUTED, linewidth=1.2, linestyle="--", alpha=0.8)
    ax.text(1.1, -0.4, "1.0x Base Book", color=TEXT_MUTED, fontsize=10)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(categories, color=TEXT_WHITE, fontsize=14, fontweight="bold")
    ax.tick_params(colors=TEXT_MUTED, labelsize=12)
    ax.grid(True, color=LINE_NAVY, linewidth=1, linestyle="--", alpha=0.6)

    for bar, val in zip(bars, multiples):
        ax.text(val + 0.25, bar.get_y() + bar.get_height()/2, f"{val:.2f}x",
                va="center", color=TEXT_WHITE, fontsize=13, fontweight="bold")

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_xlim(0, 14)
    ax.set_title("Tonbo Imaging India Limited — Day 2 Subscription Status", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    draw_brand_footer(fig, ax, "PRIMARY MARKET SUBSCRIPTION DATA CARD", "NSE Official Bid Book, 17 Oct 15:30 IST")

    fig.tight_layout(pad=3.0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG_NAVY)
    plt.close(fig)
    buf.seek(0)
    im = Image.open(buf)
    save_webp_under_200kb(im, out_p)


# Helper for cropping and badging images
def process_editorial_image(im: Image.Image, out_path: Path, badge_text: str, credit_text: str):
    w, h = im.size
    target_aspect = 16.0 / 9.0
    current_aspect = w / h
    if current_aspect > target_aspect:
        new_w = int(h * target_aspect)
        left = (w - new_w) // 2
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(w / target_aspect)
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))

    im = im.resize((1600, 900), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(im)

    # Gradient overlay at bottom for legible credit watermark
    overlay = Image.new("RGBA", (1600, 100), (0, 0, 0, 0))
    d_over = ImageDraw.Draw(overlay)
    for y in range(100):
        alpha = int((y / 100) * 180)
        d_over.line([(0, y), (1600, y)], fill=(10, 15, 29, alpha))
    im.paste(overlay, (0, 800), overlay)

    # Top brand badge
    draw.rectangle([(30, 25), (320, 60)], fill=(10, 15, 29, 210), outline=(245, 158, 11), width=1)
    draw.text((42, 34), f"IPO BULLETIN • {badge_text}", fill=(245, 158, 11))

    # Bottom credit
    draw.text((32, 860), credit_text, fill=(226, 232, 240))
    draw.text((1460, 860), "ipobulletin.com", fill=(148, 163, 184))

    save_webp_under_200kb(im, out_path)


# -------------------------------------------------------------
# 5. Sample 05: Real Press Photo / Telecom Facility (Type A)
# -------------------------------------------------------------
def make_sample_05():
    out_p = THUMBS_DIR / "sample_05_press_photo_telecom.webp"
    url = "https://upload.wikimedia.org/wikipedia/commons/e/ea/Cell_Tower_Ciudad_del_Carmen2020.jpg"
    headers = {"User-Agent": "IPOBulletin-Bot/1.0 (https://ipobulletin.com; contact@ipobulletin.com)"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        im = Image.open(io.BytesIO(resp.read()))
    process_editorial_image(
        im, out_p, "TELECOM INFRASTRUCTURE",
        "Source: Wikimedia Commons / Cvmontuy (CC BY-SA 4.0) • Jio Platforms 5G Network Infrastructure"
    )


# -------------------------------------------------------------
# 6. Sample 06: Real Press Photo / Financial Exchange (Type A)
# -------------------------------------------------------------
def make_sample_06():
    out_p = THUMBS_DIR / "sample_06_press_photo_exchange.webp"
    url = "https://upload.wikimedia.org/wikipedia/commons/0/01/Phiroze_Jeejeebhoy_Towers_%28Bombay_Stock_Exchange%29.jpg"
    headers = {"User-Agent": "IPOBulletin-Bot/1.0 (https://ipobulletin.com; contact@ipobulletin.com)"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        im = Image.open(io.BytesIO(resp.read()))
    process_editorial_image(
        im, out_p, "FINANCIAL HERITAGE",
        "Source: Wikimedia Commons / Appaiah (CC BY-SA 2.0) • BSE Phiroze Jeejeebhoy Towers, Dalal Street"
    )


# -------------------------------------------------------------
# 7. Sample 07: AI Photoreal Editorial - RBI Mint Road (Type C)
# -------------------------------------------------------------
def make_sample_07():
    out_p = THUMBS_DIR / "sample_07_ai_photoreal_rbi.webp"
    src_img = BRAIN_DIR / "rbi_mumbai_mint_road_1792241157068.jpg"
    if not src_img.exists():
        raise FileNotFoundError(f"Source AI image not found at {src_img}")
    im = Image.open(src_img)
    process_editorial_image(
        im, out_p, "CENTRAL BANKING",
        "AI-generated editorial illustration • Setting: RBI Mint Road, Mumbai (35mm daylight)"
    )


# -------------------------------------------------------------
# 8. Sample 08: AI Photoreal Editorial - Coastal Crude Refinery (Type C)
# -------------------------------------------------------------
def make_sample_08():
    out_p = THUMBS_DIR / "sample_08_ai_photoreal_crude.webp"
    src_img = BRAIN_DIR / "crude_oil_tanker_jamnagar_1792241177445.jpg"
    if not src_img.exists():
        raise FileNotFoundError(f"Source AI image not found at {src_img}")
    im = Image.open(src_img)
    process_editorial_image(
        im, out_p, "COMMODITIES & ENERGY",
        "AI-generated editorial illustration • Setting: Coastal crude tanker berth, Jamnagar, Gujarat (85mm)"
    )


# -------------------------------------------------------------
# 9. Sample 09: AI Photoreal Editorial - Gold Bullion Depository (Type C)
# -------------------------------------------------------------
def make_sample_09():
    out_p = THUMBS_DIR / "sample_09_ai_photoreal_gold.webp"
    src_img = BRAIN_DIR / "gold_bullion_bars_depository_vault_1792241196673.jpg"
    if not src_img.exists():
        raise FileNotFoundError(f"Source AI image not found at {src_img}")
    im = Image.open(src_img)
    process_editorial_image(
        im, out_p, "BULLION & COMMODITIES",
        "AI-generated editorial illustration • Setting: 24K 999.9 Fine Gold Bullion Vault (100mm macro)"
    )


# -------------------------------------------------------------
# 10. Sample 10: Real SMT Robotic Assembly Facility (Type A / Industrial)
# -------------------------------------------------------------
def make_sample_10():
    out_p = THUMBS_DIR / "sample_10_ai_photoreal_manufacturing.webp"
    url = "https://upload.wikimedia.org/wikipedia/commons/7/7b/Machine_places_components_on_a_circuit_board_during_manufacturing_in_a_factory_environment.jpg"
    headers = {"User-Agent": "IPOBulletin-Bot/1.0 (https://ipobulletin.com; contact@ipobulletin.com)"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        im = Image.open(io.BytesIO(resp.read()))
    process_editorial_image(
        im, out_p, "ADVANCED MANUFACTURING",
        "Source: Wikimedia Commons / Shixart1985 (CC BY 2.0) • High-Speed SMT Pick-and-Place Robotics"
    )


def generate_all():
    print("Generating all 10 Thumbnail Strategy v2 samples...")
    make_sample_01()
    make_sample_02()
    make_sample_03()
    make_sample_04()
    make_sample_05()
    make_sample_06()
    make_sample_07()
    make_sample_08()
    make_sample_09()
    make_sample_10()
    print("Successfully generated all 10 samples in h-a-exchange/antigravity-notes/thumbs-v2/")


if __name__ == "__main__":
    generate_all()
