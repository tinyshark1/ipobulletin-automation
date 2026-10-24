# Stage 4 Dry-Run — hub_fill.py (Z7b)

Test setup: `n15/active_ipos.json` with 2 hubs (Core4 Engineers, SFC Electonica).
No PDFs dropped yet, so the extractor correctly skips both with no guessing.

Command:
```
python tools/hub_fill.py --pdf-dir n15/pdf --ipos n15/active_ipos.json --log-file n15/hub_fill_dryrun.log
```

Output (exit code 0):
```
[FILL] Core4 Engineers: no local PDF (drop the RHP at n15\pdf\core4-engineers-ipo.pdf or pass --pdf-dir); skipped, not guessed
[FILL] SFC Electonica: no local PDF (drop the RHP at n15/pdf\sfc-electronica-ipo.pdf or pass --pdf-dir); skipped, not guessed
[FILL] 2 IPOs, 0 with at least one verified field
[FILL] dry run - nothing written
```

The script runs end-to-end with `--dry-run` + `--log-file` flags added. When PDFs
exist and `GEMINI_API_KEY` is set, it will extract, verify, and (with `--apply`) POST
to `/wp-json/ipob/v1/hub-fill`.

The corrected workflow `FINAL_UPLOAD/08_hub-fill.yml.proposed` adds:
- Builds `active_ipos.json` from `GET /wp-json/ipob/v1/ipo-data` or bot-state cache fallback.
- Installs poppler-utils + `pip install -r requirements.txt`.
- Selects next batch of 10 (tracked in `n15/hub_fill_progress.json`).
- 6-PDF/day budget via `find_documents.py --max 6`.
- `apply` input (default true on schedule, can be overridden).
- `continue-on-error: true` on the push step.
- Commits progress file after each run.
