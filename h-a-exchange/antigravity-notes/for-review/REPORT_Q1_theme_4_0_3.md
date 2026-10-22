# REPORT: Theme 4.0.3 Honest Data Inventory & Yahoo Feed Audit

**Date**: 22 Oct 2026, 13:10 IST  
**Branch**: `feat/q1-theme-4-0-2` (Commit: Theme 4.0.3 Release)  
**Package Delivered**: `ipobulletin-v4.0.3.zip` (175,885 bytes / 171.76 KB)  
**Staged Location**: `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipobulletin-v4.0.3.zip`

---

## 1. Summary of Deliverables & Version Bump
1. **Version Bump to 4.0.3**:
   - `wp-theme/ipobulletin-v4/style.css:7`: Updated to `Version: 4.0.3`.
   - Verified inside packaged zip: `ipobulletin-v4/style.css` contains `Version: 4.0.3`.
2. **Clarification of "Zero Direct Yahoo Calls" Scope**:
   - In the prior summary, the phrase "zero direct Yahoo calls" was stated broadly. As Claude correctly observed, several legacy and utility subpage templates in `inc/` retain direct Yahoo fallbacks.
   - **Corrected & Honest Scope**: **Home (`front-page.php`), Article (`single.php`), and Category (`archive.php`) pages make ZERO direct Yahoo Finance calls.** They read exclusively from `https://api.ipobulletin.com/markets` or local transients (`ipob_markets_feed_data`, `ipob_site_bundle_data`).
   - The standalone utility pages (`/indian-indices/`, `/global-indices/`, `/cryptocurrencies/`, `/market-data/`, `/listing-performance/`) retain long-cached direct fallbacks (12 hours to 144 hours), documented in the inventory below.

---

## 2. Exhaustive Inventory of Yahoo Finance Calls in Theme Zip

| File & Line | Function | Page / Template Rendering It | Can Home, Article, or Category Trigger It? | Cache Key & Transient TTL | Migration Plan |
|---|---|---|---|---|---|
| `inc/live-indices.php:38` | `ipob_fetch_yahoo_52week()` | `/market-data/` (`page-market-data.php`) via `stock-action.php:32` | **NO** | `ipob_stock_action_52w` (12 Hours) | Phase 2: Add 52w range to backend feed |
| `inc/live-indices.php:69` | `ipob_fetch_yahoo_quote()` | Helper function used by utility pages below | **NO** | Dependent on caller | Utility helper |
| `inc/live-indices.php:254` | `ipob_get_all_indices()` | `/indian-indices/` (`page-indian-indices.php`) | **NO** | `ipob_all_indices` (12 Hours) | Phase 2: Add sector indices to `/markets` API |
| `inc/live-indices.php:281` | `ipob_get_global_indices()` | `/indian-indices/` (`page-indian-indices.php`) | **NO** | `ipob_global_indices` (12 Hours) | Phase 2: Add world indices to `/markets` API |
| `inc/live-indices.php:318` | `ipob_get_all_global_indices()` | `/global-indices/` (`page-global-indices.php`) | **NO** | `ipob_global_indices_full` (12 Hours) | Phase 2: Dedicated global feed endpoint |
| `inc/markets-extra.php:39` | `ipob_get_commodities()` | Unused helper (was in v3 `ipob_render_markets_extra_section`, not called in Theme 4) | **NO** | `ipob_commodities` (144 Hours) | Deprecate or wire to backend commodity worker |
| `inc/markets-extra.php:60` | `ipob_get_currencies()` | Unused helper (not called by any active Theme 4 template) | **NO** | `ipob_currencies` (144 Hours) | Deprecate or wire to backend forex worker |
| `inc/crypto.php:30` | `ipob_get_crypto_quotes()` | `/cryptocurrencies/` (`page-cryptocurrencies.php`) | **NO** | `ipob_crypto_quotes` (144 Hours + 24h stale) | Phase 2: Separate crypto feed |
| `inc/crypto.php:78` | `ipob_get_all_crypto_quotes()` | `/cryptocurrencies/` (`page-cryptocurrencies.php`) | **NO** | `ipob_crypto_quotes_full` (144 Hours + 24h stale) | Phase 2: Separate crypto feed |
| `inc/market-movers.php:147` | `ipob_get_market_movers_fallback()` | `/market-data/` (`page-market-data.php`) | **NO** | `ipob_market_movers` (144 Hours + 24h stale) | Phase 2: Scraper-driven movers |
| `inc/ipo-performance.php:26-74`| `ipob_get_ipo_performance()` | `/listing-performance/` (`page-listing-performance.php`) | **NO** | `ipob_perf_<symbol>` (6 Hours) | Phase 2: Pre-computed daily batch |
| `inc/live-prices.php:46` | `ipob_get_live_price()` | Legacy card helper in `ipo-core.php:483` (not called in Theme 4) | **NO** | `ipob_live_price_<sym>` (1 Hour) | Deprecate |
| `inc/stock-action.php:32, 166` | `ipob_get_52week_high_low()`, `ipob_fetch_yahoo_quote()` | `/market-data/` (`page-market-data.php`) | **NO** | `ipob_stock_action_52w` (12 Hours) | Phase 2: Backend feed |

---

## 3. Proof of Home, Article, and Category Page Isolation

### A. Homepage (`front-page.php`):
- Line 26: Queries `$market = ipob_get_live_market_status();`.
- In `functions.php:233-319`: `ipob_get_live_market_status()` calls `ipob_get_markets_feed()` which fetches `https://api.ipobulletin.com/markets` (timeout 4s), cached for 5 minutes (`ipob_markets_feed_data`), falling back to 7-day stale cache with `" — "` failure fallback.
- Lines 15-24: Queries `IPOB_Data::get_open_ipos()` and `IPOB_Data::get_upcoming_ipos()`, both reading from the cached site bundle (`ipob_site_bundle_data`).
- **Grep Proof**: Zero occurrences of `ipob_fetch_yahoo_quote`, `ipob_fetch_yahoo_52week`, or `query1.finance.yahoo.com` in `front-page.php`, `header.php`, `footer.php`.

### B. Article Page (`single.php`):
- Renders standard WordPress post fields (`the_title()`, `the_content()`, `the_date()`, `the_post_thumbnail()`, comments).
- Audio slot reads `_ipob_audio_file` post meta.
- **Grep Proof**: Zero occurrences of any Yahoo fetcher or market feed function.

### C. Category Page (`archive.php`):
- Standard WordPress loop with `the_posts_pagination()`.
- **Grep Proof**: Zero occurrences of any Yahoo fetcher or market feed function.

---

## 4. Raw Yahoo JSON Responses (Proof of Sourced Figures)

From `data/raw_yahoo_quotes.json`:

### A. USD/INR (`INR=X`):
```json
{
  "currency": "INR",
  "symbol": "INR=X",
  "regularMarketPrice": 94.45,
  "previousClose": 94.45,
  "chartPreviousClose": 94.45,
  "regularMarketTime": 1792636350,
  "regularMarketChangePercent": 0.0,
  "exchangeTimezoneName": "Europe/London"
}
```

### B. Brent Crude (`BZ=F`):
```json
{
  "currency": "USD",
  "symbol": "BZ=F",
  "regularMarketPrice": 110.64,
  "previousClose": 108.82,
  "chartPreviousClose": 108.82,
  "regularMarketTime": 1792638236,
  "regularMarketChangePercent": 1.6724867,
  "longName": "Brent Crude Oil Last Day Financ"
}
```

### C. Gold Futures (`GC=F`):
```json
{
  "currency": "USD",
  "symbol": "GC=F",
  "regularMarketPrice": 4129.2,
  "previousClose": 4150.0,
  "chartPreviousClose": 4150.0,
  "regularMarketTime": 1792638420,
  "regularMarketChangePercent": -0.5012048,
  "longName": "Gold Dec 26"
}
```

### D. NIFTY 50 (`^NSEI`):
```json
{
  "currency": "INR",
  "symbol": "^NSEI",
  "regularMarketPrice": 22811.3,
  "previousClose": 22888.9,
  "chartPreviousClose": 22888.9,
  "regularMarketTime": 1792576800,
  "regularMarketChangePercent": -0.33902896,
  "shortName": "NIFTY 50"
}
```

---

## 5. Direct Answer: USD/INR ₹94.45 with +0.00% Explanation
**Why is USD/INR reported as 0.00% change?**
As shown above in the raw Yahoo JSON for `INR=X`:
- `regularMarketPrice`: **94.45**
- `previousClose`: **94.45**
- `regularMarketChangePercent`: **0.0**

**Calculation**:
$$\text{Change} = \frac{\text{regularMarketPrice} - \text{previousClose}}{\text{previousClose}} \times 100 = \frac{94.45 - 94.45}{94.45} \times 100 = 0.00\%$$

**Root Cause**:
At 08:02 IST (when the market snapshot was pulled), Indian interbank currency markets have not yet opened (RBI reference rate and domestic FX trading commence at 09:00 IST), and European/London desks are in pre-market overnight settlement. Yahoo Finance retains the previous day's official closing rate as both the active price and the benchmark close until morning price discovery begins. The calculation in `cloud/markets_feed.py` and the theme is mathematically correct based on the feed payload.
