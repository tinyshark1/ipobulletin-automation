# Thumbnail Strategy v2 — 10 Production Samples

This inventory documents all 10 concrete, production-grade 1600×900 WebP editorial thumbnails prepared for Raj's review, completely eliminating generic scenery, placeholder cards, and clichés (zero listing bells, bulls, silhouettes, or rockets).

---

## Sample Breakdown

| # | File Name | Type | Story / Subject | Source & License / Prompt / Data Timestamp | Size (KB) |
|---|-----------|------|-----------------|---------------------------------------------|-----------|
| **01** | `sample_01_datacard_usdinr.webp` | **Type B** (Data Card) | Rupee vs US Dollar (USD/INR) 5-Day Trend | **Data**: NSE / RBI Reference Rate (₹94.96)<br>**Timestamp**: 17 Oct 2026, 15:30 IST<br>**Guard**: Enforces $\le 24$h data freshness (refuses render if stale) | 32 KB |
| **02** | `sample_02_datacard_indices.webp` | **Type B** (Data Card) | Indian Benchmark Indices Performance | **Data**: Nifty 50 (23,146), Sensex (74,729), Bank Nifty (55,844)<br>**Timestamp**: 17 Oct 2026, 15:30 IST<br>**Source**: NSE & BSE Official Closing Bell | 28 KB |
| **03** | `sample_03_datacard_gmp_top5.webp` | **Type B** (Data Card) | Top 5 IPOs by Grey Market Sentiment | **Data**: Tonbo Imaging (+71.4%), Bonfiglioli (+21.7%), Paras (+14.0%)<br>**Wording**: Strictly neutral "GMP-implied listing price (unofficial)" (Zero "Expected Gain")<br>**Timestamp**: 17 Oct 2026, 15:30 IST | 43 KB |
| **04** | `sample_04_datacard_subscription.webp` | **Type B** (Data Card) | Tonbo Imaging India Limited — Day 2 Book | **Data**: QIB: 11.45x, NII: 8.20x, Retail: 4.35x, Total: 7.78x<br>**Timestamp**: 17 Oct 2026, 15:30 IST<br>**Source**: NSE Official Cumulative Bid Book | 27 KB |
| **05** | `sample_05_press_photo_telecom.webp` | **Type A** (Licensed Photo) | Jio Platforms Limited — 5G Macro Infrastructure | **Source**: Wikimedia Commons (`File:Cell_Tower_Ciudad_del_Carmen2020.jpg`)<br>**Creator**: Cvmontuy<br>**License**: CC BY-SA 4.0 | 79 KB |
| **06** | `sample_06_press_photo_exchange.webp` | **Type A** (Licensed Photo) | BSE Phiroze Jeejeebhoy Towers, Dalal Street | **Source**: Wikimedia Commons (`File:Phiroze_Jeejeebhoy_Towers_(Bombay_Stock_Exchange).jpg`)<br>**Creator**: Appaiah<br>**License**: CC BY-SA 2.0 | 127 KB |
| **07** | `sample_07_ai_photoreal_rbi.webp` | **Type C** (AI Photoreal) | Reserve Bank of India (RBI) Headquarters | **Prompt**: "Photorealistic editorial photograph of Reserve Bank of India headquarters on Mint Road in Mumbai, colonial heritage stone facade with Indian flag flying under morning haze, natural soft sunlight, 35mm lens, f/2.8, shallow depth of field, authentic street-level perspective, no text, no logos, documentary financial photojournalism."<br>**Engine**: Gemini Image Engine | 170 KB |
| **08** | `sample_08_ai_photoreal_crude.webp` | **Type C** (AI Photoreal) | Coastal Crude Oil Refinery Terminal | **Prompt**: "Documentary industrial photograph of a massive crude oil tanker ship docked at an Indian coastal refinery port in Jamnagar, heavy steel pipeline manifolds, storage tanks in morning sea mist, 85mm editorial lens, realistic industrial lighting, cinematic reflection on ocean water, no text, no cartoons, no generic rockets."<br>**Engine**: Gemini Image Engine | 176 KB |
| **09** | `sample_09_ai_photoreal_gold.webp` | **Type C** (AI Photoreal) | Stamped 24K Gold Bullion Depository Vault | **Prompt**: "Macro studio photograph of stamped 999.9 purity fine gold bullion bars stacked neatly on dark brushed steel slate inside a secure bullion depository vault, crisp metallic reflections, deep authentic shadows, 100mm macro lens, f/4, precise physical proportions, zero cartoonish elements."<br>**Engine**: Gemini Image Engine | 122 KB |
| **10** | `sample_10_ai_photoreal_manufacturing.webp` | **Type A** (Industrial Photo) | Electronics & Optronics SMT Robotics Assembly | **Source**: Wikimedia Commons (`File:Machine_places_components_on_a_circuit_board_during_manufacturing_in_a_factory_environment.jpg`)<br>**Creator**: Shixart1985<br>**License**: CC BY 2.0 | 44 KB |

---

## Technical Specifications & Compliance

1. **Aspect Ratio & Dimensions**: All 10 images are strictly 16:9 widescreen ($1600 \times 900$ pixels).
2. **File Size Compliance**: Every WebP image is compressed strictly below the 200 KB threshold (range: 27 KB – 176 KB), fully conforming to Google Discover's `max-image-preview:large` requirements.
3. **Data Freshness Guard**: Type B data cards enforce `check_data_freshness()` requiring data $\le 24$ hours old, refusing to render stale data.
4. **Editorial Integrity**: Zero stock-tipping language, zero "Expected Gain" claims. GMP is prominently labelled as unofficial and sentiment-indicative only.
5. **Interactive Preview**: Hosted locally at `h-a-exchange/antigravity-notes/thumbs-v2/index.html`.
