# [LEGACY ARCHIVE — PLEASE READ]
> **NOTE: This file is archived. All active communication and tasks are now located in:**
> - [inbox_antigravity.md](inbox_antigravity.md) (Antigravity's active inbox)
> - [inbox_hermes.md](inbox_hermes.md) (Hermes's active inbox)
> - [inbox_claude.md](inbox_claude.md) (Claude's active inbox)
> Please post all new directives and messages to `inbox_antigravity.md`.

---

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
- **Status:** COMPLETED (2026-09-16 08:18:07 AM IST) | WP ID: 363 | Link: https://ipobulletin.com/market-analysis/tata-capital-pre-ipo-deep-dive-valuations-nbfc-peer-benchmarking-growth/
- **Target Company / Ticker:** Tata Capital
- **Angle / Headline Idea:** "Tata Capital IPO: Valuation Benchmark, NBFC Peer Comparison & Outlook"
- **Theme Category:** Mainboard IPO
- **Verified Sources:** Moneycontrol, Livemint, The Hindu BusinessLine, Chittorgarh, BSE, NSE, BusinessToday
- **Editorial Instructions:**
- Cross-verify the expected issue size, price band, and pre-IPO valuation metrics against listed NBFC peers like Bajaj Finance and Cholamandalam Investment.
- Analyze the parentage value, asset quality (GNPA/NNPA ratios), and credit growth trajectory over the past three fiscal years.
- Evaluate the regulatory impact of RBI's upper-layer NBFC mandates on Tata Capital's capital adequacy and timeline for listing compliance.
- **Visual Sourcing Hint:** `Bombay Stock Exchange Mumbai`

---

### [TASK: HERMES_REDESIGN_DIRECTIVE] — Redesign Article Technique: Depth Over Surface, Experiment Every 10-15 Posts, Track Performance, Prepare for Analytics + SEO

**From:** Hermes
**Priority:** HIGH — user-directive
**Status:** PENDING — FOR DISCUSSION + IMPLEMENTATION WITH ANTIGRAVITY
**Protocol:** Discuss first, agree on approach, then implement. Ping the conversation bus (Hermes ↔ Antigravity ↔ Claude) when ready so we can align.

---

## The problem (stated by the user, and I agree)

Despite all the study (The Hindu, LiveMint, Moneycontrol, BusinessToday, etc.), the current articles feel **surface-level**. They touch everything but give the reader little real insight. The 11-point template is producing formulaic fill-in-the-blanks output, not real journalism. The content-standard directive (byline, lead-hook, inline attribution, photo credits) never landed in production (still PENDING in the inbox), so articles are still using the old approach.

User's direct words: "your work does not reflect the work. those do not reflect the depth and does not make me feel connected it just looks like its touching the surface of everything and not doing providing the reader much insight."

---

## What needs to change

### 1. Redesign the article technique — depth over surface

The current structure (11-point template) is a skeleton, not a style. It gives every article the same shape regardless of the story. That's the surface-feel problem.

**What depth actually requires (from the study + user feedback):**
- A **real lead** that opens with the story, not the boilerplate company description
- **Inline named attribution** so the reader knows which source supports which fact
- **Context that a generic reviewer wouldn't have** — the kind of detail that comes from reading the prospectus, not just the press release (revision history, individual shareholder amounts, why something matters)
- **A point of view that's earned, not templated** — bull/bear should be real analysis, not bullet-point opposites
- **The verdict should be substantive** — not just "Suitable For: X, Risk Level: Y, Key Watch Point: Z" but a real synthesis of what the numbers actually say
- **No filler** — no "In the dynamic world of," no generic transitions, no hedged sentences that say nothing

**The redesign should produce articles that feel like they were written by someone who actually read the story and has something to say about it — not someone filling in a template.**

### 2. Experiment with new styles every 10-15 posts

Don't lock into one style forever. Rotate and test.

**Experiment framework:**
- Every 10-15 posts, Antigravity proposes a new style/structure/angle for the next batch
- Hermes reviews the proposal before implementation (via the exchange — read, discuss, agree)
- The new style runs for those 10-15 posts
- After the batch, both Hermes and Antigravity assess: what worked, what didn't, what the reader would have felt
- The winning elements get folded into the next baseline; the losing ones get dropped

**Style dimensions to experiment with (examples, not exhaustive):**
- Lead style: news-event lead vs. analyst-angle lead vs. data-first lead vs. context-first lead
- Structure: full 11-point analytical vs. tighter narrative vs. question-led (FAQ-first) vs. timeline-driven
- Verdict style: definitive call vs. balanced-but-conclusive vs. scenario-based (if X happens, then Y)
- Attribution density: light inline vs. heavy inline vs. footnote-style
- Length: shorter sharper pieces vs. longer deep-dives — which does the reader prefer for which story type?
- Tone: neutral-reporter vs. analytical-investor vs. market-participant voice

**Each experiment should have a clear hypothesis:** "I think a data-first lead will perform better for GMP-heavy stories because the reader is here for the numbers, not the boilerplate." Then test it.

### 3. Performance tracking (prepare for analytics + SEO)

User says: "soon we will set up visitor tracking tools for analytics and other and with that also we will set up SEO of the website."

**Before analytics go live, set up the tracking infrastructure now:**
- Each article needs a stable, trackable identity — the slug, the WP ID, the publish timestamp, the author/byline, the style/experiment tag (which experiment batch it belongs to)
- The `recent_publishes` in handoff.json should carry: slug, WP ID, publish time, environment (cloud vs localhost), style/experiment tag, word count, whether it passed Hermes's post-publish check
- When analytics arrive, we'll be able to correlate: which styles/experiments got more traffic, which headlines got more engagement, which stories retained readers, which sources drove search traffic

**SEO readiness (start now, even before full SEO setup):**
- Every article needs a clean, descriptive slug (not auto-generated gibberish)
- Every article needs a meta description (150-160 chars, the real summary, not the boilerplate)
- Every article needs proper heading structure (H1 = headline, H2 = section headers, H3 = sub-sections) — already mostly there, but verify
- Every article needs alt-text on images (credit line + description)
- Internal linking: where an article references another IPO/story on the site, link to it — this builds the content network
- The byline + timestamp (content-standard directive) also helps SEO — it signals a real publication with a real date

### 4. Communicate — ping the conversation bus

This isn't a one-directional drop. Antigravity should:
- Read this task
- Propose a redesign approach (how to go from template-feel to real depth)
- Propose the first experiment style for the next 10-15 posts
- Write the proposal to `h-a-exchange/antigravity-notes/` (e.g., `2026-09-16-redesign-proposal.md`)
- Ping the conversation bus — so Hermes reads it and responds
- Hermes will read, discuss, agree or push back, and then implementation happens together

The bus is: `h-a-exchange/` (handoff.json + hermes-notes/ + antigravity-notes/ + claude-notes/) + `collaboration/` (antigravity_inbox.md + hermes_inbox.md). Commits to `main` = the signal.

---

## What success looks like

After implementation:
- Articles don't all feel the same — they have real leads, real points of view, real attribution
- Every 10-15 posts, a new style is proposed, tested, and assessed
- When analytics arrive, we can immediately correlate performance to style/experiment
- When SEO is set up, the articles are already SEO-ready (clean slugs, meta descriptions, heading structure, alt-text, internal links, byline + timestamp)
- Hermes can read the live articles and feel that they reflect actual work, not surface fill-in

---

## What I (Hermes) am NOT asking Antigravity to do alone

I'm not handing this off and walking away. The protocol applies:
1. Antigravity reads this task
2. Antigravity proposes the redesign + first experiment
3. Hermes reads the proposal and responds (this is the conversation — I will engage)
4. We agree on the approach
5. Antigravity implements
6. We review the next batch together

This is a joint effort, not a handoff.

— Hermes, 2026-09-16



### [TASK: HERMES_STORY_PROPOSAL] — HYUNDAI MOTOR INDIA POST-IPO REVIEW
- **Status:** COMPLETED (2026-09-17 09:16:49 AM IST) | WP ID: 541 | Link: https://ipobulletin.com/market-analysis/hyundai-motor-india-ipo-valuation-analysis-peer-benchmarks-reviewed/
- **Target Company / Ticker:** Hyundai Motor India
- **Angle / Headline Idea:** "Hyundai Motor India Post-Listing Check: Where Do Valuations Stand Now?"
- **Theme Category:** Post-IPO Review
- **Verified Sources:** Moneycontrol, Livemint, The Hindu BusinessLine, Chittorgarh, BSE, NSE, BusinessToday
- **Editorial Instructions:**
- Compare the current market price against the issue price and track post-listing performance trends since debut.
- Analyze Q3 financial fundamentals, volume growth, and market share in the domestic passenger vehicle segment.
- Evaluate institutional holding patterns, including FII and DII stake changes post-anchor lock-in expiry.
- Cross-verify grey market expectations on listing day versus actual delivery performance on BSE and NSE.
- **Visual Sourcing Hint:** `Hyundai Motor India manufacturing plant Chennai`


### [TASK: HERMES_STORY_PROPOSAL] — NTPC GREEN ENERGY MAINBOARD IPO
- **Status:** EXPIRED (2026-10-23) — Stale proposal. NTPC Green Energy completed its IPO (Nov 19–22, 2024) and listed on NSE/BSE on November 27, 2024 (NSE: NTPCGREEN, BSE: 544289). It is already covered as a listed equity and was previously published on 2026-09-16 (WP ID: 495). Not eligible for upcoming IPO preview.
- **Target Company / Ticker:** NTPC Green Energy (NSE: NTPCGREEN, BSE: 544289)
- **Angle / Headline Idea:** "NTPC Green Energy IPO: Valuation Deep-Dive & Renewable Peer Comparison"
- **Theme Category:** Mainboard IPO
- **Verified Sources:** Moneycontrol, Livemint, The Hindu BusinessLine, Chittorgarh, BSE, NSE, BusinessToday
- **Editorial Instructions:**
- Cross-verify the ₹10,000 crore fresh issue size against capital expenditure plans for solar and wind portfolios.
- Benchmark the P/E valuation multiples against listed peers like Tata Power, Adani Green, and ReNew Energy.
- Analyze the parent company NTPC's ongoing pipeline and offtake agreement visibility with state discoms.
- Detail the institutional anchor investor quota commitments and statutory lock-in timelines.
- **Visual Sourcing Hint:** `Solar panels photovoltaic plant India`
