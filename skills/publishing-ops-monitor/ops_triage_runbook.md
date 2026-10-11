# Publishing Ops Triage Runbook (`ops_triage_runbook.md`)

## Missed-Slot Triage Matrix

| Outcome Code | Meaning | Root Cause Check | Automated / Safe Action |
| :--- | :--- | :--- | :--- |
| `published` | Post went live in this slot | Verify post ID and featured image on live site | None (normal) |
| `not_due` / `outside_window` | Min gap (`55 min`) or outside `07:00–23:00 IST` | Check `content/publish_pace.py` output | None (normal) |
| `cap_reached` | Daily cap (`10` regular + `2` breaking) reached | Check `data/publish_log.jsonl` | None (normal) |
| `no_candidate` | All RSS stories were stale (>36h), duplicate (48h), or already listed | Check `data/skipped_posts.jsonl` | After 2 in a row, `RECOVERY_MODE` widens search; at `:40`, L2 publishes an evergreen guide |
| `held` | Generated article was saved as `draft` by quality or date gate | Inspect draft reason in `tracker.json` | L1 continues to next candidate in same run; draft does not consume the hourly slot |
| `api_error` | Gemini or WordPress REST API failed after retries | Check `data/text_spend.json` and WP status | At `:25`, L2 re-dispatches L1 with `model=backup` |
| `failed` | Workflow crashed or timed out before `finish()` | Check GitHub Actions run logs | `finalize` step reports `failed` to WP so L2/L3 take over the slot |
