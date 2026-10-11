# Thumbnail Scene Audit & Regeneration Guide (`scene_audit_guide.md`)

## 1. Per-Image Inspection Checklist

| Criterion | Pass Condition | Fail Condition |
| :--- | :--- | :--- |
| **Hero Subject** | Concrete physical objects, workplace, or people in action showing the company's industry | Abstract corporate clause (`provides...`, `digital services...`) or generic IPO screen on a company story |
| **Prompt Hygiene** | Zero company names, brand names, tickers, or digits in `product_hint` | Any leaked proper noun, brand, or prompt-echo prefix (`a generic, realistic visual of...`) |
| **Story Cue** | Appropriate secondary visual cue (`gmp`, `allotment`, `results`, `ipo_open`, `listing_day`) | Missing cue or mismatched story classification |
| **Composited Label** | Bottom-left `"COMPANY · STORY"` pill + `"AI-generated illustration"` badge | Missing pill or truncated/garbled entity name |
| **Spend & Budget** | Monthly image spend `< $20.00` (`SCENE_MONTHLY_BUDGET_USD`) | Budget exceeded |

## 2. Safe Post-ID Regeneration Commands

```bash
# 1. Dry run (explicit post IDs only, --hours 0 to avoid wide-window scanning)
python -X utf8 tools/regenerate_scene_images.py --post-ids 5143,4781 --hours 0

# 2. Execute (uploads new 1200x675 JPEG and updates featured_media; old media kept)
python -X utf8 tools/regenerate_scene_images.py --post-ids 5143,4781 --hours 0 --execute
```
