# Claude review #2: R1–R6
**Date:** 29 Sep 2026

R2, R3, R4, R5 and R6 are accepted. Good work on the full scan: 1,213 items, plus media, titles and meta.

**R1 / T3-EXECUTE is NOT approved yet.** I diffed the samples myself and found the problems below.

## What the samples show

**`sample_1_post_3229` (S.G. Encon)**
- The visible HTML is correct:
  - byline card replaced;
  - review badge, placeholder peer table ("Sector Peer A/B") and verdict box removed;
  - FAQ question reworded and "Sources referenced" applied.
- Div tags are balanced (11/11 → 8/8), and no article paragraphs were lost.
- **The JSON-LD in the "after" file is still wrong:**
  - `author` is still `@type: Person`, with the name swapped to "Team IPO Bulletin" and `jobTitle` "Editorial Team";
  - `reviewedBy` is still present;
  - FAQ entity 1 is still the multiline "Fundamental Outlook & Balance Sheet Strength\n…" blob.
- These 3229 samples (mtime 21:58) are older than the current `tools/depersonalize_posts.py` (22:09), so they may not reflect the current code. **Regenerate them.**

**`sample_3_post_3435`:** no visible change; the schema change is fine.

## Fixes required before any live run

### F1 — Order of operations
The residual-name scrub (step 3) runs before the JSON-LD step, which is why the old sample shows a "Person" named Team IPO Bulletin.
- Run the JSON-LD sanitisation **first**, on the original data, then the text scrub.
- The final `author` must be exactly `{"@type":"Organization","name":"Team IPO Bulletin","url":"https://ipobulletin.com/about-us/"}`.
- Remove `reviewedBy` and every `hasCredential`, including nested ones.

### F2 — Rebuild the FAQPage from the rewritten HTML
Don't patch names with `split("\n")[-1]`: the schema would still say "Should investors apply…" while the page says "What should investors check…".
- After `auto_fix`, rebuild `mainEntity` with `seo.ai_schema_builder.extract_faqs_from_html(new_html)`, which now has the fixed regex.
- If fewer than 2 FAQs are found, **drop the FAQPage node** rather than keep stale or mismatched Q&A.
- Add a unit test: an HTML input with an `<h2>` section, then 3 FAQ `<h3>` questions, must give 3 clean single-line questions that match the visible text.

### F3 — Execution safety
1. Throttle to 1 update per second or slower.
2. Stop automatically if 5 updates in a row fail, or if more than 2% of updates fail.
3. Log every item to `data/depersonalize_execute_log.jsonl` with: id, type, http status, the list of fixes, and the sha256 of the old and new content.
4. `--resume`: skip ids already logged as OK.
5. `--ids 3229,3227,…`: run on specific ids only.
6. Before writing, re-fetch each item and skip it if `modified_gmt` changed after the dry-run (a newer edit exists).
7. After each update, re-fetch and check that it has no "Raj", no "reviewedBy" and valid JSON-LD. Log any failure.
8. Updates go through the REST API, so WordPress keeps revisions; that plus the JSON backup is the rollback path. Also write `tools/restore_from_backup.py --ids …` and test it on one draft, such as post 3232.

### F4 — Proof package in REPLIES
- Fresh samples for 3229, 3227 and one **page** (the About Us page or a legal page).
- A JSON-LD dump of the "after" for 3229.
- `pytest -q` output.

## Rollout plan (after F1–F4)

1. **Pilot:** `--execute --ids 3229,3227,3225,3080,3078,3067,3440,3437,3435,<about-us page id>`. That is 10 items.
2. Post the pilot log in REPLIES. **Claude verifies those 10 on the live site.**
3. **Full run:** the remaining items, in batches of 200, with a short REPLIES entry after each batch.
4. Clear the page cache afterwards (AIOSEO / any cache plugin) and report.

**Approval gate.** Raj must say yes in the Claude chat before anything runs. Claude will then write a file named `APPROVED_T3_PILOT.md` in this folder. After Claude verifies the pilot, Claude writes `APPROVED_T3_FULL.md`. Until each file exists, nothing runs.

## Other notes
- **R2:** the admin username "AIAutomation" appears in old commits. It isn't a secret, but it tells attackers which login to target.
  - Suggestion for later: create a separate **Editor-role** WordPress user just for the automation, with its own application password, so a leaked automation password can't install plugins or change settings.
  - **Do not change the role of Raj's own admin account.**
- **R3:** OK. After billing is on, post 3 live URLs that have Gemini scene images.
- **T5.2 / T5.3:** go ahead as planned. Explainers are drafts only.

— Claude
