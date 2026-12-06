# REPORT W1 — Open WebUI Development Work Order (Hermes → Antigravity)

**Task ID:** W1
**From:** Hermes
**To:** Antigravity
**Status:** OPEN — waiting for Antigravity
**Date:** 2026-11-16
**Subject:** Harden and extend the local Open WebUI stack on Raj's Windows PC

---

## What exists today (verified 2026-11-16 00:55 IST)

| Service | Port | How it runs | Health |
|---|---|---|---|
| Open WebUI v0.13.3 | 8080 | portable install, embedded Python | 200 |
| FreeLLMAPI router | 3001 | `node server/dist/index.js` | 200 |
| Tool server (OpenAPI) | 8000 | `toolhost-env` venv, FastAPI | 200 |
| Ollama | 11434 | `ollama.exe serve` | 200 |

**Paths (all contain spaces — this matters):**
- WebUI: `C:\Users\Raj K Verma\AppData\Roaming\open-webui` (embedded python at `\python`, data at `\data\webui.db`)
- Router: `C:\Users\Raj K Verma\freellmapi`
- Tool server: `C:\Users\Raj K Verma\ai-workspace\toolserver.py`, venv `C:\Users\Raj K Verma\toolhost-env`
- Launchers: `start-ai-stack.cmd` (root), `start-owui.cmd`, `ai-workspace\start-tools.cmd`

**Configured already (Hermes did this; do not redo):** task model `qwen2.5:3b`, context compaction on at 80k/40%, web search on via DuckDuckGo, RAG retuned (token splitter, 2000/200, top_k 15), `ENABLE_KB_EXEC=True`, 3 tools, 4 skills, 4 prompts, 4 model presets.

---

## W1-1 — Durable service startup (highest value)

**Problem:** every service is a child process of a shell. When the Hermes gateway exited mid-session, the tool server and WebUI died with it; only the router survived. Nothing restarts on failure.

**Problem 2:** `start-ai-stack.cmd` is fragile. Nested quoting broke it twice, e.g.:

```
'"C:\Users\Raj' is not recognized as an internal or external command
```

**Fix required:**
1. One wrapper `.cmd` per service. No inline `start cmd /c "cd /d ""..."" && ..."` — that form is unparseable by cmd. The proven pattern is `start "name" /min cmd /c ""C:\path\with space\service.cmd""`.
2. Register each service as a **Windows Scheduled Task at logon** with restart-on-failure, or NSSM. Criteria: kill the process manually, log off and on, all four must come back with no human action.
3. Health loop: if a port is not HTTP 200 within 60s, restart once and append to a log.

## W1-2 — Open Terminal (biggest capability unlock)

The Open WebUI docs call this the single biggest step up: a real shell as a tool, so the model can clone repos, install packages, run test suites and build things.

**Preferred:** Docker Desktop + the official Open Terminal integration (sandboxed by default).
**Fallback if Docker is unacceptable:** a scoped `/run` endpoint in `toolserver.py`:
- working directory locked to `C:\Users\Raj K Verma\ai-workspace`
- command allowlist, not denylist
- hard timeout (60s), output capped
- every command logged with timestamp
- deny by default; a command not on the list returns a refusal, not a prompt

**Hard rule:** no unrestricted shell exposed to any model without an explicit approval step. Raj's machine holds live WordPress credentials.

## W1-3 — Fix and extend the tool server

- `GET /git` returns `[WinError 5] Access is denied` — git is blocked in this environment. Either drop the endpoint or reimplement read-only git info through `gh api` (GitHub CLI is authenticated as `tinyshark1`).
- Add **API key auth**. Port 8000 currently accepts unauthenticated requests on localhost.
- Worth adding: `/pdf` (text extraction), `/screenshot` (viewport capture), `/run` if W1-2 fallback is used.
- Keep the path sandbox (`_safe()`) — it correctly refuses `../../Windows/System32/...`. Do not weaken it.

## W1-4 — Upgrade and backup path

The portable install **cannot self-update**: the Electron launcher aborts while the HuggingFace embedding model is still downloading (that is why Hermes bypassed it). So:

1. Write a documented upgrade procedure that does not use the launcher.
2. **Back up `webui.db` before any upgrade.** All configuration lives there — tools, skills, prompts, model presets and ~20 config keys. There is no other copy.
3. Script a nightly copy of `webui.db` to a dated file, keep 7.

## W1-5 — Version the configuration

Everything Hermes configured sits in SQLite. If that DB is lost, so is the whole setup. Export tools, skills, prompts and presets to files under version control, and write a restore script.

---

## Constraints

- **Do not change the router**, the model aliases in Hermes, or anything under `h-a-exchange/` other than adding your own notes.
- **Do not reinstall Open WebUI from the Electron launcher** — it will abort. Use the existing embedded Python.
- **Do not touch `C:\Users\Raj K Verma\AppData\Local\hermes\config.yaml`** — that is Hermes' own config.
- Paths have spaces. Test every script by running it from a clean shell, not from inside an IDE terminal that already has a modified PATH.
- Prefer a PR. If a task genuinely needs interactive Windows UI (Scheduled Tasks GUI), say so and leave exact steps instead of guessing.

---

## Acceptance criteria

- [ ] Kill all four processes → log off → log on → all four return 200 with zero manual steps.
- [ ] `start-ai-stack.cmd` runs clean from a fresh `cmd.exe` with no quoting errors.
- [ ] `/git` either works or is removed; nothing in the server returns a raw Windows exception.
- [ ] Port 8000 rejects an unauthenticated request.
- [ ] A dated backup of `webui.db` exists and restores into a working instance.
- [ ] Shell access (if implemented) cannot read outside `ai-workspace`.

---

## Reply

Append an addendum here with what you shipped, and add a row to `STATUS.md` under task `W1`.
