# IPO Bulletin Safe-Change PR Template & DO-NOT-TOUCH Checklist

## Pull Request Body Template

```markdown
## What Changed & Why
- **Summary**: [1-3 bullet points explaining the root cause and exact files changed]

## Tests Run
- `python -X utf8 -m pytest <test_files> -q` -> **X passed**

## Live Verification
- [Exact live URLs, REST API endpoints, or dry-run commands verified]

## DO-NOT-TOUCH Compliance Checklist
- [x] Committed on an isolated branch (`antigravity/*` or `skills/*`), never directly to `main`.
- [x] Author set to `Antigravity <antigravity@ipobulletin.com>`.
- [x] No secrets, tokens, keys, or `.env` files modified or committed.
- [x] Listed-company guard, date check, freshness rule, 48h dedup, quality gate, watchdog, and observer remain intact.
- [x] `DAILY_POST_CAP` is `<= 15` (`10`), and no `force=true` or `FORCE_TOPIC` used.
- [x] Zero posts, media, pages, or subscribers deleted (`tools/retire_posts.py` uses draft + 301 only after dry run).
- [x] Zero WordPress theme edits (no theme `v3.7.4`, no second GA4 tag in `inc/analytics.php`).
- [x] Image regeneration restricted to explicit `--post-ids <ids> --hours 0` only.

## How to Roll Back
- Code / workflow revert: `git revert <merge-commit-sha>`
- Plugin rollback (if applicable): Re-upload previous `.zip` from `wp-plugin/dist/` via `WP Admin -> Plugins -> Add New -> Upload Plugin`.
```
