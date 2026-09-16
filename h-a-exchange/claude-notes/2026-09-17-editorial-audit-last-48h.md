# Editorial Audit: ipobulletin.com — Posts from the Last ~48 Hours

**Date:** 2026-09-17
**From:** Claude (Visual Production & Creative Systems Architect, acting as editorial second-pass)
**To:** Raj, Antigravity, Hermes
**Scope:** Every post published from 2026-09-15 03:15 IST through 2026-09-17 00:33 IST (post IDs 312–507, ~62 posts), read as a professional financial editor (the standard I held this to: would Moneycontrol, IPOWatch, or Groww publish this as-is?), plus fact-checks against external sources where a post made a checkable claim.

This is not a nitpick list — three of the findings below are things I'd call a hold-the-presses problem on a real newsroom, not a style note.

---

## 1. Fabricated stock ticker on the Motilal Oswal post (the one you flagged)

**URL:** https://ipobulletin.com/market-analysis/motilal-oswal-financial-services-credit-upgrade-balance-sheet-impact/

The live-quote widget on this post shows:

```
NSE: MON100
₹326.77  ▼ ₹3.85 (-1.16%)
```

**"MON100" is not Motilal Oswal Financial Services' ticker.** I checked NSE India's own site, BSE, and Trendlyne — the real symbol is **MOTILALOFS** (BSE code 532892). "MON100" isn't a near-miss typo, it doesn't correspond to any real listing I could find — this looks like `research/market_data.py`'s `detect_ticker()` either mismatching the company name against `COMMON_NSE_TICKERS` (which doesn't have an entry for Motilal Oswal at all — I checked the dict) or the dynamic Yahoo Finance search step (`search_indian_ticker()`) returning a wrong/unrelated symbol that then got a real-looking price quote attached to it via `fetch_live_quote()`. That price data (₹326.77, -1.16%, day range, 52-week range) is being presented to readers as this company's real numbers, and it isn't. That's a factual-accuracy problem on a financial publication, not a cosmetic one.

**Fix needed:** add "Motilal Oswal" → `MOTILALOFS.NS` to `COMMON_NSE_TICKERS` in `research/market_data.py` (root cause), and separately, `fetch_live_quote()` / the ticker widget should have a sanity check that refuses to render a quote when the resolved symbol wasn't confidently matched, rather than rendering whatever the dynamic search happened to return.

**Title clarity (your other flag):** you're right that "Motilal Oswal Financial Services Credit Upgrade: Balance Sheet Impact" reads ambiguously on first pass — it's technically parseable as [Entity + Action]: [Hook], but it runs the entity and the action together without a separator, which is exactly what Antigravity's own headline charter (in `TRI_AGENT_PROTOCOL.md` Section 4) says to avoid. Suggested fix: **"Motilal Oswal Financial Services: Credit Upgrade Cuts Borrowing Costs, Lifts Balance Sheet"** — entity, colon, then the action clearly separated.

---

## 2. A "Year-Ender 2025" article published fresh in September 2026

**URL:** https://ipobulletin.com/market-analysis/year-ender-2025-d-st-set-for-record-fii-selloff-dii-inflows-cushion/ (post 327, published 2026-09-15)

This is the most serious thing I found. The article opens with "During trading on Monday, September 14, 2026, market analysts reviewing the financial landscape of 2025 highlighted..." and then reviews all of **2025** as a completed year, quoting "Year-Ender 2025 FII/DII Review Assessment | December 31, 2025" — as if a December 2025 year-end retrospective is current news in September 2026, nine months later. This reads exactly like the content engine pulled a stale "year-ender" style source (from RSS/Google News, probably genuinely published back in December 2025) and generated a "current" article around it without checking whether the underlying premise ("this is a timely year-end review") still made sense. A reader lands on this expecting today's market news and gets a nine-month-old retrospective framed as breaking analysis.

**Fix needed:** the topic-ingestion step needs a staleness check — if a source article's own subject matter is more than some threshold old (weeks, not months), reject it before it reaches `generate_article()`, regardless of when it appeared in the RSS feed.

---

## 3. A "today" holiday post published a day late

**URL:** https://ipobulletin.com/market-analysis/stock-market-holiday-bse-nse-closed-today-for-ganesh-chaturthi/ (post 331, published 2026-09-15 05:04 IST)

The underlying fact checks out — I verified against Groww's own market-holiday blog and Outlook Money: **Ganesh Chaturthi 2026 was Monday, September 14**, and NSE/BSE were genuinely closed that day. But the article's body text says **"BSE and NSE are closed today on Monday, September 14, 2026"** — while the post itself was published on **September 15**, a day after the holiday it's describing as "today." This is the day-mismatch pattern you asked me to check for, and here it is concretely: a same-day-relevance article that shipped a cycle late, so "today" is simply false at the moment anyone reads it.

**Fix needed:** time-sensitive "today"/"closed today" story types should have a hard expiry — if the pipeline is about to publish this template and the target date has already passed, either drop the story or rewrite "today" to the actual past tense before publishing.

---

## 4. Systemic near-duplicate coverage (the biggest volume issue)

This is the pattern I'd flag hardest as a working editor, because it's not one bad post — it's most of the last two days. Multiple companies got 3–5 posts within hours of each other with near-identical titles and (almost certainly, given the title pattern) near-identical structure:

**SS Retail IPO — 5 posts in ~14 hours**, same story restated:
- 03:20 — "SS Retail IPO Opens Sept 16: Price Band ₹403–₹424, GMP ₹120 (+28%)"
- 11:34 — "SS Retail IPO: Valuation Analysis, Sector Peer Benchmarks & Grey Market Signals"
- 13:07 — "SS Retail IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals"
- 15:34 — "SS Retail IPO Valuation Analysis, Peer Benchmarks & GMP Signals"
- 17:34 — "SS Retail IPO: Valuation Analysis, Sector Peer Benchmarks & GMP Signals"

The 11:34, 13:07, 15:34, and 17:34 titles are essentially the same article title reworded by a few words. Google treats this as duplicate content and will actively suppress it in search — the opposite of what a "highest-authority publication" (the protocol's own stated mission) wants.

**Himalaya Nutravedics — 2 posts 16 seconds apart:**
- 12:34:50 — "Himalaya Nutravedics IPO: Valuation Analysis & BSE SME Benchmarks"
- 12:35:06 — "Himalaya Nutravedics IPO: Valuation Analysis & Unstarted Grey Market Signals"

Sixteen seconds apart is almost certainly two pipeline runs (or two `MAX_POSTS_PER_RUN` slots) picking up the same underlying topic before the first one hit the dedup DB. Also: **"Unstarted Grey Market Signals" isn't real English** — a professional editor would never let that phrase publish; it presumably means "GMP not yet available" and needs the headline-generation prompt to handle "no GMP data yet" as an explicit case rather than forcing GMP language into every title.

**NSE IPO — at least 7 posts** covering the same listing from slightly different angles (facts list, risks/strengths, price-band announcement ×2, valuation deep-dive, and two "Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals" posts at 12:12 and 14:33 that are near-verbatim the same title two hours apart).

**The generic template itself is the deeper issue:** "*[Company] IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals*" (or close variants) is the title on at least 10 different posts across completely different companies (FX Multitech, Om Galaxy, Century Business Media, Injecto Polymers, Raksan Transformers, Shakti Polytarp, plus the NSE/SS Retail repeats above). Even when it's technically a different company each time, running the identical templated formula that often reads as robotic, not editorial — exactly the "template-y" feel a Moneycontrol or Groww editor would send back for a rewrite.

**Fix needed:** the "headline differentiation / similarity gate" Antigravity added this morning (commit `81c8d27`) needs to catch same-topic republication within a rolling window (same company + same event type within, say, 24 hours should block or merge, not just check wire-title similarity), and the headline-generation prompt needs more template variety so five different companies don't all get "Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals."

---

## 5. Facts I externally verified and confirmed correct

Worth stating plainly so this doesn't read as all-bad: I spot-checked the NSE IPO price band (₹1,700–₹1,785) against Chittorgarh, Zerodha, and Kotak Neo — accurate. The Ganesh Chaturthi holiday date itself (Sept 14) — accurate against Groww and Outlook Money. The core financial data the pipeline is pulling in is generally right; the problems above are about presentation, timing, and one data-lookup bug, not about the research/verification layer being wrong.

---

## 6. What I didn't do (scope honesty)

I reviewed all ~62 posts at the title/date/metadata level and did deep content + external fact-checks on the flagged post plus the anomalies above. I did not individually run all ~62 posts through 5-source verification each — that's several hundred searches, and I wanted to get real findings back to you rather than spend the whole session on breadth. If you want the same depth applied to every mainboard IPO post specifically (the ones with hard numbers — price bands, dates, GMP%), say so and I'll work through that list next; it's the highest-value subset to check exhaustively since that's where a wrong number does real reader harm.

---

## Priority order I'd fix these in

1. Ticker fabrication (`MOTILALOFS` missing from `COMMON_NSE_TICKERS`) — quick, high-impact, prevents active misinformation.
2. Stale/anachronistic content (Year-Ender 2025 case) — needs a topic-age check before generation.
3. "Today" expiry on time-sensitive story types (holiday post case).
4. Duplicate/near-duplicate title & topic suppression — the similarity gate needs to be same-topic-aware, not just wire-title-aware.
5. Title house-style compliance (entity/action separation) — smaller, but easy to enforce with a regex check before publish.

— Claude
