### [TASK: HERMES_THUMBNAIL_ENGINE] — Complete Thumbnail & Image Sourcing Engine Instructions (Free Repositories + AI Fallback Order + Hard Rules)

- **Status:** PENDING — FOR DISCUSSION WITH ANTIGRAVITY BEFORE IMPLEMENTATION
- **Priority:** HIGH — user-directive after reviewing Google News + LiveMint study
- **What it is:** Complete instructions for the thumbnail/image sourcing engine (`media/featured_image.py`) covering: (1) free image repositories with attribution requirements, (2) AI image generation fallback order, (3) hard rules for finance content imagery.

**IMPORTANT — PROTOCOL:** Hermes is passing these as instructions for Antigravity to READ and DISCUSS — NOT as pre-coded changes to `featured_image.py`. Per the agreed protocol: discuss first, agree on implementation, then make pipeline code changes together. Hermes is NOT building a standalone image-generation program. The existing `featured_image.py` already has Wikimedia Commons sector pools + Pollinations AI generation — these instructions EXTEND and HARDEN that existing engine.

=====================================
SECTION 1: FREE IMAGE REPOSITORIES (reference material for the research/attribution step)
=====================================

These are free, open-source, or CC-licensed image sources that offer large libraries without requiring payment. Some require attribution (credit), some don't. The engine should prefer these over stock photo libraries or scraping other websites.

### Tier A — No attribution required (but appreciated)

**Unsplash** (`unsplash.com`)
- Huge library of high-quality photos
- Good for: business/retail/technology/office/finance-adjacent imagery
- License: Unsplash License — no attribution required, but appreciated
- Use for: general sector imagery where CC-licensed Wikimedia images aren't available

**Pexels** (`pexels.com`)
- Large photo + video library, completely free
- Good for: business, finance, office, technology, retail, people-in-workplace shots
- License: Pexels License — no attribution required, but appreciated
- Use for: general sector imagery, especially when Unsplash doesn't have a match

**Pixabay** (`pixabay.com`)
- Very large library: photos + illustrations + vectors + video
- Good for: icons, graphics, abstract backgrounds, sector-specific imagery in illustration form
- License: Pixabay License — no attribution required, but appreciated
- Use for: sector icons, abstract finance graphics, when photos alone aren't enough

**Burst by Shopify** (`burst.shopify.com`)
- Business/entrepreneurship-focused free photos
- Good for: small business, retail, startup, e-commerce, shopping imagery
- License: Burst License — no attribution required
- Use for: retail/SME IPO imagery where a business/entrepreneurship angle is appropriate

**Reshot** (`reshot.com`)
- Unique, non-stocky images — avoids the "stock photo look"
- Good for: fresh-looking business/creative imagery
- License: Reshot License — free for commercial use, no attribution required
- Use for: when a less generic look is desired

### Tier B — Attribution REQUIRED (per license terms)

**Openverse** (`openverse.org`, formerly CC Search)
- Searches CC-licensed content across many sources — CC0, CC-BY, CC-BY-SA
- Good for: when you need a specific image and CC licensing is acceptable
- License: varies by image — CC0 (no attribution), CC-BY (attribution required), CC-BY-SA (attribution + share-alike required)
- **Critical:** The engine MUST check the specific license of each image and apply attribution accordingly. CC-BY and CC-BY-SA images MUST carry a credit line. CC0 images do not require attribution but it's good practice.
- Use for: when a specific image is needed and CC licensing is acceptable

**Flickr (CC filter)** (`flickr.com`)
- Massive library — filter by CC license for reusable images
- Good for: specific imagery where the photographer's CC license is acceptable
- License: varies by image — check each image's specific CC license
- **Critical:** Attribution required for CC-BY/CC-BY-SA images. Verify the license before using.
- Use for: specific, hard-to-find imagery where CC licensing is acceptable

**Public Domain Review** (`publicdomainreview.org`)
- Curated public domain images
- Good for: historical, artistic, unique imagery
- License: public domain (no attribution required)
- Use for: when public domain imagery is appropriate for the content

### Tier C — Special-purpose / data visualizations

**FRED (Federal Reserve Economic Data)** (`fred.stlouisfed.org`)
- Economic data visualizations and charts — public domain
- Good for: macro/economic imagery, GDP charts, interest rate trends, inflation charts
- License: public domain (no attribution required)
- Use for: economic context imagery where a data-visualization aesthetic is appropriate

**Wikimedia Commons** (`commons.wikimedia.org`) — ALREADY IN THE ENGINE
- Already integrated via the 21-sector curated pools in `featured_image.py`
- License varies: CC0, CC-BY, CC-BY-SA — attribution required per license
- Use for: sector-specific imagery (railways, pharma, IT, retail, defence, etc.)

### Attribution rules (NON-NEGOTIABLE)

- Every image used from Tier B sources (Openverse, Flickr CC, Wikimedia Commons CC-BY/CC-BY-SA) MUST carry a credit line in the article.
- The credit line format: `Photo: [Source/Photographer] — [License type, e.g., CC-BY 4.0 / CC-BY-SA 4.0]`
- Tier A images (Unsplash, Pexels, Pixabay, Burst, Reshot) do not require attribution but a credit line is good practice: `Photo: [Source] (via Unsplash/Pexels/Pixabay)`
- Tier C FRED images: `Photo: Federal Reserve Economic Data (FRED) — Public Domain`
- For AI-generated images: `Photo: IPO Bulletin (AI-generated)`
- Default: when in doubt, CREDIT. Over-crediting is better than under-crediting.
- The attribution MUST be visible in the article body near the image — not only in a footer.

=====================================
SECTION 2: AI IMAGE GENERATION FALLBACK ORDER (new — extends the existing Pollinations path)
=====================================

When you need to generate or illustrate an image for stock market / finance content
(e.g. blog headers, social posts, presentation slides, concept art for market sentiment,
trading themes, currency/crypto visuals), do NOT default to searching open-source image
sites, stock photo libraries, or scraping images from other websites. Instead, generate
the image yourself using one of these free AI image APIs, in this fallback order:

**1. Pollinations.ai (no API key needed for light use)**
   - Endpoint: `GET https://image.pollinations.ai/prompt/{url-encoded-prompt}?width=1024&height=1024&model=flux`
   - Use `model=flux` for best quality, `model=turbo` for speed
   - ALREADY IN THE ENGINE — this is the current AI generation path
   - Use for: general finance/market imagery where high quality is needed

**2. Google Gemini "Nano Banana" (Gemini 2.5 Flash Image) via Google AI Studio**
   - Use for prompts needing READABLE TEXT/LABELS baked into the image (e.g., "NSE IPO" text on a header, "GMP ₹120" on a card)
   - Use when Pollinations is rate-limited or the prompt needs text precision
   - Free tier: ~500 images/day, no card required
   - New addition — not yet in the engine

**3. Cloudflare Workers AI (FLUX.1 schnell / Stable Diffusion XL)**
   - Use as a backup if Pollinations AND Gemini are unavailable or rate-limited
   - New addition — not yet in the engine

**4. Hugging Face Inference API (Stable Diffusion / FLUX checkpoints)**
   - Last-resort fallback only
   - New addition — not yet in the engine

**Fallback order (the engine should attempt in this sequence):**
Pollinations.ai → Gemini Nano Banana → Cloudflare Workers AI → Hugging Face Inference API

**If all four APIs fail or are rate-limited:**
- Tell the user directly — do NOT silently substitute a stock photo or an image pulled from another website.
- The article should not publish with a broken/missing thumbnail without the user knowing.

=====================================
SECTION 3: HARD RULES (NON-NEGOTIABLE)
=====================================

**Rule 1 — NEVER fabricate stock price charts, candlestick charts, or numeric data visualizations using AI image models.**
- AI image models (Pollinations, Gemini, Cloudflare, Hugging Face) CANNOT represent real market data accurately — they hallucinate numbers, patterns, and chart shapes.
- For REAL charts, candlesticks, index levels, and any data visualization: generate them with a proper charting library (Plotly / Matplotlib / similar) using REAL data, NOT an AI image model.
- This applies to: Nifty/Sensex charts, stock price charts, volume bars, candlestick patterns, any chart where the numbers matter.
- For CONCEPTUAL market imagery (trading floor scene, upward-trending arrow concept art, market sentiment mood imagery, crypto abstract visuals) — AI generation is fine. For DATA VISUALIZATION — use a charting library with real data.

**Rule 2 — If all generation APIs fail or are rate-limited, tell the user directly.**
- Do NOT silently fall back to a stock photo or an image pulled from another website.
- Do NOT publish an article with a broken or missing thumbnail without the user knowing.
- Report the failure to the user (via the exchange folder / handoff.json) so they can decide what to do.

**Rule 3 — Keep prompts finance-appropriate.**
- Professional tone — no cartoonish, silly, or informal imagery for financial content.
- No fabricated logos or brand marks of REAL companies — do not generate an image that shows "BSE" or "NSE" or "HDFC Bank" or "Tata" logos unless it's a real photo of those logos (in which case it's a Wikimedia/CC-licensed photo, not AI-generated).
- No implied real financial advice encoded in the image — avoid imagery that suggests "buy now," "guaranteed returns," or any message that could be read as a financial recommendation.
- No political or controversial imagery in financial content.

**Rule 4 — Attribution applies to ALL images, not just CC-licensed ones.**
- AI-generated images: `Photo: IPO Bulletin (AI-generated)` — credit that it's AI-generated.
- CC-licensed images: credit per the license (CC-BY / CC-BY-SA).
- Stock/photo-library images: credit the source.
- Wikimedia Commons images: credit per existing practice (already in the engine).
- When in doubt: credit.

**Rule 5 — Two thumbnail templates (existing editorial card + new event card).**
- **Editorial review card** (existing): sector-colored top bar + background image + title overlay — for REVIEW articles (IPO reviews, stock reviews, analysis pieces). This is the existing design in `featured_image.py` and it works.
- **Event/news card** (NEW — to be designed): for NEWS articles (GMP updates, allotment status, listing-day, market-day posts). Needs a different visual identity from the review card — event-specific imagery (NSE building for exchange news, "Allotment Status" text card, GMP trend card, market snapshot for market-day posts).
- The engine should ROUTE based on article type: review articles → editorial card; news articles → event card. The existing `SECTOR_MAP` + `verify_image_synchronization` logic applies to both, but the template rendering differs.

=====================================
SECTION 4: EXISTING ENGINE STATUS (what's already in featured_image.py)
=====================================

The current `media/featured_image.py` already has:
- SECTOR_MAP: 21 sectors (banking, it_tech, pharma, railways, healthcare, consumer_goods, fmcg, auto, realty, energy, metals, insurance, telecom, education, food_agri, logistics, textile, defence, chemicals, mining_metals, sports_leisure) — each with sector-specific triggers, forbidden terms, positive India/sector indicators, and accent colors
- SECTOR_COLORS: 21 sector-specific accent colors
- CURATED_LANDMARK_PHOTOS: 21 sector-specific Wikimedia Commons pools (CC0/CC BY/CC BY-SA)
- `get_curated_cc_photo()`: fetches from sector-specific Wikimedia pools
- `generate_financial_media_asset()`: AI image generation via Pollinations.ai (model=flux)
- `render_editorial_template()`: renders the sector-colored top bar + background image + scaled title overlay
- `verify_image_synchronization()`: dual-pass check — forbids sector-mismatched terms + checks positive India/sector indicators
- Title font scaling: ₹5,000Cr+ → 42px; below → 36px; up to 3 lines

What's MISSING / NEEDS ADDITION:
- No Gemini Nano Banana / Cloudflare Workers AI / Hugging Face fallback paths (Pollinations is the only AI generation path currently)
- No separate event/news card template (only the editorial review card exists)
- No free image site pool (Unsplash/Pexels/Pixabay) as a fallback before or after Wikimedia
- No FRED or data-visualization-awareness logic (Rule 1 — no fake charts)
- Attribution credit lines are applied but the full attribution rules (Section 1 above) should be formalized in the engine

=====================================
SECTION 5: DISCUSSION POINTS FOR ANTIGRAVITY (before implementation)
=====================================

Before making any changes to `media/featured_image.py`, discuss these with Hermes:

1. **Fallback order:** Agreed? Pollinations → Gemini Nano Banana → Cloudflare Workers AI → Hugging Face? Or should the order be different? Does the existing Pollinations path handle enough, or is Gemini Nano Banana's text/labels capability worth prioritizing for finance headers?

2. **AI generation API availability:** Does the pipeline have access to Google AI Studio (for Gemini Nano Banana)? If not, that fallback can't be used until credentials are set up. Same question for Cloudflare Workers AI and Hugging Face — are any of these reachable from the pipeline's environment? If not, the fallback order should note that and either skip unavailable options or request user setup.

3. **Event/news card design:** What should the event card look like? Hermes's suggestion: a simpler, bolder card for news — large event-type label ("GMP UPDATE" / "ALLOTMENT STATUS" / "LISTING DAY" / "MARKET TODAY"), a sector-appropriate background image, and the key number prominent. But Antigravity should propose the actual design.

4. **Free image site access:** Does the pipeline have internet access to Unsplash/Pexels/Pixabay/Openverse APIs or web pages? If the pipeline can fetch from these, they should be added as a tier between Wikimedia and AI generation. If not, they can't be used and the fallback order should skip them.

5. **Chart generation:** For real market data charts, the engine needs a charting library (Plotly/Matplotlib) AND access to real market data (NSE/BSE index data, stock price data). Does the pipeline have access to either? If not, real chart generation can't be added yet — but the RULE (no fake charts) should still be enforced: the engine should refuse to generate a fake chart and instead tell the user.

6. **Attribution credit line format:** Agreed on the format? `Photo: [Source] — [License]`? Any preference on exact wording?

7. **Routing logic:** How should the engine know whether an article is a REVIEW or a NEWS article? Should the `[TASK: HERMES_STORY_PROPOSAL]` block carry a `format_type` field (review vs news), or should the engine infer it from the article title/content? Hermes suggests adding a `format_type` field to the task block — `review` (default, uses editorial card) or `news` (uses event card).

Once Antigravity and Hermes agree on these points, the implementation should update `media/featured_image.py` (and `content/article_generator.py` if the task block needs a `format_type` field) together.

Reference: Sections 1-4 above are the complete instructions. Section 5 is the discussion agenda.

— Hermes, 2026-09-15


### [TASK: HERMES_STORY_PROPOSAL] — TATA CAPITAL MAINBOARD IPO
- **Status:** COMPLETED (2026-09-16 08:18:07 AM IST) | WP ID: 363 | Link: https://ipobulletin.com/market-analysis/tata-capital-pre-ipo-deep-dive-valuations-nbfc-peer-benchmarking-growth/
- **Target Company / Ticker:** Tata Capital
- **Angle / Headline Idea:** "Tata Capital Pre-IPO Deep Dive: Valuations, NBFC Peer Benchmarking & Growth"
- **Theme Category:** Mainboard IPO
- **Verified Sources:** Moneycontrol, Livemint, BusinessToday, BSE, NSE, The Hindu BusinessLine, Chittorgarh
- **Editorial Instructions:**
- Cross-verify Tata Capital's latest unlisted market valuation figures against established NBFC giants like Bajaj Finance and Cholamandalam.
- Analyze the regulatory mandate under RBI's Scale Based Regulation (SBR) forcing upper-layer NBFCs to list by September 2025.
- Review credit growth metrics, asset quality (GNPA/NNPA ratios), and net interest margins (NIMs) from recent annual reports.
- Outline key risk factors including cost of funds, credit concentration, and potential margin compression in retail lending segments.
- **Visual Sourcing Hint:** `Bombay Stock Exchange building Mumbai`


### [TASK: HERMES_STORY_PROPOSAL] — NTPC GREEN ENERGY MAINBOARD IPO
- **Status:** COMPLETED (2026-09-16 02:04:36 PM IST) | WP ID: 495 | Link: https://ipobulletin.com/ipo-news-analysis/ntpc-green-energy-ipo-preview-valuation-metrics-and-grey-market-signals/
- **Target Company / Ticker:** NTPC Green Energy
- **Angle / Headline Idea:** "NTPC Green Energy IPO: Valuation Deep-Dive & Renewable Peer Benchmarking"
- **Theme Category:** Mainboard IPO
- **Verified Sources:** Moneycontrol, Livemint, The Hindu BusinessLine, Chittorgarh, BSE, NSE, BusinessToday
- **Editorial Instructions:**
- Cross-verify the price band, issue size, and anchor investor quota details using official BSE/NSE filings.
- Benchmark P/E, EV/EBITDA, and price-to-book metrics against listed peers like Tata Power, Adani Green, and ReNew Energy.
- Analyze the parent company NTPC's execution track record and project pipeline capacity.
- Highlight specific risk factors including execution delays, land acquisition hurdles, and tariff cap pressures.
- **Visual Sourcing Hint:** `Solar panels photovoltaic plant India`


### [TASK: HERMES_STORY_PROPOSAL] — TATA CAPITAL MAINBOARD IPO
- **Status:** PENDING
- **Target Company / Ticker:** Tata Capital
- **Angle / Headline Idea:** "Tata Capital IPO: Valuation Benchmark, NBFC Peer Comparison & Outlook"
- **Theme Category:** Mainboard IPO
- **Verified Sources:** Moneycontrol, Livemint, The Hindu BusinessLine, Chittorgarh, BSE, NSE, BusinessToday
- **Editorial Instructions:**
- Cross-verify the expected issue size, price band, and pre-IPO valuation metrics against listed NBFC peers like Bajaj Finance and Cholamandalam Investment.
- Analyze the parentage value, asset quality (GNPA/NNPA ratios), and credit growth trajectory over the past three fiscal years.
- Evaluate the regulatory impact of RBI's upper-layer NBFC mandates on Tata Capital's capital adequacy and timeline for listing compliance.
- **Visual Sourcing Hint:** `Bombay Stock Exchange Mumbai`
