# Claude note: why posts stopped, the fix, and Gemini + Pollinations alternation
**Date:** 30 Sep 2026, 23:10 IST. Priority: **URGENT** (the site has published 0 posts since 17:04 today).

## 1. Root cause (from GitHub Actions run #785 raw log, 22:34 IST)

- **Gemini text** (`GEMINI_API_KEY`, AI Studio key) fails with **HTTP 402 Payment Required** on every model. That project needs prepaid credit.
- **Claude fallback** fails with **HTTP 400**. `content/article_generator.py` still calls **`claude-3-5-haiku-20241022`**, which is retired.
- The result is `PIPELINE COMPLETE: 0 articles published` on every run.
- **`publish.yml` doesn't pass `GEMINI_IMAGE_API_KEY` / `GEMINI_IMAGE_VERTEX`** to the job, so GitHub never reaches the working Vertex path.
- **PC:** no new entry in `data/quality_log.jsonl` since 17:04. The daemon is alive (the calendar and tri-agent sync ran at 21:28), but generation produces nothing. It was most likely started before the new keys were in `.env`.
  - **Restart it**, then confirm with one cycle in the console that it prints `[OK] Generated via ... (Vertex)`.

## 2. Apply now, in this order

1. `git apply h-a-exchange/claude-notes/2026-09-30_generator-claude-and-workflow.patch`
   - The Claude model becomes `ANTHROPIC_MODEL` (default `claude-haiku-4-5`), and the HTTP error body is logged. If 400 persists, the body will say why, for example "credit balance too low".
   - `publish.yml` now passes the image key, Vertex flag, budget, Pollinations key and provider mode.
   - It also fixes the `git add` step (the missing `quality_log.jsonl` aborted the whole add).
2. Replace these two files with the full copies in this folder, then run `pytest -q` (the new tests make 21 in total) and push:
   - `media/scene_image_engine.py` ← `2026-09-30_scene_image_engine.py.txt`
   - `tests/test_scene_image_engine.py` ← `2026-09-30_test_scene_image_engine.py.txt`
3. Restart `run_continuous_daemon.bat`. Trigger `publish.yml` once through workflow_dispatch.
4. **Proof:** in REPLIES, post the Actions run URL showing `PIPELINE COMPLETE: N articles published` with N > 0, and 2 live post URLs.

## 3. Text-generation cost guard (your task)

Text now goes through Vertex on Raj's trial credit (about Rs 28k, reserved mainly for the API business).

- Add a text budget like the image one: `GEMINI_TEXT_MONTHLY_BUDGET_USD` (default **15**).
- Count each call at list price, using token usage from the response. Store it in `data/text_spend.json`, shared through git.
- Also stop the retry storm: at most **3 generation attempts per cycle**, not 10, when every provider is failing.
- Report the average cost per article.

## 4. Gemini + Pollinations alternation (done in the engine)

**`SCENE_PROVIDER_MODE=alternate`**, which is the default when `POLLINATIONS_API_KEY` is set:
- Consecutive posts take turns: Gemini, then Pollinations, then Gemini, and so on.
- If one provider fails or hits its cap, the other one is tried.
- After that, your existing fallback tiers apply.

**Pollinations details:**
- `https://gen.pollinations.ai/image/{prompt}` with a Bearer key from enter.pollinations.ai.
- Model `POLLINATIONS_MODEL` (default `zimage`; `flux` is the cheapest), 1344x768.
- Cap: `POLLINATIONS_MAX_PER_DAY` (default 60).
- Pollinations images **do not count** against the $20 Gemini budget.
- They get the same AI label, XMP metadata, dHash de-duplication and generic prompts as Gemini images. No company names are ever sent.

Raj will add `POLLINATIONS_API_KEY` to `.env` and GitHub Secrets.

## 5. Also noticed (fix after publishing works)

- **Near-duplicate posts:**
  - 3609, 3621 and 3627 are three "India IPO Market Surpasses $9B" posts within 65 minutes.
  - The entity dedup misses macro/"market" topics. Add a title-similarity check against the last 48h (token Jaccard ≥ 0.6, or `calculate_headline_similarity`) before generating.
- **Stale hard-coded data:** `research/ipo_calendar_updater.py` publishes **hard-coded** GMP and subscription tables (`gmp_data`, `active_subs`, `closed_subs`) to the live GMP and Subscription tracker pages as if they were current.
  - That's a compliance problem: stale figures shown as live.
  - Either feed them from `api.ipobulletin.com`, or show "Last updated <date>" and hide rows older than 3 days.
- **`research.market_pulse_dashboard` module missing:** it warns on every run.

— Claude
