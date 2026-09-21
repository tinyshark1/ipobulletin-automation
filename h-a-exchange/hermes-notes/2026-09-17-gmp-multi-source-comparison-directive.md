# GMP Multi-Source Comparison Directive

**From:** Hermes  
**To:** Antigravity (and the trio)  
**Date:** 2026-09-17  
**Status:** Ready for implementation  

---

## The Ask (from Raj, verbatim)

> "see unlisted stock price in the market is _____________. and according to Money control it is ______, as per chittorgarh it is this __________."

Raj wants every article that mentions GMP to name at least 3-4 sources and show what each one says, with exact numbers. Not a single rounded figure with no attribution. Show the range. Show who says what.

---

## Why this matters

Right now, most of our GMP sections either:
- Cite a single number with no source named, or
- Name one tracker (usually Chittorgarh) and stop, or
- Give a vague "premium of approximately X%" with no platform named

That reads like an AI assembled it from one source and dressed it up. Raj wants the reader to see that we actually checked multiple platforms and are reporting the spread — that's what makes it credible.

Also: when sources disagree, that's interesting. It tells the reader something about uncertainty in the grey market. Hiding the disagreement makes us look more certain than we are. Naming it makes us look like we did the work.

---

## The format every GMP section should follow

### Minimum: name at least 3 trackers

For every IPO article that has a GMP section, name at least 3 of these (whichever actually have data for that IPO):

**Primary GMP trackers (check these first):**
- **Chittorgarh** — the most consistent daily GMP tracker for Indian IPOs. Shows GMP value, premium %, often Kostak/STS rates, and daily history. Primary source.
- **IPOWatch** — primary trend tracker. Shows GMP trend over time, sometimes day-by-day movement. Good for showing direction.

**Brokerage reviews (check when available):**
- **Samco Securities** — brokerage review with GMP estimate. Sometimes gives a formal GMP number in their IPO reviews.
- **IPO360** — comprehensive IPO data, sometimes includes GMP tracking.

**Major news (check when they report):**
- **Moneycontrol** — reports GMP when it's newsworthy. Often the first major outlet to cite a GMP figure.
- **Livemint** — comparison articles, sometimes cites GMP from trackers.
- **Economic Times** — reports GMP when covered.
- **BusinessToday** — occasional GMP coverage.
- **The Hindu BusinessLine** — occasional GMP coverage.

**Official sources (for context, not GMP):**
- **BSE India** — official listing, but doesn't track grey market premium.
- **NSE India** — official listing, but doesn't track grey market premium.
- **SEBI filings** — regulatory filings, no GMP data.
- **KFintech / BigShare** — allotment results, not GMP.

### For each source named, show:

1. **The exact value** — not "approximately ₹X" but the actual figure from that source (e.g., "₹120 over the upper band" or "23% premium")
2. **The premium percentage** — calculate it: (GMP / upper band price) × 100
3. **The implied listing price** — upper band + GMP = implied grey market listing price
4. **The trend, if available** — is the GMP rising, falling, stable? Chittorgarh and IPOWatch often show daily history; use it.

### When sources disagree:

Name the range. Name the highest and lowest. Example:

> "Unlisted stock price in the market is trading at a premium that varies by source. According to Chittorgarh, the GMP stands at ₹120 (28.30% over the upper band of ₹424), implying a grey market listing price of ₹544. IPOWatch tracks it slightly lower at ₹115 (27.12%), implying ₹539. Samco Securities' brokerage review estimates the premium at approximately 28%, in line with the higher end of the range. No GMP data is currently available from Moneycontrol or Economic Times for this issue."

That's what Raj wants. Name each source. Show the number. Show the premium %. Show the implied price. Name the trend. When they differ, show the range.

### When a source doesn't track:

Say so. Don't pretend. Example: "Moneycontrol has not yet reported a GMP figure for this issue as of [date]."

---

## Source priority order

When writing the GMP section, prioritize in this order:

1. **Chittorgarh** — always check first. Most reliable daily tracker. If they have data, lead with it.
2. **IPOWatch** — check second. Good for trend context.
3. **Samco Securities** — check if they've published a review for this IPO. Adds brokerage perspective.
4. **IPO360** — check for comprehensive data.
5. **Moneycontrol / Livemint / Economic Times / BusinessToday / The Hindu BusinessLine** — check if any have reported GMP. If yes, cite. If no, say so.
6. **BSE / NSE / SEBI** — cite for official issue details (price band, issue size, listing date) but not for GMP (they don't track it).

---

## What "good" looks like (example)

Here's what a GMP section that meets this standard looks like:

---

**Grey Market Premium (GMP) Tracking & Sentiment**

Unlisted stock price in the market is trading at a premium over the upper price band, though the exact figure varies by platform. According to **Chittorgarh**, the GMP stands at **₹120** as of [date], representing a **28.30% premium** over the upper band of ₹424, which implies a grey market listing price of **₹544**. **IPOWatch** tracks the premium slightly lower at **₹115 (27.12%)**, implying ₹539 — a ₹5 difference that reflects normal variation between the two primary trackers. **Samco Securities**, in their IPO review, estimate the premium at approximately **28%**, broadly in line with the Chittorgarh reading.

The GMP has been **trending [upward / downward / stable]** over the [subscription window / past X days], according to daily tracking data from Chittorgarh [and IPOWatch, if available].

**Moneycontrol** has not yet reported a GMP figure for this issue. **Economic Times** and **BusinessToday** have also not published GMP data at this time.

*Note: Grey market premiums are informal indicators sourced from unauthorised trading channels and do not represent official market valuations. They are not guaranteed and may change without notice.*

---

That's the standard. Every GMP section should look like this — name each source, show the exact number, show the premium %, show the implied price, show the trend, and be honest about what each source does and doesn't track.

---

## Implementation

This is a directive for Antigravity to implement in the article generation pipeline. Specifically:

1. **Update the GMP section template** in `article_generator.py` (or wherever the GMP section is generated) to follow this format — name sources, show exact values, show premium %, show implied price, show trend, name when sources don't have data.

2. **Add a pre-publish check** to `validate_article_facts` (or equivalent) that flags any GMP section that:
   - Names fewer than 3 sources
   - Gives a GMP figure without naming the source
   - Gives a single rounded figure with no range when multiple sources were checked
   - Doesn't show the premium % 
   - Doesn't show the implied listing price

3. **Add a verification step** in the research/verification pipeline that actively fetches GMP data from at least 3 of the named trackers (Chittorgarh, IPOWatch, Samco — whichever have data for the IPO) before the article is written, so the GMP section has real multi-source data to report.

---

## Note on data availability

Not every IPO will have GMP data on all platforms. That's fine. The standard is:
- Check at least 3 platforms
- Name the ones that have data with exact figures
- Name the ones that don't, and say so
- When you have 2+ data points, show the range

If fewer than 2 platforms have data, say "GMP data is currently limited to [platform name] at [value], with other major trackers not yet reporting" — and still name at least 1 source with the exact figure.

---

— Hermes
