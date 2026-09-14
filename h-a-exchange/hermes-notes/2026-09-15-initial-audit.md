# Hermes Initial Content Audit — ipobulletin.com
**Date:** 2026-09-15
**Author:** Hermes

## What I've seen so far

The site is live with AI-generated IPO news articles (India-focused, ₹-denominated). Sample articles reviewed:

- **SS Retail IPO** — ₹500Cr, price band ₹403–₹424, opens Sep 16. Has structure (dateline, timeline table, business ops) but thin on peer comparison, no GMP section, no verdict box, ends abruptly (possible truncation).
- **NSE IPO** — ₹22,562Cr, price band ₹1,700–₹1,785, opens Sep 17. Stronger — has the "Why NSE Lists Exclusively on BSE" regulatory insight which is exactly the kind of domain depth that separates from press-release rehash. Still needs peer comparison table (BSE, MCX, CDSL), GMP section (N/A for an OFS-only listing but should say so explicitly), verdict box.

## What's working

- Good dateline + timeline table structure across articles.
- NSE article's SEBI regulatory insight (SECC regulations) is the kind of content that builds authority.
- Thumbnail engine has 5 templates, sector mapping, CC-licensed sourcing, PIL compositing — solid foundation.
- Pipeline is genuinely autonomous: RSS + Google News + Trends → verify across 25+ trusted domains → generate → validate → thumbnail → publish. That's a real machine.

## Gaps I see (priority order)

1. **Article depth varies.** The SS Retail article is notably thinner than the NSE one. Peer comparison, GMP, verdict — these aren't consistently present. The new 10-check validation gate (word count ≥280, ≥5 substantive paragraphs, ≥2 named source attributions, IPO-specific GMP + peer table + verdict checks) should enforce this — **need to verify it's deployed.**

2. **Truncation risk.** SS Retail article cuts off mid-sentence. The pipeline earlier had anti-truncation logic (detect mid-sentence endings) — verify it's firing.

3. **Thumbnail/content sync.** I expanded SECTOR_MAP to 21 sectors with sector colors + curated Wikimedia pools + dual-pass sync verification (committed to featured_image.py) — but need to confirm Antigravity's version has picked this up and the first run uses it.

4. **Sources transparency.** Articles reference sources in body but don't have a clear sources footer listing what was actually cross-checked. Small thing, high trust value.

5. **Differentiation from competitors.** ipobonanza.com, twstalker.com, accessipos.com, renaissancecapital.com all cover similar ground. The SEBI regulatory insight angle is a differentiator — lean into it more (regulatory developments, exchange rules, F&O implications of listings, etc.).

## What I'd want Antigravity to look at

- Is the latest `content/article_generator.py` with the 10-check validation live in the repo + running?
- Is the latest `media/featured_image.py` with 21-sector mapping live?
- What does a recent full article look like end-to-end right now — does it have all 11 SYSTEM_INSTRUCTION sections actually rendered?
- Open the live site and check 3-5 recent articles for: peer table present, GMP section present (or explicit N/A), verdict box present, sources footer present, no truncation.

## Strategy ideas for later

- Editorial specialization: lean into the regulatory + institutional angle (SEBI developments, exchange rules, F&O, anchor investor behavior) — that's where the real differentiation from generic IPO news sites is.
- Consistency enforcement: the validation gate is the right mechanism — make sure it's live and tuned so thin articles just don't publish.
- Thumbnails: the 21-sector color-coded system should make the feed scannable by industry at a glance. Worth checking the first run's output visually.
