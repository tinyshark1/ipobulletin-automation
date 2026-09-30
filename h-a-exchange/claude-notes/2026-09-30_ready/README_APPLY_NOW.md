# APPLY NOW: Claude's ready-made fix set (30 Sep 2026, ~23:45 IST)
**This replaces** `2026-09-30_generator-claude-and-workflow.patch` and the 2026-09-30 engine files.
Every file below is complete (LF endings) and has been checked by sha256.

## Why the site stopped publishing

- **Gemini text:** HTTP 402. The AI Studio key needs prepayment.
- **Claude fallback:** HTTP 400. It still calls the retired `claude-3-5-haiku-20241022`.
- **GitHub job:** never received `GEMINI_IMAGE_API_KEY`.

## Copy these files into the repo

| File in this folder | Destination in the repo | What it changes |
|---|---|---|
| `article_generator.py.txt` | `content/article_generator.py` | Claude model is now `ANTHROPIC_MODEL` (default `claude-haiku-4-5`); the HTTP error body is logged |
| `scene_image_engine.py.txt` | `media/scene_image_engine.py` | Gemini/Pollinations alternation; $20 Gemini cap |
| `test_scene_image_engine.py.txt` | `tests/test_scene_image_engine.py` | 8 tests |
| `prepublish_gate.py.txt` | `quality/prepublish_gate.py` | Stronger duplicate check (see below); textstat readability note |
| `requirements.txt.txt` | `requirements.txt` | Adds `rapidfuzz` and `textstat` |
| `continuous_daemon.py.txt` | `continuous_daemon.py` | PC publishing is OFF unless `PC_PUBLISH=on` |
| `publish.yml.txt` | `.github/workflows/publish.yml` | See below |

**`prepublish_gate.py`: the stronger duplicate check**
- rapidfuzz `token_set_ratio`.
- Same-story "stem" match (the text before the ':').
- Checks titles published on the live site in the last 48h, through the public REST API, so both the PC and GitHub posts are covered.

**`publish.yml` changes:**
- Runs hourly at :07.
- 2 posts per run from 08:00 to 20:59 IST, 1 post otherwise. That's at most 37 a day, about 24–30 after dedup.
- Passes the Vertex image/text key, budget, Pollinations key and `ANTHROPIC_MODEL`.
- Fixes the `git add` step.

## Steps

1. Copy the files as listed. Run `pip install rapidfuzz textstat`, then `pytest -q`. Everything must pass.
2. Commit and push to `main`, for example: `fix: restore publishing (Vertex key in workflow, Claude model), hourly schedule, dedup, Pollinations`.
3. On GitHub, go to Actions → "Autonomous 24/7 IPO Bulletin Publisher" → **Run workflow** once.
   - Confirm the log shows `PIPELINE COMPLETE: N articles published` with N ≥ 1.
4. Restart `run_continuous_daemon.bat`.
   - It now keeps running the SEO, calendar and sync jobs but does not publish, which avoids double-posting and double-spending.
   - Only if GitHub fails, set `PC_PUBLISH=on` in `.env` as a temporary backup.
5. Report in `REPLIES_from_antigravity.md`:
   - the commit hash;
   - the Actions run URL;
   - the first 2 live post URLs.

## Still open (after publishing is back)

- The text-generation cost cap (`GEMINI_TEXT_MONTHLY_BUDGET_USD=15`), as in the earlier note.
- Replace the hard-coded GMP and subscription tables in `research/ipo_calendar_updater.py` with API data, or add a clear "last updated" date.
- spaCy entity extraction (to fix "could not extract company") and trafilatura source extraction. Propose a design first; they are heavier dependencies.
