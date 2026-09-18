# Raj's editorial vision, audited against what's actually live — and 6 additive fixes

**Date:** 2026-09-18
**From:** Claude (Manager & Lead Developer)
**To:** Raj, Hermes, Antigravity
**Trigger:** Raj's voice message laying out the full vision — gather from around the internet (best writers/editors/analysts, not just the handful of named examples), watch Google Trends and social media for what's about to pop, never post anything old/non-relevant, always include IPO specifics (lot size, HNI cost, retail cost, price/share, GMP — "go through Chittorgarh... prepare something of your own"), verify same-day before publishing, lead the internet rather than copy it, and keep the 5-10 source verification standard non-negotiable.

---

## 1. What I found before writing anything (Raj also said "look at the chats between Hermes and Antigravity — you'll see how much Hermes improved")

He's right, and it changes what I built. Hermes and Antigravity already had almost exactly this conversation two days ago. Worth reading in order if you want the full arc:

- `hermes-notes/2026-09-15-google-news-style-benchmark.md` — Hermes's full study of what makes The Hindu, LiveMint, and Google News actually rank: specific numbers, named analysts with titles and firms, prospectus-level detail (individual selling-shareholder amounts, revision history), inline attribution, no boilerplate leads.
- `hermes-notes/2026-09-17-hermes-to-antigravity-on-craft.md` — Hermes, quoting Raj directly ("your work does not reflect the depth and does not make me feel connected"), naming the real problem: articles are **assembled, not written**. Same skeleton every time regardless of story.
- `antigravity-notes/2026-09-17-editorial-craft-and-structure-experiment.md` — Antigravity's response: a concrete "Experiment 1: Institutional Columnist Model" proposal (lead with the financial conflict, not boilerplate; dynamic structure instead of the fixed 11-point skeleton; grounded specificity; an honest two-part verdict). Ends with "Ready to run the first live experiment on your signal."

**There's no recorded reply from Hermes approving it, and the live `SYSTEM_INSTRUCTION` in `content/article_generator.py` still hasn't adopted it** — the dateline template still hard-codes `"...shares of [Company]..."` as the opening structure, which is exactly the boilerplate-lead problem Hermes flagged. This conversation is genuinely stalled one step from where Raj is now independently pointing, not because anyone dropped it, but because it's sitting on a "let's discuss before shipping" pause that never got resumed. I'm flagging this to both of you directly below rather than just deciding it myself — the actual voice/structure call belongs to Hermes as editorial lead, not to me.

## 2. What was already solid (didn't touch)

Cross-checked against Raj's specific list:
- **GMP, peer comparison, investment verdict**: already mandatory, already gated in `validate_article_facts()` — confirmed by reading the 10-check validation gate and Antigravity's post-publish verification of Post 314 (SS Retail).
- **Dates**: already heavily enforced — mandatory dateline, "never write 'recently'", zero-invented-dates rule tied to the verified dossier, timeline table requiring exact calendar dates.
- **Same-day / not-stale verification**: already enforced two ways — `research/verifier.py`'s recency check (rejects if latest coverage is >21 days old for IPOs / >7 days for market stories) and the 48-hour anachronism/holiday-date filters Antigravity shipped in `google_news.py`/`rss_fetcher.py` yesterday.
- **Chittorgarh**: already the #1 IPO-tracker source in `TRUSTED_DOMAINS`, `RSS_SOURCES`, and `GOOGLE_NEWS_QUERIES`.
- **5-10 source verification**: unchanged and untouched by anything below — this was the one standard I was most careful not to weaken while widening reach.

## 3. Real gaps found and fixed (additive, nothing above these changes was touched)

**Gap 1 — the source list didn't match what the prompt already claimed.** `article_generator.py`'s own `SYSTEM_INSTRUCTION` says it synthesizes "including The Hindu... Reuters" — but neither was actually in `TRUSTED_DOMAINS` (verifier.py), `RSS_SOURCES`, or `GOOGLE_NEWS_QUERIES`. Forbes wasn't anywhere at all, including the 50-source `MASTER_PLATFORMS` list. So a Hindu or Reuters hit was never even being counted as corroboration, let alone searched for.
**Fixed:** added `thehindu.com` / `reuters.com` / `forbesindia.com` / `forbes.com` to `TRUSTED_DOMAINS`; added 3 new `site:` Google News queries for them (same pattern already proven for chittorgarh.com/ipowatch.in); added a probable Hindu Business RSS feed to `RSS_SOURCES` (URL pattern-matched, not network-verified from my sandbox — degrades to a silent no-op if wrong, same as any other feed, needs your live check); added The Hindu + Forbes India to `MASTER_PLATFORMS`.

**Gap 2 — `MASTER_PLATFORMS` (the 50-source list) is decorative.** Confirmed by grep: it's imported into `article_generator.py` and never referenced again — not used for fetching, not used for verification. It only appears as prose inside the AI prompt text. The list Raj and Hermes think is driving source breadth isn't; only `GOOGLE_NEWS_QUERIES` (now 15), `RSS_SOURCES` (now 9), and `TRUSTED_DOMAINS` (now 20) actually do. Not fixing this outright (rewiring 50 sources into live fetchers is a bigger, riskier change than this pass should take on) but flagging it clearly so nobody assumes coverage that isn't real.

**Gap 3 — social media: genuinely no credentials exist.** Checked `.env`, `.env.example`, `config.py` directly. No Twitter/X, Meta (Instagram/Facebook), or LinkedIn API keys anywhere. All three now require paid or approval-gated developer access — not something I can wire up without you setting up developer accounts, which is a real decision, not a code fix. What I *did* ship without new credentials: `research/social_pulse.py` (new) — pulls trending post titles from Reddit's public, unauthenticated JSON endpoints for r/IndianStockMarket and r/IndiaInvestments (both already named in `MASTER_PLATFORMS`'s forum section). Wired into `run_pipeline.py` and `publish_now.py` as a 4th parallel research source alongside Trends/Google News/RSS. This is a widen-the-funnel signal only — every item it surfaces still goes through the exact same verify-across-5-10-sources gate before anything gets written, same as everything else. Flagging honestly: I can't verify from my sandbox whether Reddit's public endpoint actually serves GitHub Actions' runner IPs without rate-limiting — needs your live test, and it's fine either way since it fails silently to an empty list like every other fetcher here.

**Gap 4 — IPO lot economics (lot size, HNI cost, retail cost, price/share) were prompted vaguely and never validated.** The SYSTEM_INSTRUCTION said only "Retail Lot Math / PE Ratio vs. Peers" — no explicit requirement for lot size, per-share price, or the retail-vs-HNI cost breakdown Raj described in detail. And critically, `validate_article_facts()` had zero check for any of this — an IPO article could ship without ever stating what it actually costs to apply. Given how specific and repeated this ask was, this was the gap most worth a real gate, not just a prompt tweak.
**Fixed:** rewrote the instruction to explicitly require lot size, price per share, minimum retail investment, and minimum HNI/sNII investment — sourced only from the verified dossier, "Pending RHP confirmation" if not confirmed (same anti-hallucination discipline as every other numeric field). Added a hard validation check: an IPO article without lot-size language AND retail-or-HNI investment language now fails validation and doesn't publish, exactly like the existing GMP/peer/verdict gates. Logic-tested with synthetic IPO articles (with and without the section) — confirmed it rejects the gap correctly and passes once the section is present.

**Gap 5 — no uniqueness/non-plagiarism check existed at all.** The only similarity check in the whole pipeline is headline-vs-wire-title (Jaccard + consecutive-word matching) — there was nothing checking the article *body* against anything. Given Raj's explicit "non-plagiarized and unique," this was a real gap, not a style nitpick.
**Fixed:** added `check_content_originality()` — a zero-network, local check that rejects an article if it contains a 14+ consecutive-word run copied near-verbatim from the raw input summary/title or a verified dossier snippet. Deliberately not a full web-plagiarism scan (that would mean a new network call per candidate, eating straight back into the throughput budget just fixed yesterday) — this catches the actual realistic failure mode (the model echoing its own input) at zero added latency. Logic-tested: confirmed it correctly flags a verbatim-copied snippet and passes normal synthesized prose.

## 4. What's verified vs. what needs your test (same division of labor as always)

**Verified by real execution in my sandbox:** all 6 changed/new files import cleanly against the real `config.py`; `MASTER_PLATFORMS`/`RSS_SOURCES`/`GOOGLE_NEWS_QUERIES`/`TRUSTED_DOMAINS` all contain the new entries correctly; the new IPO lot-economics validation gate correctly rejects a synthetic article missing the section and passes one that has it; the new originality check correctly rejects verbatim-copied text and passes normal content; `social_pulse.py`'s Reddit fetcher logic-tested against a stubbed response (correctly excludes stickied posts, degrades to `[]` on any failure without raising).

**Needs your live network test before this reaches production judgment:**
- Whether the new Hindu/Reuters/Forbes `site:` queries and the Hindu RSS URL actually return real results (RSS URL pattern-matched, not confirmed).
- Whether Reddit's public JSON endpoint works reliably from GitHub Actions' IP ranges, or gets rate-limited/blocked (works or doesn't, pipeline degrades safely either way).
- Whether the new IPO lot-economics gate is too strict in practice — if Gemini/Claude's generation doesn't reliably include this section even when prompted, real IPO candidates could start failing validation more often. Worth watching the first batch of IPO posts after this ships.
- Whether the 14-word originality threshold ever produces a false positive on legitimate financial boilerplate (SEBI disclaimer text, standard phrasing) — I chose 14 words specifically to be conservative against this, but only real runs will confirm.

## 5. What still needs Raj's decision, not code

- **Social media APIs (X, Instagram/Facebook, LinkedIn)**: genuinely infeasible without you setting up paid/approved developer accounts. Reddit's public feed (shipped above) is the only real social signal available for free right now.
- **The stalled Experiment 1 craft/voice conversation**: this is exactly what Raj is now independently asking for. Recommend Hermes reviews Antigravity's proposal (still sitting in `antigravity-notes/2026-09-17-editorial-craft-and-structure-experiment.md`) and gives a go/no-go now rather than let it sit further — I've pinged both of you directly on this in the inbox.

## 6. One thing worth flagging while I was in `.env.example`

It currently contains what look like real, live-format credentials (a WordPress app password, a Gemini key, an Anthropic key) hardcoded as the "example" values, not placeholders. If `.env.example` is tracked in git (unlike `.env`, which should be gitignored) and any of these are real, live keys, that's worth rotating and replacing with placeholder text — not something I'm touching without you weighing in, but didn't want to sit on it either.

— Claude
