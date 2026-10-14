# Claude Code Project Guide — IPO Bulletin Automation (`ipobulletin.com`)

## 1. Project Overview & Architecture
This repository contains the end-to-end autonomous publishing, primary market data aggregation, SEO/GEO/AEO visibility, and WordPress integration engine for **IPO Bulletin** (`https://ipobulletin.com`), India's independent IPO news and equity research desk.

- **Primary Website**: `https://ipobulletin.com`
- **WordPress REST API**: `https://ipobulletin.com/wp-json/wp/v2/`
- **Primary Data Sources**: NSE India, BSE India, SEBI Filings, IPOAlerts, IPOFetch.
- **Repository Branch**: `main` (`origin/main`)

---

## 2. Key Directories & Modules
- `seo/`:
  - `ai_schema_builder.py`: Multi-entity Schema.org generator (`NewsArticle`, `Dataset`, `FAQPage`, `FinancialProduct`, and `build_brand_authority_schema()` for Google & Bing Brand Entity + 6 Indented Sitelinks).
  - `neilpatel_elements.py`: Complete Neil Patel 8-element SEO/GEO/AEO optimization, scoring, and keyword injection suite.
  - `indexnow_client.py`: Multi-engine IndexNow protocol client (`api.indexnow.org`, `www.bing.com/indexnow`).
  - `submit_all_urls.py`: Batch submission of canonical pillar hubs and historical posts to IndexNow, Google Indexing API, and WebSub.
  - `search_engine_pinger.py`: Real-time WebSub / PubSubHubbub pinger for Google and RSS syndicators.
- `research/`:
  - `ipo_calendar_updater.py`: Autonomous data pipeline that fetches live exchange feeds, classifies issues (Open, Upcoming, Awaiting Listing, Listed), updates WordPress pages (`/ipo-calendar/`, `/open-ipos/`, `/gmp-tracker/`, `/subscription-tracker/`, `/about-us/`, `/contact-us/`, etc.), injects responsive CSS, syncs the global footer layout widget (`custom_html-4` in `footer-1`), and pings IndexNow + WebSub.
  - `listed_register.py`: NSE/BSE listed securities registry to prevent republishing already listed stocks.
  - `fallback_topics.py`: High-intent fallback topics for off-market hours.
- `content/`:
  - `article_generator.py`: Generates SEBI-compliant, highly-grounded IPO news articles with all 8 Neil Patel elements.
  - `publish_pace.py`: Hourly publication pacing governor respecting `DAILY_POST_CAP = 10`.
  - `date_grounding.py`: Strict Indian Standard Time (IST) date validation and temporal consistency guards.
- `quality/`:
  - `publish_rules.py`: Pre-publication checks, duplicate topic prevention, and thin-content filters.
- `wp-plugin/ipob-hubs/`:
  - `ipob-hubs.php` & `includes/seo.php`: WordPress companion plugin for thin-page guards (`noindex,follow`), keyword H1 overrides, canonical links, OpenGraph tags, and front-page Brand Authority schema injection.
- `skills/neilpatel-seo-ai-visibility/`:
  - Comprehensive documentation of the 8 SEO/AEO/GEO elements, keyword architecture, and AI visibility checklist.

---

## 3. Strict Development Rules & Constraints
1. **Never edit WordPress theme files directly**: All UI enhancements, responsive styling, and layout deduplication must be executed via `wp-plugin/ipob-hubs` or the server-rendered global layout widget (`sync_global_layout_widget()` in `research/ipo_calendar_updater.py`).
2. **Statutory SEBI Compliance**: Every generated article and public page MUST preserve non-negotiable disclaimers: informational and educational purposes only; IPO Bulletin is not a SEBI-registered investment adviser or research analyst; no assured returns or investment advice.
3. **Pacing Watchdog**: Maintain `DAILY_POST_CAP = 10` unless explicitly instructed otherwise.
4. **Testing Before Committing**: Run `python -m pytest tests/test_neilpatel_seo_elements.py tests/test_nse_upcoming.py` before pushing.
5. **Encoding Guardrail**: In PowerShell or CLI scripts, always reconfigure `sys.stdout` to UTF-8 (`sys.stdout.reconfigure(encoding='utf-8')`) when handling Indian Rupee (`₹`) symbols.

---

## 4. Common CLI Commands
- Run test suite:
  ```powershell
  python -m pytest tests/test_neilpatel_seo_elements.py tests/test_nse_upcoming.py -q
  ```
- Run autonomous utility sync (IPO Calendar, Open IPOs, Footer, Sitelinks Schema, IndexNow):
  ```powershell
  python -c "import sys; sys.stdout.reconfigure(encoding='utf-8'); from research.ipo_calendar_updater import update_all_utility_trackers; update_all_utility_trackers()"
  ```
- Batch submit all URLs to Bing IndexNow & Googlebot:
  ```powershell
  python seo/submit_all_urls.py
  ```
