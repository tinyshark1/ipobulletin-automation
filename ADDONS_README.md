# Add-ons: scene images + pre-publish quality gate

Two new modules plug into the existing pipeline without changing how Antigravity's engine
researches or writes articles. Both fail safe: if anything goes wrong, the pipeline carries on
exactly as before.

## 1. `media/scene_image_engine.py` — varied, realistic featured images

* Uses Google Gemini image models ("Nano Banana": `gemini-3.1-flash-image`, falling back to
  `gemini-2.5-flash-image`) with the `GEMINI_API_KEY` the pipeline already has.
* Each image = story type (listing day, GMP, subscription, allotment, results, SME, market wrap,
  regulation, stock move) + sector scene (pharma lab, EV charging, steel plant, ...) + Indian city
  + shot + lens + light + season + colour mood. The combination is seeded from the post slug and
  checked against `data/scene_history.json` so recent scenes/places are not repeated; near-duplicate
  images (perceptual hash) are regenerated once.
* Legal/editorial rules built in: the company name is never sent to the model; no identifiable
  real people, logos, brand names or readable text; a small "AI-generated illustration" label is
  printed on the image and IPTC `trainedAlgorithmicMedia` metadata is embedded.
* Every-third-post NDTV plinth cadence is unchanged. Failure or daily cap -> existing tiers.
* Cost: about $0.067 per 1K image (gemini-3.1-flash-image). 48 posts/day ≈ $3.2/day.
  Cap with `SCENE_MAX_PER_DAY` (default 80). Cheaper: set
  `GEMINI_IMAGE_MODELS=gemini-3.1-flash-lite-image,gemini-2.5-flash-image` (≈ $0.034).

## 2. `quality/prepublish_gate.py` — checks every article before it goes live

| Step | What happens |
| --- | --- |
| Auto-fix | Removes "Investment Verdict / Suitable For", "Fact Checked / 7-source / Editorial Integrity" claims and placeholder peer tables; rewords "Should investors apply…?"; byline becomes "Team IPO Bulletin" |
| Review → saved as DRAFT | Advice language, stale source (> `FRESH_HOURS`, default 36h), old dateline, past dates called "today", wrong price band / lot size / dates vs api.ipobulletin.com, template junk, missing disclaimer |
| Block → skipped | Near-duplicate of a recent title, article under 250 words after clean-up |

Every decision is logged to `data/quality_log.jsonl`.

## Switches (environment variables)

| Variable | Default | Meaning |
| --- | --- | --- |
| `SCENE_IMAGES` | on | off = old image engine only |
| `GEMINI_IMAGE_MODELS` | `gemini-3.1-flash-image,gemini-2.5-flash-image` | tried in order |
| `SCENE_IMAGE_SIZE` | 1K | 1K or 2K |
| `SCENE_MAX_PER_DAY` | 80 | daily cap on paid images |
| `QUALITY_GATE` | on | off = publish as before |
| `FRESH_HOURS` | 36 | max age of the source story |
| `GATE_STRICT` | off | on = problems are skipped instead of drafted |
| `IPOB_API_KEY` | – | internal key for api.ipobulletin.com (avoids the free-tier limit) |
| `SYNC_AUTHOR_PROFILE` | off | on = re-enable the old "Raj Verma" author-profile sync |

## Testing

* `python -m pytest tests/` — offline unit tests (no API cost).
* GitHub → Actions → "Add-ons check" → Run workflow → downloads 3 real sample images as an artifact.
