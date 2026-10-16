# Bot State Architecture (Option 1: Isolated State Branch)

**Objective**: Decouple automated bot state commits (`data/`, `collaboration/`, `h-a-exchange/tracker.json`) from the `main` branch, enabling GitHub branch protection ("Require pull request before merging") on `main` while maintaining 100% continuous, unattended publishing.

---

## 1. Why Isolate Bot State?

Previously, eight GitHub Actions workflows pushed automated commits directly to `main` using:
```bash
git add -A data/
git commit -m 'chore: ... [skip ci]'
git push origin main
```

### The Conflict:
1. **Repository Security**: The repository owner needs to protect `main` against accidental direct pushes and enforce pull request reviews via GitHub Rulesets.
2. **Branch Protection Blockers**: Enabling "Require a pull request before merging" immediately breaks `git push origin main` in GitHub Actions, failing hourly publishing with `HTTP 403: protected branch`.
3. **Commit History Noise**: 16+ automated state commits per day drown out genuine code reviews and feature changes on `main`.

---

## 2. Architecture: Dedicated `bot-state` Branch

Under Option 1, code and state are cleanly separated:
- **`main` branch**: Contains production application code, tests, documentation, and plugins. Protected by GitHub branch rules (PR required).
- **`bot-state` branch**: Contains runtime state files (`data/*.db`, `data/*.json`, `data/*.jsonl`, `collaboration/`, `h-a-exchange/tracker.json`). Automated workflows push directly to `origin/bot-state`.

```mermaid
flowchart TD
    subgraph GitHub
        M["Branch: main (Protected)"]
        B["Branch: bot-state (Unprotected)"]
    end

    subgraph GitHub Actions Runner
        C["1. Checkout main (code)"]
        P["2. Restore State: python tools/sync_bot_state.py --pull"]
        R["3. Execute Pipeline / Task"]
        U["4. Push State: python tools/sync_bot_state.py --push"]
    end

    M -->|Checkout code| C
    B -->|Overlay latest state| P
    P --> R
    R --> U
    U -->|Push state updates| B
```

---

## 3. How Synchronization Works (`tools/sync_bot_state.py`)

Every automated workflow invokes `tools/sync_bot_state.py`:

1. **Pre-Run (`--pull`)**:
   - Checks if `origin/bot-state` exists.
   - Fetches `origin/bot-state` and overlays `data/` and state files into the workspace via `git checkout bot-state -- <path>`.
   - If `bot-state` does not exist yet (initial setup), falls back gracefully to local workspace state (zero downtime).

2. **Post-Run (`--push`)**:
   - Inspects `data/`, `collaboration/`, and `tracker.json` for uncommitted changes.
   - If no files changed, exits immediately as a no-op.
   - If files changed, creates a temporary git worktree attached to `bot-state`, stages the changed state files, commits with the specified message, and pushes to `origin/bot-state` (with retry on concurrency).
   - Leaves `main` completely untouched.

---

## 4. Workflows Updated (8 Total)

1. `.github/workflows/publish.yml`
2. `.github/workflows/daily-maintenance.yml`
3. `.github/workflows/ipoguru-sync.yml`
4. `.github/workflows/duplicate-merge.yml`
5. `.github/workflows/email-metrics.yml`
6. `.github/workflows/image-regen.yml`
7. `.github/workflows/listed-register.yml`
8. `.github/workflows/retire-posts.yml`

---

## 5. Click-by-Click Guide for Raj: Enabling Branch Protection on `main`

Once PR #96 (`ag/bot-state`) is merged:

1. Open your repository on GitHub: `https://github.com/tinyshark1/ipobulletin-automation`
2. Navigate to **Settings** ➔ **Rules** ➔ **Rulesets**.
3. Click **New ruleset** ➔ **New branch ruleset**.
4. Configure the ruleset:
   - **Ruleset Name**: `Protect Main Branch`
   - **Enforcement status**: `Active`
   - **Target branches**: Select **Include default branch** (targets `main`).
   - Under **Rules**:
     - Check **Restrict deletions**
     - Check **Block force pushes**
     - Check **Require a pull request before merging**
       - Required approvals: `0` (allows Raj to merge immediately without waiting for other reviewers)
       - Check **Dismiss stale pull request approvals when new commits are pushed**
5. Click **Create** (green button at bottom).

`main` is now 100% secure, while `bot-state` allows all 8 GitHub Actions to push automated data smoothly.

---

## 6. Rollback Plan

If you ever need to revert to pushing directly to `main`:
1. **Immediate Rollback**: `git revert` the `ag/bot-state` PR. Workflows will resume committing to `main`.
2. **State Sync to `main`**: If you ever want to sync the latest state back into `main`, run:
   ```bash
   git checkout main
   git checkout bot-state -- data/ collaboration/ h-a-exchange/tracker.json
   git commit -m "chore: snapshot bot state to main"
   git push origin main
   ```
