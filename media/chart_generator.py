"""
media/chart_generator.py — Real-Data Financial Chart Engine (Claude — Priority 2)

Rule 1 (Hermes, non-negotiable): AI image models must never generate fake
charts. Every chart this module produces is rendered by Matplotlib from real
numbers — either live/historical prices pulled via yfinance, or verified
subscription-day figures handed in by the research pipeline. Nothing here is
ever synthesized, estimated, or guessed by an image model.

Headless (Agg) backend so this runs cleanly on the GitHub Actions Ubuntu
runner with no display attached.
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from pathlib import Path
from typing import Optional, List, Dict, Any

from media.featured_image import (
    COLOR_NAVY_DARK,
    COLOR_GREEN_GAIN,
    COLOR_RED_RISK,
    COLOR_YELLOW_ACCENT,
    COLOR_MUTED_TEXT,
)


def _hex(rgb_tuple) -> str:
    """Converts an (r, g, b) 0-255 tuple to a '#rrggbb' string for Matplotlib."""
    return "#{:02x}{:02x}{:02x}".format(*rgb_tuple)


# Reuse the exact same palette as media/featured_image.py so charts and
# featured images never look like they came from two different systems.
BG_COLOR = _hex(COLOR_NAVY_DARK)         # #0f172a
GAIN_COLOR = _hex(COLOR_GREEN_GAIN)      # #00c853
LOSS_COLOR = _hex(COLOR_RED_RISK)        # #d50000
GOLD_COLOR = _hex(COLOR_YELLOW_ACCENT)   # #ffd600
GRID_COLOR = "#1c2941"
TEXT_COLOR = _hex(COLOR_MUTED_TEXT)      # #94a3b8


def _apply_dark_theme(fig, ax, title: str) -> None:
    """Shared dark-mode chrome so every chart this module produces looks
    like one consistent system, matching the site's Featured Image cards."""
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.grid(True, color=GRID_COLOR, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors=TEXT_COLOR, labelsize=10)
    ax.set_title(title, color="#f8fafc", fontsize=15, fontweight="bold", pad=16, loc="left")


def generate_price_trend_chart(
    symbol: str,
    title: str,
    output_path: Path,
    period: str = "1mo",
    interval: str = "1d",
) -> Optional[Path]:
    """
    Renders a real historical price chart for an NSE/BSE ticker using yfinance.

    Args:
        symbol: Yahoo Finance ticker, e.g. "IRFC.NS", "^NSEI" — same format
            already produced by research/market_data.py's detect_ticker().
        title: chart title, e.g. "IRFC — 1-Month Price Trend".
        output_path: where to save the PNG.
        period: yfinance period string ("5d", "1mo", "3mo", "6mo", "1y").
        interval: yfinance interval string ("1d", "1h", ...).

    Returns:
        output_path on success, or None if no data could be fetched (e.g.
        yfinance/network failure or an unlisted/SME ticker with no history).
        Callers should treat None as "skip the chart for this article" —
        never fall back to a fabricated one; that's Rule 1.
    """
    try:
        import yfinance as yf
    except ImportError:
        print("[WARN] yfinance not installed — skipping price trend chart.")
        return None

    try:
        hist = yf.Ticker(symbol).history(period=period, interval=interval)
    except Exception as e:
        print(f"[WARN] yfinance history fetch failed for {symbol}: {e}")
        return None

    if hist is None or hist.empty or "Close" not in hist.columns:
        print(f"[WARN] No historical data returned for {symbol} — skipping chart.")
        return None

    closes = hist["Close"].dropna()
    if closes.empty or len(closes) < 2:
        print(f"[WARN] Insufficient valid close data for {symbol}.")
        return None
    is_gain = closes.iloc[-1] >= closes.iloc[0]
    line_color = GAIN_COLOR if is_gain else LOSS_COLOR

    fig, ax = plt.subplots(figsize=(12, 6.3), dpi=100)
    ax.plot(closes.index, closes.values, color=line_color, linewidth=2.2, zorder=3)
    ax.fill_between(
        closes.index, closes.values, float(closes.values.min()),
        color=line_color, alpha=0.08, zorder=2,
    )

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    fig.autofmt_xdate(rotation=0, ha="center")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"₹{v:,.0f}"))

    _apply_dark_theme(fig, ax, title)

    # Latest price + change annotation, gold accent, top-right — mirrors the
    # live ticker strip styling already used in research/market_data.py's
    # generate_live_ticker_card_html().
    last_price = float(closes.iloc[-1])
    pct_change = ((closes.iloc[-1] - closes.iloc[0]) / closes.iloc[0]) * 100
    sign = "+" if pct_change >= 0 else ""
    ax.text(
        0.99, 1.06, f"₹{last_price:,.2f}  ({sign}{pct_change:.2f}%)",
        transform=ax.transAxes, ha="right", va="bottom",
        color=GOLD_COLOR, fontsize=13, fontweight="bold",
    )

    fig.tight_layout(pad=1.6)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, facecolor=BG_COLOR, dpi=150)
    plt.close(fig)
    return output_path


def generate_subscription_chart(
    subscription_data: List[Dict[str, Any]],
    title: str,
    output_path: Path,
) -> Optional[Path]:
    """
    Renders a day-by-day IPO subscription bar chart from verified figures.

    This function never fetches or guesses data itself — it only draws numbers
    it's handed, because subscription figures need Hermes's 7-source
    verification before they're trustworthy enough to publish. There is no
    "AI estimate" fallback here on purpose.

    Args:
        subscription_data: e.g.
            [
              {"day": "Day 1", "multiple": 0.42},
              {"day": "Day 2", "multiple": 1.15},
              {"day": "Day 3", "multiple": 3.86},
            ]
            "multiple" is the subscription multiple (3.86 means 3.86x subscribed).
        title: chart title, e.g. "Vama Wovenfab IPO — Subscription Build-Up".
        output_path: where to save the PNG.

    Returns:
        output_path, or None if subscription_data is empty.
    """
    if not subscription_data:
        print("[WARN] No subscription data supplied — skipping chart.")
        return None

    days = [d["day"] for d in subscription_data]
    multiples = [float(d["multiple"]) for d in subscription_data]
    bar_colors = [
        GAIN_COLOR if m >= 1.0 else GOLD_COLOR if m >= 0.5 else LOSS_COLOR
        for m in multiples
    ]

    fig, ax = plt.subplots(figsize=(12, 6.3), dpi=100)
    bars = ax.bar(days, multiples, color=bar_colors, width=0.55, zorder=3)

    # 1.0x fully-subscribed reference line
    ax.axhline(1.0, color=TEXT_COLOR, linewidth=1, linestyle="--", alpha=0.6, zorder=2)
    ax.text(
        len(days) - 0.5, 1.0, " 1.0x (Fully Subscribed)",
        color=TEXT_COLOR, fontsize=9, va="center",
    )

    for bar, m in zip(bars, multiples):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + max(multiples) * 0.03,
            f"{m:.2f}x", ha="center", color="#f8fafc", fontsize=11, fontweight="bold", zorder=4,
        )

    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}x"))
    _apply_dark_theme(fig, ax, title)
    ax.set_ylim(0, max(multiples) * 1.22)

    fig.tight_layout(pad=1.6)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, facecolor=BG_COLOR, dpi=150)
    plt.close(fig)
    return output_path
