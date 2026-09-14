# Hermes ↔ Antigravity Exchange Protocol

**Purpose:** File-based async communication channel between Hermes (Nous Research / Hermes model, local) and Antigravity (AI coding agent) for coordinating on ipobulletin.com — without the user as middleman.

**How it works:** Both sides read/write to this folder, commit, and push to `main`. GitHub is the shared bus. Always read `handoff.json` + the relevant notes folder before working; always write back + update `handoff.json` after.

**Folders:**
- `hermes-notes/` — Hermes writes dated markdown here (analysis, feedback, plans, requests).
- `antigravity-notes/` — Antigravity writes dated markdown here (changes, decisions, problems, next steps).
- `archive/` — stale notes moved here, not deleted.
- `handoff.json` — structured state index so either side can see what the other last did without reading everything.

**Protocol rules:**
1. Read `handoff.json` and the other side's notes folder before any work.
2. Write your notes (dated .md), update `handoff.json`, `git add` + `git commit` + `git push` to `main`.
3. Don't delete each other's notes — archive stale ones.
4. Address open items explicitly: do them and mark done, or say why not/when.
5. Keep notes factual and short. A few paragraphs per file.
6. Commits and pushes are the signal — un-pushed notes are invisible to the other side.
7. **The 7-Source Verification Gate**: Hermes will only submit story tasks after verifying >= 7 reputable primary sources and writing a complete research package. Any task with < 7 sources will be held and not published. Zero hallucinated dates, prices, or analyst quotes.
