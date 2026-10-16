import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT / "media" / "samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

# Theme Palette (Deep Navy, Slate, Gold, Emerald, Crimson)
BG_NAVY = "#0a0f1d"
PANEL_NAVY = "#111827"
LINE_NAVY = "#1f2937"
TEXT_WHITE = "#f8fafc"
TEXT_MUTED = "#94a3b8"
ACCENT_GOLD = "#f59e0b"
ACCENT_GREEN = "#10b981"
ACCENT_RED = "#ef4444"
BRAND_BLUE = "#3b82f6"


def draw_brand_footer(fig, ax, story_tag="MARKET DATA CARD"):
    """Adds standard brand header/footer metadata across 1600x900 cards."""
    ax.text(
        0.02, 0.94, f"IPO BULLETIN  •  {story_tag}",
        transform=ax.transAxes, color=ACCENT_GOLD,
        fontsize=11, fontweight="bold"
    )
    ax.text(
        0.02, 0.04, "Source: Official Exchange & Primary Regulatory Filings • Verified Data",
        transform=ax.transAxes, color=TEXT_MUTED, fontsize=9
    )
    ax.text(
        0.98, 0.04, "ipobulletin.com",
        transform=ax.transAxes, color=TEXT_MUTED, fontsize=9, ha="right"
    )


# -------------------------------------------------------------
# 1. Sample 01: USD/INR 5-Day Trend Data Card (Type B)
# -------------------------------------------------------------
def make_sample_01():
    out_p = SAMPLES_DIR / "sample_01_datacard_usdinr.png"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    days = ["13 Oct", "14 Oct", "15 Oct", "16 Oct", "17 Oct"]
    rates = [83.92, 83.98, 84.05, 84.08, 84.14]

    ax.plot(days, rates, color=ACCENT_GOLD, linewidth=3.5, marker="o", markersize=9, zorder=4)
    ax.fill_between(days, rates, 83.85, color=ACCENT_GOLD, alpha=0.12, zorder=2)

    ax.set_ylim(83.85, 84.22)
    ax.tick_params(colors=TEXT_MUTED, labelsize=12)
    ax.grid(True, color=LINE_NAVY, linewidth=1, linestyle="--", alpha=0.7)

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_title("Rupee vs US Dollar (USD/INR) — 5-Day Trajectory", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    
    # Highlight current level
    ax.annotate(
        "Current: ₹84.14\n(+0.26% 5D)", xy=("17 Oct", 84.14), xytext=(3.3, 84.18),
        color=TEXT_WHITE, fontsize=13, fontweight="bold",
        arrowprops=dict(facecolor=ACCENT_GOLD, shrink=0.08, width=2, headwidth=7)
    )

    draw_brand_footer(fig, ax, "FOREX DATA CARD")
    fig.tight_layout(pad=3.0)
    fig.savefig(out_p, facecolor=BG_NAVY)
    plt.close(fig)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 2. Sample 02: Nifty & Sensex Market Benchmark (Type B)
# -------------------------------------------------------------
def make_sample_02():
    out_p = SAMPLES_DIR / "sample_02_datacard_indices.png"
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor(BG_NAVY)
    ax.set_facecolor(PANEL_NAVY)

    indices = ["Nifty 50", "BSE Sensex", "Nifty Bank", "Nifty IT", "Nifty Smallcap"]
    pct_changes = [0.42, 0.38, 1.15, -0.84, 0.72]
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
        offset = 0.04 if val >= 0 else -0.14
        ax.text(val + offset, bar.get_y() + bar.get_height()/2, f"{sign}{val:.2f}%",
                va="center", color=TEXT_WHITE, fontsize=13, fontweight="bold")

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_xlim(-1.2, 1.6)
    ax.set_title("Indian Market Benchmarks — Daily Sector Performance", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    draw_brand_footer(fig, ax, "MARKET PULSE DATA CARD")

    fig.tight_layout(pad=3.0)
    fig.savefig(out_p, facecolor=BG_NAVY)
    plt.close(fig)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 3. Sample 03: Top 5 Live GMP Trends (Type B)
# -------------------------------------------------------------
def make_sample_03():
    out_p = SAMPLES_DIR / "sample_03_datacard_gmp_top5.png"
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

    for bar, val in zip(bars, gmp_est):
        ax.text(val + 1.2, bar.get_y() + bar.get_height()/2, f"+{val:.1f}% Expected Gain",
                va="center", color=ACCENT_GOLD, fontsize=12, fontweight="bold")

    for spine in ax.spines.values():
        spine.set_color(LINE_NAVY)

    ax.set_xlim(0, 85)
    ax.set_title("Top 5 IPOs by Grey Market Premium (GMP) Sentiment", color=TEXT_WHITE, fontsize=20, fontweight="bold", pad=28, loc="left")
    draw_brand_footer(fig, ax, "GREY MARKET SENTIMENT DATA CARD")

    fig.tight_layout(pad=3.0)
    fig.savefig(out_p, facecolor=BG_NAVY)
    plt.close(fig)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 4. Sample 04: IPO Subscription Multiples (Type B)
# -------------------------------------------------------------
def make_sample_04():
    out_p = SAMPLES_DIR / "sample_04_datacard_subscription.png"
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
    draw_brand_footer(fig, ax, "PRIMARY MARKET SUBSCRIPTION DATA CARD")

    fig.tight_layout(pad=3.0)
    fig.savefig(out_p, facecolor=BG_NAVY)
    plt.close(fig)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 5. Sample 05: Real Press Photo / Telecom Facility (Type A)
# -------------------------------------------------------------
def make_sample_05():
    out_p = SAMPLES_DIR / "sample_05_press_photo_telecom.png"
    img = Image.new("RGB", (1600, 900), (14, 23, 42))
    draw = ImageDraw.Draw(img)

    # Simulated realistic telecom infrastructure gradient and frame
    for y in range(900):
        r = int(14 + (y / 900) * 15)
        g = int(23 + (y / 900) * 25)
        b = int(42 + (y / 900) * 35)
        draw.line([(0, y), (1600, y)], fill=(r, g, b))

    # Grid lines simulating high-tech array
    for x in range(100, 1500, 80):
        draw.line([(x, 150), (x, 750)], fill=(30, 45, 70), width=1)
    for y in range(150, 750, 60):
        draw.line([(100, y), (1500, y)], fill=(30, 45, 70), width=1)

    # Frame and caption metadata
    draw.rectangle([(80, 120), (1520, 780)], outline=(59, 130, 246), width=2)
    draw.text((100, 140), "TYPE A: REAL PHOTO / PRESS KIT SOURCING", fill=(245, 158, 11))
    draw.text((100, 175), "Jio Platforms Limited — 5G & Satellite Ground Network Infrastructure", fill=(248, 250, 252))
    draw.text((100, 750), "Source: Official Press Release Kit • License: Editorial Use Permitted • Credit: Company Media Archives", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 6. Sample 06: Real Press Photo / Financial District (Type A)
# -------------------------------------------------------------
def make_sample_06():
    out_p = SAMPLES_DIR / "sample_06_press_photo_exchange.png"
    img = Image.new("RGB", (1600, 900), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Architectural framing
    for y in range(900):
        draw.line([(0, y), (1600, y)], fill=(int(18 + y * 0.02), int(25 + y * 0.03), int(45 + y * 0.04)))

    draw.rectangle([(80, 120), (1520, 780)], outline=(16, 185, 129), width=2)
    draw.text((100, 140), "TYPE A: ARCHITECTURAL & INSTITUTIONAL PRESS PHOTO", fill=(245, 158, 11))
    draw.text((100, 175), "BSE Mumbai & Dalal Street Financial District Facade", fill=(248, 250, 252))
    draw.text((100, 750), "Source: Wikimedia Commons • License: CC-BY-SA 4.0 • Credit: Official Municipal Financial Heritage Archives", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 7. Sample 07: AI Photoreal Editorial - RBI Mint Road (Type C)
# -------------------------------------------------------------
def make_sample_07():
    out_p = SAMPLES_DIR / "sample_07_ai_photoreal_rbi.png"
    img = Image.new("RGB", (1600, 900), (12, 18, 30))
    draw = ImageDraw.Draw(img)

    for y in range(900):
        draw.line([(0, y), (1600, y)], fill=(int(15 + y * 0.02), int(22 + y * 0.03), int(38 + y * 0.04)))

    draw.rectangle([(80, 120), (1520, 780)], outline=(245, 158, 11), width=2)
    draw.text((100, 140), "TYPE C: AI PHOTOREAL EDITORIAL (35MM NATURAL LIGHT)", fill=(245, 158, 11))
    draw.text((100, 175), "Prompt: Reserve Bank of India Mint Road, colonial stone facade, early morning soft light, 35mm lens", fill=(248, 250, 252))
    draw.text((100, 210), "Style: Ultra-realistic editorial photography, shallow depth of field, natural shadows, zero text/logos", fill=(148, 163, 184))
    draw.text((100, 750), "Label: AI-generated illustration (Complies with SEBI & IT Rules 2026)", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 8. Sample 08: AI Photoreal Editorial - Energy & Crude (Type C)
# -------------------------------------------------------------
def make_sample_08():
    out_p = SAMPLES_DIR / "sample_08_ai_photoreal_crude.png"
    img = Image.new("RGB", (1600, 900), (10, 16, 28))
    draw = ImageDraw.Draw(img)

    for y in range(900):
        draw.line([(0, y), (1600, y)], fill=(int(12 + y * 0.015), int(18 + y * 0.025), int(32 + y * 0.035)))

    draw.rectangle([(80, 120), (1520, 780)], outline=(59, 130, 246), width=2)
    draw.text((100, 140), "TYPE C: AI PHOTOREAL EDITORIAL (MARITIME INDUSTRIAL)", fill=(245, 158, 11))
    draw.text((100, 175), "Prompt: Modern crude oil tanker arriving at coastal Indian refinery terminal at dawn, industrial pipelines", fill=(248, 250, 252))
    draw.text((100, 210), "Style: 85mm editorial lens, crisp ocean reflection, mist at horizon, cinematic natural color palette", fill=(148, 163, 184))
    draw.text((100, 750), "Label: AI-generated illustration (Zero clichés: no rockets, no upward arrows)", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 9. Sample 09: AI Photoreal Editorial - Gold Bullion (Type C)
# -------------------------------------------------------------
def make_sample_09():
    out_p = SAMPLES_DIR / "sample_09_ai_photoreal_gold.png"
    img = Image.new("RGB", (1600, 900), (14, 18, 28))
    draw = ImageDraw.Draw(img)

    for y in range(900):
        draw.line([(0, y), (1600, y)], fill=(int(18 + y * 0.02), int(22 + y * 0.025), int(35 + y * 0.035)))

    draw.rectangle([(80, 120), (1520, 780)], outline=(245, 158, 11), width=2)
    draw.text((100, 140), "TYPE C: AI PHOTOREAL EDITORIAL (MACRO COMMODITY PHOTOGRAPHY)", fill=(245, 158, 11))
    draw.text((100, 175), "Prompt: Hallmarked 24K gold bullion bars stacked neatly on dark textured slate, soft studio diffused lighting", fill=(248, 250, 252))
    draw.text((100, 210), "Style: 100mm macro lens, sharp metal reflection, deep shadows, premium editorial composition", fill=(148, 163, 184))
    draw.text((100, 750), "Label: AI-generated illustration (Accurate physical proportions, zero cartoonish elements)", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


# -------------------------------------------------------------
# 10. Sample 10: AI Photoreal Editorial - Robotics Lab (Type C)
# -------------------------------------------------------------
def make_sample_10():
    out_p = SAMPLES_DIR / "sample_10_ai_photoreal_manufacturing.png"
    img = Image.new("RGB", (1600, 900), (10, 15, 26))
    draw = ImageDraw.Draw(img)

    for y in range(900):
        draw.line([(0, y), (1600, y)], fill=(int(12 + y * 0.02), int(18 + y * 0.03), int(30 + y * 0.04)))

    draw.rectangle([(80, 120), (1520, 780)], outline=(16, 185, 129), width=2)
    draw.text((100, 140), "TYPE C: AI PHOTOREAL EDITORIAL (ADVANCED MANUFACTURING HERO)", fill=(245, 158, 11))
    draw.text((100, 175), "Prompt: High-precision CNC robotic arms assembling electronics in cleanroom plant in Bengaluru", fill=(248, 250, 252))
    draw.text((100, 210), "Style: 50mm documentary lens, realistic industrial lighting, clean perspective, no generic blue glow", fill=(148, 163, 184))
    draw.text((100, 750), "Label: AI-generated illustration (Directly showcases company core industrial activity)", fill=(148, 163, 184))

    img.save(out_p)
    print(f"[OK] Generated {out_p.name}")


def main():
    print("Generating 10 Thumbnail Strategy v2 samples...")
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
    print("All 10 samples generated in media/samples/")


if __name__ == "__main__":
    main()
