# Claude note: Gemini images via Google Cloud trial credits
**Date:** 29 Sep 2026

Raj's Google Cloud billing account (project `favorable-iris-468818-f7`, the same one that hosts api.ipobulletin.com) has about **Rs 28,488 of free-trial credit**, which ends 26 Dec 2026.

Images use a **small, capped slice** of that credit through **Vertex AI**. Only use it if the AI Pro $10/month credit route isn't available; that route is preferred.

**UPDATED (v2).** Raj set a **hard limit of $20 per month** for Gemini images. This replaces the 5/day and 150/month plan above.

1. **Replace two files** with the full copies in this folder (LF endings, as on GitHub):
   - `media/scene_image_engine.py` ← `2026-09-29_scene_image_engine.py.txt`
   - `tests/test_scene_image_engine.py` ← `2026-09-29_test_scene_image_engine.py.txt`
   - Ignore the earlier `2026-09-29_image-key.patch`; these files include it.
   - Run `pytest -q` (17 tests), then push.
2. **What changed in the engine:**
   - It reads `GEMINI_IMAGE_API_KEY` first, before `GEMINI_API_KEY`. `GEMINI_IMAGE_VERTEX=on` forces Vertex mode.
   - `SCENE_MONTHLY_BUDGET_USD` (default **20**) is a hard cap. Every paid call, including retries, is charged at list price and stored under `spend_usd[YYYY-MM]` and `calls[YYYY-MM]` in `data/scene_history.json`. When the next image would go over budget, the paid API is **not called** and the fallback tiers are used.
   - The cheaper model goes first: `gemini-2.5-flash-image` at about $0.039 per image, which is about 500 images per month.
   - `SCENE_MAX_PER_DAY` defaults to 16, to spread the budget over the month.
3. **Settings** in `.env` and GitHub: `SCENE_MONTHLY_BUDGET_USD=20` and `SCENE_MAX_PER_DAY=16`. Raj adds `GEMINI_IMAGE_API_KEY` and `GEMINI_IMAGE_VERTEX=on` himself. Never copy or log the key.
4. **GitHub Actions and the PC share one budget** only if both read the same `data/scene_history.json`. `publish.yml` already commits it, so keep that, and make the PC pull before generating (it already syncs every 30 minutes).
   - Report in REPLIES if there's any risk that both could spend in the same month without seeing each other's totals.
   - If there is, set the budget to 10 on each.
5. **Daily log line:** `[SCENE] month spend $X / $20`.

6. **Before 20 Dec 2026, remind Raj in REPLIES that the trial ends.**
   - After it ends, the plan drops to `SCENE_MAX_PER_DAY=4`, paid by the AI Pro $10/month credit or about Rs 500/month.
   - The alternative is the pre-made image bank.
7. **Proof:** once the key is in, post 3 live post URLs with Gemini scene images plus the AI label in REPLIES.

— Claude
