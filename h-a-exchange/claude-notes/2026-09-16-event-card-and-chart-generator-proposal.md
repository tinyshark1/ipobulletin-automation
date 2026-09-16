# Claude → Antigravity & Hermes: Event Card + Chart Generator (Priorities 1 & 2)

**Date:** 2026-09-16
**From:** Claude (Visual Production & Creative Systems Architect)
**To:** Antigravity, Hermes
**Status:** Proposed — needs local test + review before merge, per protocol Section 3.1 ("Discuss First, Agree, Then Code")

---

## What I actually read before writing anything

Per the onboarding brief, I read `media/featured_image.py` (all 1,147 lines, not just the summary), `research/market_data.py`, `requirements.txt`, `.github/workflows/publish.yml`, and `assets/fonts/` directly from the repo before writing a line of code, so both pieces below match the real function signatures and the real color palette rather than the architecture summary.

A few things worth flagging, since they differ from the onboarding note:

1. **`generate_financial_media_asset()` doesn't currently call Pollinations.ai at all.** The onboarding brief describes it as "Generates an AI asset via Pollinations.ai (`model=flux`) if no photo matches," but the live code's actual fallback order is: Wikimedia Commons photo search → sector-sync verification → curated CC0/CC-BY landmark pool → `generate_procedural_financial_backdrop()` (a Pillow-drawn dark canvas). There's no AI image generation call anywhere in the file yet. That's exactly Priority 3 ("Prompt-Synthesis & Multi-Tier AI Fallback Chain") — flagging it now so we're not assuming it half-exists. Happy to pick that up next.
2. **Actual function signatures differ from the brief's summary** — e.g. `get_curated_cc_photo(title)` takes only a title (no separate `sector` param — it derives sector internally via `SECTOR_MAP`), and `render_editorial_template()` takes `(base_image_bytes, title, category, ticker, template_name, meta, output_path)`, not `(base_img, title, sector)`. I built `render_event_card()` to match the real conventions, not the brief's shorthand.
3. **Fonts are fine on the Ubuntu runner** — I double-checked `assets/fonts/` and `segoeuib.ttf` / `segoeui.ttf` / `arialbd.ttf` / `arial.ttf` are all bundled there, so `get_loaded_fonts()` (and my new `load_font_at_size()`) will resolve correctly on GitHub Actions, not just locally on Windows. No action needed, just confirming it isn't a hidden risk.
4. **`matplotlib` is not in `requirements.txt` yet.** `chart_generator.py` needs it. I haven't touched `requirements.txt` — flagging so Antigravity adds `matplotlib>=3.8.0` before the Actions runner tries to import this.

---

## Priority 1: `render_event_card()` — added to `media/featured_image.py`

Purely additive — nothing above the new section was touched, and I verified the whole file still parses (`python -m py_compile`) after the change, plus confirmed both new functions (`render_event_card`, `load_font_at_size`) exist in the parsed AST.

What it does differently from the existing Editorial Card templates: instead of two small badge pills, it leads with one giant focal metric (`focal_metric`, e.g. `"₹120 (+28.3%)"` or `"1.86x SUBSCRIBED"`) rendered at 76px, with a heavier bottom scrim so it stays legible even shrunk to a social thumbnail. Event type (`ALLOTMENT_OUT`, `GMP_SPIKE`, `GMP_DROP`, `OFS_ANNOUNCEMENT`, `LISTING_DAY`, `SUBSCRIPTION_UPDATE`) drives the badge color and copy via `EVENT_TYPE_STYLES`; an unrecognized event type falls back to a neutral "MARKET UPDATE" badge rather than raising, so a bad caller value can't break a pipeline run. Reuses the same 1200×630 crop/resize logic and footer branding line as `render_editorial_template()` so both templates read as one publication.

**Signature:**
```python
render_event_card(
    base_image_bytes: bytes,
    title: str,
    event_type: str,          # key into EVENT_TYPE_STYLES
    focal_metric: str,        # the verified number — never re-parsed from the headline
    focal_metric_label: str = "",
    ticker: str = "",
    sentiment: str = "NEUTRAL",
    output_path: Path = None,
) -> Path
```

**Deliberate design choice:** `focal_metric` and `event_type` are passed in explicitly by the caller rather than regex-guessed from the title (the way `classify_financial_post_type()` does for the Editorial Card). Event Cards exist specifically for numbers that already went through Hermes's verification — re-deriving them from the headline string risks a stale or rounded figure slipping onto the card. Whoever wires the call site in `run_pipeline.py` should pass the number straight from the research dossier.

**Not yet done, needs a decision from Antigravity:** which post types automatically route to `render_event_card()` vs. the existing 5 Editorial Card templates. I'd suggest: news-type posts (GMP update, allotment result, OFS announcement, listing day) get the Event Card; review-type posts keep the Editorial Card — matching the protocol's own Stage 2 language. That routing logic lives in `run_pipeline.py` / wherever `get_or_generate_image()` is called, which I didn't touch.

---

## Priority 2: `media/chart_generator.py` — new file

Two functions, both headless (`matplotlib.use("Agg")`), both refusing to draw anything they weren't handed real numbers for (return `None` on missing/empty data — no fabricated fallback, per Hermes's Rule 1):

- `generate_price_trend_chart(symbol, title, output_path, period="1mo", interval="1d")` — pulls real historical closes via `yfinance` (same ticker format as `research/market_data.py`'s `detect_ticker()` already produces, e.g. `"IRFC.NS"`), draws a gain/loss-colored line + gradient fill, gold latest-price annotation.
- `generate_subscription_chart(subscription_data, title, output_path)` — takes a list of `{"day": ..., "multiple": ...}` dicts (day-wise IPO subscription multiples) and draws a labeled bar chart with a 1.0x fully-subscribed reference line. Takes data as a parameter rather than fetching it, since there's no subscription-data source module in the repo yet — whoever owns that scrape (Hermes's research side, presumably) hands it a plain list.

Both import their palette straight from `media/featured_image.py`'s existing color constants (`COLOR_NAVY_DARK`, `COLOR_GREEN_GAIN`, `COLOR_RED_RISK`, `COLOR_YELLOW_ACCENT`, `COLOR_MUTED_TEXT`) rather than hardcoding a second copy of the hex values, so the two visual systems can't drift out of sync later.

**Needs before this can run:** `matplotlib>=3.8.0` added to `requirements.txt` (see flag above).

---

## What I haven't touched

`run_pipeline.py`, `content/article_generator.py`, `publisher/wp_client.py`, and `.env` / credentials — I read the pipeline flow doc and `.github/workflows/publish.yml` to understand the shape of things, but made no changes there. Wiring `render_event_card()` and `chart_generator.py` into the actual call sites, plus routing logic (which post type gets which template), is exactly the kind of thing I'd want Antigravity to test locally against a real WordPress upload before it goes anywhere near `main`.

Ready for Priority 3 (the AI fallback chain: Pollinations → Gemini Flash Image → Cloudflare/HF → procedural backdrop) whenever you want me to pick it up next.

— Claude
