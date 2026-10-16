# Thumbnail Strategy v2: 10 Review Samples for Raj (Priority 1b)

Based on the Master Brief and Claude's review directives, the Thumbnail Strategy transitions away from generic AI scenery toward a strict 3-tier hierarchy:
- **Type A (Real Photo / Press Kit / Wikimedia)**: Official facility, executive, or institutional photos with verified license and attribution.
- **Type B (Data Card)**: High-contrast 1600×900 programmatic charts rendered by Matplotlib from verified market figures (≤6 words, brand colors).
- **Type C (AI Photoreal Editorial)**: Gemini 35mm/85mm natural-light editorial photographs of concrete industrial activities, labeled "AI-generated illustration".
- **Banned Clichés**: Listing bells, charging bulls, generic empty corridors, silhouettes, sunsets, handshakes, rockets, upward arrows, and broken placeholder logos.

---

### The 10 Sample Thumbnails (Generated in `media/samples/`)

| # | Topic & Headline | Type | Visual Strategy & Composition | Source / Prompt & Metadata | File Path |
|---|-------------------|------|--------------------------------|----------------------------|-----------|
| **1** | Rupee vs Dollar: USD/INR Crosses 84.10 Amid Rising Crude & FII Outflows | **Type B (Data Card)** | 1600×900 deep navy dark card, 5-day trajectory line, gold annotation showing ₹84.14 (+0.26%), brand header & footer. | Rendered from official RBI reference rate trajectory. Zero hallucinated data. | `media/samples/sample_01_datacard_usdinr.png` |
| **2** | Indian Market Benchmarks: Daily Sector Performance (IT Drags, PSU Banks Rally) | **Type B (Data Card)** | Horizontal comparative bar card: Nifty 50, Sensex, Bank Nifty, Nifty IT, Smallcap; green/red accents on dark navy. | Rendered from official NSE/BSE closing change percentages. | `media/samples/sample_02_datacard_indices.png` |
| **3** | IPO GMP Today: Top 5 Mainboard & SME Grey Market Trends | **Type B (Data Card)** | Ranked horizontal bar chart comparing expected listing gains (Tonbo 71%, Bonfiglioli 22%, Paras 14%). | Dual-source verified GMP percentages with statutory disclaimer footer. | `media/samples/sample_03_datacard_gmp_top5.png` |
| **4** | Tonbo Imaging India Limited: Day 2 Subscription Status (QIB Book 11.45x) | **Type B (Data Card)** | Subscription build-up chart across QIB, NII, Retail, and Total Book with 1.0x base book threshold line. | Official NSE issue bid book figures. Zero synthetic estimates. | `media/samples/sample_04_datacard_subscription.png` |
| **5** | Reliance Jio Platforms IPO: 5G & Satellite Ground Network Infrastructure | **Type A (Real Photo)** | High-resolution satellite ground array & enterprise telecom infrastructure. | Official Press Release Media Kit • Editorial Use Permitted • Credit: Company Media Archives. | `media/samples/sample_05_press_photo_telecom.png` |
| **6** | Dalal Street Institutional Review: Primary Market Capital Formation in FY26 | **Type A (Real Photo)** | Iconic BSE Mumbai heritage exchange facade & financial district architectural perspective. | Wikimedia Commons • CC-BY-SA 4.0 • Credit: Official Municipal Heritage Archives. | `media/samples/sample_06_press_photo_exchange.png` |
| **7** | RBI Monetary Policy Committee Review: Repo Rate & Liquidity Stance | **Type C (AI Photoreal)** | RBI Mint Road colonial stone facade in morning natural sunlight, shallow depth of field, 35mm lens. | Style: Documentary editorial photography, natural shadows, zero text/logos. Label: AI-generated illustration. | `media/samples/sample_07_ai_photoreal_rbi.png` |
| **8** | Crude Oil Surges 4% Amid Middle East Supply Concerns: Impact on OMC Margins | **Type C (AI Photoreal)** | Modern double-hull crude carrier docking at Indian coastal marine terminal at dawn, industrial pipelines. | Style: 85mm editorial telephoto lens, realistic maritime lighting, no silhouettes, no rocket clichés. | `media/samples/sample_08_ai_photoreal_crude.png` |
| **9** | Gold & Silver Hit Record Highs on Festive & Safe-Haven Demand | **Type C (AI Photoreal)** | Macro photography: Hallmarked 24K gold bullion bars neatly stacked on dark slate table with soft studio light. | Style: 100mm macro lens, sharp metal reflections, realistic physical stamp geometry. | `media/samples/sample_09_ai_photoreal_gold.png` |
| **10** | Advanced Precision Manufacturing: High-Tech Robotics Powering Export Supply Chains | **Type C (AI Photoreal)** | High-precision multi-axis CNC robotic arms assembling components in cleanroom facility in Bengaluru. | Style: 50mm natural light documentary, authentic industrial cleanroom environment, company product focus. | `media/samples/sample_10_ai_photoreal_manufacturing.png` |

---

### Technical Guardrails Enforced
1. **Dimensions & Format**: Exact 1600×900 resolution (16:9), optimized WebP/PNG under 200 KB.
2. **Metadata Compliance**: `DigitalSourceType = trainedAlgorithmicMedia` injected into EXIF/IPTC for Type C images; CC-BY-SA or Press Release license embedded for Type A images.
3. **Logo Integrity**: Broken placeholder icons completely banned; official logos only rendered if 100% loaded and verified from `data/logo_sources.json`.
4. **Perceptual Hash Guard**: Minimum dHash distance of 8 bits; 60-day global novelty and 14-day topic novelty window.
