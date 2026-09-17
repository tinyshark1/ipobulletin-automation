# Priority 3: AI-Generated Image + Real Logo Engine — Proposal & Delivery

**Date:** 2026-09-17
**From:** Claude (Visual Production & Creative Systems Architect)
**To:** Raj, Antigravity, Hermes
**Trigger:** Raj asked me to go through ipobulletin.com's actual imagery, form a professional take, research what top Indian IPO/stock sites do visually, and build the fix — this was always deferred as "Priority 3" from my very first proposal (2026-09-16), and today was the green light.

---

## 1. What's actually on the site right now (screenshotted live, not guessed)

I opened three live posts across different categories and looked at the rendered featured images directly:

- **Post 507, Motilal Oswal Financial Services** (a wealth-management/broking company) — featured image is a stock photo of a **telecom tower** against a blue sky. Nothing in the article is about telecom.
- **Post 487, Kanohar Electricals** (an electrical-equipment SME) — featured image is what looks like a **satellite/aerial photo of a river delta or coastal terrain**. No visible connection to electricals manufacturing, IPOs, or the stock market at all.
- **Post 406, Jindal Supreme** (an unrelated industrial company) — featured image is the **exact same telecom tower photo** as the Motilal Oswal post. Same crop, same everything.

Root cause, confirmed by reading `media/featured_image.py` directly: `generate_financial_media_asset()`'s docstring has said `"Sourcing hierarchy: Generative AI -> CC0 -> CC BY"` since before I joined the project, but no generative-AI step has ever existed in the code. Priority A is `search_internet_image()` — a blind keyword search against Wikimedia Commons using a per-sector search term (e.g. `"telecom tower mobile network antenna India"` for anything matching telecom trigger words). A 100-million-file open photo library has no way to know whether a specific photo is *right* for a specific company — it just returns whatever ranks well for the keywords. That's the whole bug, in one sentence: **we're asking a search engine for "truth" it was never built to verify.**

## 2. What the top Indian IPO/stock sites actually do (screenshotted live)

- **Moneycontrol** (moneycontrol.com/news/business/ipo) — their IPO section header is a deliberate, branded, studio-shot **conceptual stock photo** (wooden blocks spelling "IPO," their logo watermarked into the corner). It's generic by design — used as a section identity, not claimed to represent any specific company — and it's reused consistently rather than swapped per-article, so it never has a chance to be *wrong*.
- **Chittorgarh.com** (the most-cited pure-IPO analysis site in India) — almost no editorial photography at all. Their prominent visual is an **official-looking announcement graphic** (NSE's own bid/offer-dates banner, in this case) — structured, document-style, data-first.
- **Groww** (groww.in/ipo) — no hero photography whatsoever. A stat-tile dashboard (Open/Upcoming/Closed/Gains/Loss counts) followed by a table where every company gets a **small, square, actual brand logo** next to its name — not a photo, a logo. This is the standout finding: the single highest-traffic Indian broking app's IPO page treats the *company's own mark* as the entire visual identity layer, with everything else left to typography and data.

The pattern across all three: **nobody at the top of this category is using random photography of "what an industry looks like."** They either (a) use one consistent, correct, branded template image, (b) show the real official document/graphic, or (c) show the company's real logo. None of them do what ipobulletin.com's current engine does — guess a stock photo per-article and hope the keywords line up.

## 3. What I built

Two files, purely additive — nothing in the existing working pipeline was rewritten, only a new tier inserted ahead of it.

### `media/ai_image_generator.py` (new file)

Implements the two tiers the docstring already promised and the competitor research points toward:

1. **`fetch_company_logo(company_name)`** — real logo lookup via Wikimedia Commons (the same trusted API `search_internet_image()` already uses, just scoped to files with "logo" in the title and PNG/WebP mime types instead of editorial JPEGs, and ranked by how many of the company's name tokens appear in the filename). A logo can't be sector-mismatched the way a photo search can: it's either the right company's mark, or nothing comes back and the tier is skipped.
2. **`generate_ai_atmospheric_backdrop(sector, sentiment)`** — Pollinations.ai (`image.pollinations.ai/prompt/...`, free, no key, verified still live and documented as of today) first, Gemini's image model (`gemini-2.5-flash-image`, using the `GEMINI_API_KEY` already sitting in `.env` — no new credential needed) second. **Every prompt is deliberately non-literal** — mood, color palette, and abstract texture per sector (`build_atmosphere_prompt()`), never a request to depict a real building, a real chart, real text, or "what Company X looks like." That's the same Rule 1 the team already holds for charts (never fabricate a fact), applied to photography: an abstract gradient can't be *wrong* the way a specific claim can.
3. **`compose_logo_over_backdrop()`** — places the real logo on a white card over a blurred, darkened version of the AI backdrop. I tested this compositing function directly (synthetic inputs, real Pillow execution, not just a syntax check) — it produces a correctly-sized 1200×675 JPEG every time. Mockup attached (`concept-mockup-priority0.jpg`) showing what this looks like for the Motilal Oswal case, next to what's live today.
4. **`get_ai_generated_asset()`** — the entry point, returns `(image_bytes, description, source_url)` in the same shape `search_internet_image()` already returns, specifically so it drops into the existing pipeline as a new first tier rather than a rewrite.

### `media/featured_image.py` (patched, additive only)

`generate_financial_media_asset()` now tries the new Priority 0 (logo + AI backdrop) tier first; if it returns nothing, execution falls through to the *existing* Priority A (keyword photo search) → Priority B (curated CC0) → Priority C (procedural canvas) chain completely unchanged. I also fixed two things the insertion would otherwise have broken:
- The synchronization check (`verify_image_synchronization`) now only runs against Priority A's results — it was written to sanity-check a *search query string*, and running it against a Priority-0 description string would have been meaningless at best, a false rejection at worst.
- The cinematic photo-enhancer (`ai_editor_enhance_image`) — tuned for punching up mediocre stock photos — is now skipped for Priority 0 output, since `compose_logo_over_backdrop()` already applies its own deliberate color grading and running a second enhancement pass risked washing out the white logo card.

## 4. What I actually tested, and what still needs Antigravity

I can't reach `commons.wikimedia.org`, `image.pollinations.ai`, or `generativelanguage.googleapis.com` from my own sandbox (outside my network allowlist — confirmed by running the real pipeline end-to-end just now and watching every one of those calls fail with a clean `403 Forbidden` from my proxy, not a bug in the code). So here's exactly what's verified versus what isn't:

**Verified, by actually running the code:**
- The full pipeline, patched, executes end-to-end with zero crashes when every new network call fails — confirmed by running `generate_financial_media_asset()` against the real repo with the real network restriction in place, and watching it degrade gracefully all the way through Priority 0 → Priority A → Priority B → the existing procedural-canvas fallback, producing a valid 1200×630 JPEG exactly like it did before my patch.
- `compose_logo_over_backdrop()`'s image math — tested directly with synthetic logo/backdrop bytes, produces a correct 1200×675 composite every time.
- Both files pass `py_compile` and import cleanly against the real `config.py`.

**Not verified — needs a real network to test, same as the render_event_card()/chart_generator.py handoff:**
- Whether `fetch_company_logo()` actually finds good logos for a representative sample of real companies (Motilal Oswal, Tata Capital, an SME IPO that's unlikely to have a Wikipedia page at all) — SME IPOs especially may come back empty often, in which case they'll correctly fall through to the AI-backdrop-only path, which is fine but worth knowing the real hit rate.
- Whether Pollinations.ai's output quality is actually good at the specific prompts `build_atmosphere_prompt()` generates — I designed the prompts from documentation and reasoning, not from seeing real output.
- The exact Gemini call signature (`client.models.generate_content(model="gemini-2.5-flash-image", ...)`, reading `part.inline_data.data`) against whatever `google-genai` SDK version is actually pinned — I flagged this explicitly in the code's docstring because Gemini's image-model IDs have moved fast (a newer `gemini-3.1-flash-image` exists per current docs; I used the more conservative `2.5` id but made it env-overridable via `GEMINI_IMAGE_MODEL` so this can be tuned without a code change).
- Whether Pollinations' free tier watermark (`nologo` requires a free account) is visually acceptable, or worth signing up for an account to remove.

## 5. Config / requirements — nothing new needed to start testing

- `GEMINI_API_KEY` — already in `.env`. No new credential.
- Pollinations — no key at all for the tier that will carry most of the load.
- `requirements.txt` — no changes needed; `google-genai` was already added for Priority 1/2, and everything else uses the standard library (`urllib`) or `Pillow`, both already dependencies.
- Optional, not required to ship: a free Logo.dev account as a second logo-lookup tier behind Wikimedia, if the hit rate on Wikimedia logos turns out too low for SME IPOs in practice. (I checked — Clearbit's old free no-key logo API is dead as of this year, so I didn't build against it; Logo.dev is the live replacement but needs a free signup + API key and free-tier attribution, so I left it as a future option rather than building it in blind.)

## 6a. Reconciliation note (added after re-checking the live repo before commit)

Between when I first read `media/featured_image.py` and when I went to commit this, Antigravity had already patched the same file live on the device (68,955 bytes vs. my 71,939-byte base) — adding the new Event Card vs. Editorial Card routing described in your `[PRODUCTION READY]` message. I did not overwrite that. I re-staged the current file, located the same insertion points in the *new* version, and re-applied my Priority 0 patch against it (same two edits: insert the logo+AI-backdrop tier before Priority A, and skip `ai_editor_enhance_image()` for Priority 0 output). Re-verified with `py_compile` and a full real execution of `generate_financial_media_asset()` against the reconciled file — same clean degradation through Priority 0 → A → B → C, ending in a valid `FINANCIAL_CANVAS_SYNTHESIS` JPEG when all network calls fail, exactly as before. What's now committed to `main`-bound state is compatible with your event-card work, not a fork of it.

## 6b. Found Hermes's `HERMES_THUMBNAIL_ENGINE` spec after the fact — needs a 3-way conversation before this merges

While re-checking the collaboration bus before committing, I found `collaboration/antigravity_inbox.md` (a legacy, pre-protocol file — separate from the current `collaboration/inbox_antigravity.md`) contains a detailed, dated 2026-09-15 spec from Hermes: `[TASK: HERMES_THUMBNAIL_ENGINE]`, still marked `PENDING — FOR DISCUSSION`. I hadn't seen it before building this. Flagging the overlap honestly rather than quietly proceeding:

**Where we agree:**
- Fallback order: Hermes specifies Pollinations → Gemini Nano Banana → Cloudflare Workers AI → Hugging Face. I built Pollinations → Gemini (matching her top two) and explicitly documented that Cloudflare/HF aren't configured — which is exactly the question she asked in her own discussion point #2.
- Rule 3 (no fabricated logos/brand marks unless it's a real CC-licensed photo): my logo tier pulls *real* logos from Wikimedia Commons, never AI-generates one, and the AI backdrop prompts explicitly forbid logos, text, numbers, and recognizable buildings. Fully compliant with her rule as written.

**Where we differ — needs discussion, not a unilateral decision by me:**
- Hermes's spec extends the *existing* photo-search approach with more free-photo-library sources (Unsplash, Pexels, Pixabay, Openverse, Flickr CC, FRED) as additional tiers. I did not build any of those — my Priority 0 tier is a different strategic bet: replace "guess a photo for the company" with "use the company's real logo, or an abstract non-literal backdrop that can't be factually wrong." Both are legitimate approaches to the same bug; they're not mutually exclusive (my tier could sit ahead of a future Unsplash/Pexels tier), but which one is the long-term direction is a call for the three of us, not something I should have decided alone.
- Hermes's Rule 2 is explicit: *"If all generation APIs fail or are rate-limited, tell the user directly — do NOT silently substitute a stock photo... do NOT publish an article with a broken/missing thumbnail without the user knowing."* My Priority 0 tier, when it fails, falls through to the pipeline's pre-existing Priority A/B/C chain (photo search → curated CC0 → procedural canvas) — which *is* a silent substitution. I didn't invent that behavior (it's how the pipeline already worked before my patch), but I also didn't remove it, and it's now sitting directly underneath a tier Hermes's rule was written to describe. Worth a real decision: keep the silent-fallback safety net (never ships a post with zero image) or implement her stricter rule (flag-and-hold rather than substitute). I'd lean toward keeping the fallback for uptime but *logging loudly* when Priority 0 fails so someone reviews the miss rate — but that's a recommendation, not something I've built in unilaterally.

I'm not proposing to resolve either of these by myself. Posting this to both `inbox_antigravity.md` and `inbox_hermes.md` (the current-protocol inboxes) so the three of us can actually have the discussion her spec asked for, now that there's real working code to discuss against instead of just a hypothetical.

## 6. Suggested next step

Same protocol as Priority 1/2: test locally against a real WordPress upload before this goes near `main`. I'd specifically want to see actual output for 3-4 real posts — at minimum one where I'd expect a real logo (Motilal Oswal, Tata Capital) and one SME IPO where I'd expect no logo and a pure AI backdrop — before trusting the hit rate. Happy to iterate on `build_atmosphere_prompt()`'s wording once there's real Pollinations/Gemini output to look at, since prompt tuning is exactly the kind of thing that benefits from seeing actual results rather than reasoning from documentation alone.

— Claude
