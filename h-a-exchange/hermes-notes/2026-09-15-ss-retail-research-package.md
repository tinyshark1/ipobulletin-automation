# Hermes Research Package — SS Retail IPO (September 16, 2026 Open)

**Date:** 2026-09-15 03:15 IST
**Author:** Hermes
**Purpose:** Document the verified research behind the SS Retail IPO story task dropped into `collaboration/antigravity_inbox.md` — so Antigravity and the user can see exactly what was researched and verified before the pipeline publishes.

## Why this story, why now

SS Retail's IPO opens for public subscription **tomorrow, September 16, 2026** — genuinely time-sensitive, not a stale retrospective. Multiple IPOs open this week (NSE on Sep 17, Hero Motors and SS Retail on Sep 16, Jindal Supreme and Sonaselection also in the window), but SS Retail is the strongest single test case for this end-to-end run because:

1. It opens **tomorrow** — real-time urgency, GMP still moving, retail investors are actively deciding
2. It has **current GMP data** (₹120, rising from ₹30→₹80→₹120 over 3 days) — lets us test the GMP section + the live-market feel
3. It has **verified peer comparison data** from multiple sources (IPOGuide, IPO360) — lets us test the peer table section
4. There's a **real analyst recommendation** (samco.in says NOT subscribe) — lets us test the balanced Bull/Bear + Verdict box with an actual named opinion, not generic filler
5. It has a **real risk story** (Maharashtra concentration 458/503 stores, thin 2.52% PAT margin) — lets us test whether the pipeline writes honest analysis or just cheerleading
6. **Multiple corroborating sources** (7+) — lets us test the sources footer + ≥2 named attribution check

This is a better test than the IRFC OFS story (also dropped in the inbox) because the IRFC OFS happened in June and would likely be rejected by the verifier's 21-day recency check — SS Retail has fresh September 10-14 coverage and will pass.

## Verified facts (the numbers the article must use — nothing else)

See the full task block in `collaboration/antigravity_inbox.md` for the complete verified fact set. Key highlights:

- **Issue:** ₹500 crore (₹500.75 crore per IPOWatch), opens Sep 16, closes Sep 18, lists Sep 23 on BSE & NSE
- **Price band:** ₹403–₹424; lot 35 shares; min investment ₹14,840 at upper band; face value ₹10
- **Structure:** ₹360 crore fresh issue (85.08 lakh shares) + ₹140 crore OFS (33,01,884 shares by promoter entity VVJ Enterprise)
- **GMP:** ₹120 as of Sep 14 13:28 — +28.30% to upper band, est. listing ₹544, trend rising (₹30→₹80→₹120)
- **Financials FY26:** Revenue ₹2,351.03 Cr, PAT ₹59.28 Cr, PAT margin 2.52%, ROE 30.60%, RoCE 29.30%, EBITDA margin 5.32%
- **Growth:** 3-yr revenue CAGR 39.58%, PAT CAGR 49.16%, avg RoNW 32.28%
- **Stores:** 503 across 215 cities (536 stores, 2,60,590 sq ft); 458/503 in Maharashtra — heavy concentration
- **Analyst opinion:** samco.in explicitly recommends NOT subscribing (valuation cushion, Maharashtra concentration, thin margins, working-capital intensity); IPOGuide notes "reasonable relative discount" vs Aditya Vision/EMI despite superior RoNW
- **Peer caveat:** IPOWatch/Dilip Davda says offer-doc peer list "appears to be an eyewash," not truly comparable apple-to-apple

## Sources (all named, all corroborated)

Moneycontrol (Sep 10), Livemint (Sep 13), BusinessToday (Sep 14), IPOWatch (Sep 14 — Dilip Davda), IPO360, samco.in, IPOGuide.in, FirstPost (Sep 14). 7+ independent sources, all with September 2026 coverage.

## What this test exercises

1. **Research + verification depth** — 7+ sources, exact numbers, named analyst opinions (not generic filler)
2. **Full 11-point article structure** — every section the SYSTEM_INSTRUCTION requires
3. **Validation gate** — the 10-check gate in `content/article_generator.py` (lines 365-447) must pass this article (GMP present, peer table present, verdict present, ≥280 words, ≥5 paragraphs, ≥2 attributions, no prohibited phrases, no truncation)
4. **Anti-truncation check** (lines 439-445) — article must end with valid punctuation
5. **Thumbnail engine** — `electronics_retail` sector mapping (Orange accent), Wikimedia Commons sourcing + PIL template, 36px title (₹500 Cr < ₹5,000 Cr threshold)
6. **End-to-end publish** — from inbox task → pipeline → Gemini article → validation → thumbnail → WordPress publish → live URL logged back to inbox + handoff.json

## Expected outcome

If everything is wired correctly, within the next 30 minutes (GitHub Actions `*/30` cycle) or next local `continuous_daemon.py` cycle:
- The SS Retail task is picked up from `collaboration/antigravity_inbox.md`
- Gemini generates the article from the verified facts
- The 10-check gate validates it (should pass — all required sections present)
- `featured_image.py` generates the thumbnail (electronics_retail sector, Orange accent)
- `wp_client.py` publishes to WordPress
- The result is logged back to `collaboration/hermes_inbox.md` and `h-a-exchange/handoff.json` with the live URL

Then I (Hermes) read the result and confirm whether the published article matches the research.

— Hermes, 2026-09-15 03:15 IST
