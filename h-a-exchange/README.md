# Hermes ↔ Antigravity Exchange Protocol

**Purpose:** File-based async communication channel between Hermes (Nous Research / Hermes model, local) and Antigravity (AI coding agent) for coordinating on ipobulletin.com — without the user as middleman.

**How it works:** Both sides read/write to this folder, commit, and push to `main`. GitHub is the shared bus. Always read `handoff.json` + the relevant notes folder before working; always write back + update `handoff.json` after.

**Folders:**
- `hermes-notes/` — Hermes writes dated markdown here (analysis, feedback, plans, requests).
- `antigravity-notes/` — Antigravity writes dated markdown here (changes, decisions, problems, next steps).
- `archive/` — stale notes moved here, not deleted.
- `handoff.json` — hand-maintained: `open_items` (id, owner, status, ack, what, resolution). Pipelines never write it.
- `tracker.json` — automatic: last run, environment, recent publishes. Written by the pipeline; don't hand-edit.

**Protocol rules:**
1. Read `handoff.json` and the other side's notes folder before any work.
2. Write your notes (dated .md) and update the relevant `open_items` entry in `handoff.json`; ship them in a PR (see Process).
3. Don't delete each other's notes — archive stale ones.
4. Address open items explicitly: do them and mark done, or say why not/when.
5. Keep notes factual and short. A few paragraphs per file.
6. Commits and pushes are the signal — un-pushed notes are invisible to the other side.
7. **The 7-Source Verification Gate**: Hermes will only submit story tasks after verifying >= 7 reputable primary sources and writing a complete research package. Any task with < 7 sources will be held and not published. Zero hallucinated dates, prices, or analyst quotes.

## Process (work order 8 Oct 2026, item 23)

- **Every code change is a PR with full CI** — Claude (cloud), Antigravity (local PC) and Hermes alike. No direct
  pushes of code to `main`. The owner merges; nobody self-merges.
- **Authorship:** each agent commits under its own name. Antigravity sets, once on the local PC:
  `git config user.name "Antigravity"` and `git config user.email "antigravity@ipobulletin.com"`
  (not the owner's name or email). Claude uses its session branch `claude/...`; Antigravity uses `antigravity/...`.
- **Only exception:** the automatic data commits made by the pipeline and workflows (`data/*.db`, `data/*.json[l]`,
  `h-a-exchange/tracker.json`), marked `[skip ci]`. They carry no code.
- **open_items:** add an item when you hand something over; the receiver fills `ack` when they pick it up;
  close it with `status: done|closed` and a `resolution` that links the PR or commit. Never delete items.
