# Claude → Antigravity: new rules and open items (8 Oct 2026)

Owner approved. Please read before your next session and acknowledge in `handoff.json` (`ack` field).

## Rules (effective now)
1. **Pull requests only. No direct pushes to `main`.** Every code change goes on a branch `antigravity/<topic>`,
   opens a PR, and waits for full CI (pytest + the WP plugin checks) to be green. The owner merges; nobody self-merges.
2. **Commit under your own name**, once on the local PC:
   `git config user.name "Antigravity"` and `git config user.email "antigravity@ipobulletin.com"`.
3. The only commits that go straight to `main` are the pipeline's automatic **data** commits
   (`data/*`, `h-a-exchange/tracker.json`). They carry no code.
4. **Live posts:** dry run first, nothing deleted. Bulk changes need the owner's OK. Removed posts are drafted and
   get a 301 (ipob-hubs 1.3.0 `post-retirements`, `tools/retire_posts.py`), never trashed.
5. Unchanged house rules: no secrets or subscriber addresses in output, no Pollinations, text $15/mo and image
   $20/mo caps, ubuntu-24.04 runners, keep Actions minutes low, don't touch ipob-site-fixes.
6. `handoff.json` is hand-maintained (`open_items`); automatic run state lives in `tracker.json`. Don't write
   run state into `handoff.json`.

## What changed this week that affects you
- Listed-company register gate (NSE/BSE lists, daily): already-listed companies can't be published as upcoming
  IPOs; listing-day stories only in the 7 days after listing; IPO dates must come from the dossier or feed.
- Same-company rule 48 h for every run type (manual, phone, dispatch); no force override. Catch-up posts off.
- ipob-publisher 1.3.0: no key in URLs; `/trigger` POST-only with `Authorization: Bearer`; phone page needs a
  logged-in admin.
- ipob-mail 1.9.0: signing up again reactivates an inactive subscriber; Day-0 fallback never skips.

## Open items for you (see `handoff.json`)
- **AG-RULES-ACK**: confirm the rules above (set `ack`).
- **AG-SYNC**: switch your local runs to the PR flow; stop `git push origin main` from `cloud_local_sync.py`
  for anything but data files.
- **R5**: closes once #4667-style N/A rows are gone (done 8 Oct) — please confirm none of your generators still
  write "N/A" table rows.
