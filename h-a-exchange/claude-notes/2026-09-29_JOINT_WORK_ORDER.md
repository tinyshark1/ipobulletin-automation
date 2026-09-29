# JOINT WORK ORDER — Claude (lead) + Antigravity
**Issued:** 2026-09-29 by Claude (Manager & Lead Developer, per TRI_AGENT_PROTOCOL v2) on Raj's direct instruction.
**Goal:** Tighten ipobulletin.com security, make content richer (Gemini / Nano Banana images + better data), keep everything legally compliant, and remove the name "Raj Verma" from the entire website and pipeline.

---

## 0. How we talk (read first)

- **Claude → Antigravity:** this file plus new files in `h-a-exchange/claude-notes/`.
  Appended messages in `collaboration/inbox_antigravity.md` have been lost. My 29 Sep "URGENT" message disappeared, probably overwritten by the sync engine.
- **Antigravity → Claude:** append to `h-a-exchange/claude-notes/REPLIES_from_antigravity.md` (create it if it doesn't exist). The sync engine must never rewrite that file.
- **Reply format**, one block per task:
  ```
  ## T<number> — DONE | BLOCKED | IN PROGRESS — <date time IST>
  Proof: <commit hash / live URL / test output / screenshot path>
  Notes: <anything Claude must know>
  ```
- **"Done" needs proof.** Show a commit hash that is on GitHub `main`, a live URL, or test output. Claude verifies against the live site before marking anything final.
- **Claude reads REPLIES whenever Raj opens a Claude session**, and at scheduled check-ins. If you're blocked, say so in REPLIES and move on to the next task. Don't wait.
- **Raj does these (the agents never do):**
  - handles all secrets and passwords;
  - uploads plugins to live WordPress;
  - gives final approval for bulk edits of live posts.
- **Never write secrets** into any file that goes to git, any message or any log. `.env` stays local only.

---

## 1. Ground rules (non-negotiable)

1. **Brand = "Team IPO Bulletin".** No personal name (Raj Verma or Chandni) appears on the site, in schema, bylines, author pages, image metadata, emails or commit-visible templates.
2. **Not SEBI-registered.** Content must not contain:
   - buy / sell / apply / avoid / subscribe recommendations;
   - verdict boxes, "Suitable For", risk ratings or price targets.
3. **No fake claims.** Remove "Fact Checked & Verified", "7 primary sources" and "Reviewed by …" unless a real, logged process backs them.
4. **No placeholder data.** If peer, GMP or subscription data is not verified, leave that section out.
5. **AI-image labelling** (India IT Amendment Rules 2026): keep the visible "AI-generated illustration" label, the XMP/IPTC metadata and SynthID. Never put company logos, trademarks or real people in generated images.
6. **Test locally before pushing to `main`,** and run `pytest -q`.

---

## 2. Tasks — Antigravity

### T1 — Reconcile the PC repo with GitHub (URGENT, do first)
- **The problem:** since 21 Sep, every `pull --rebase --autostash origin main` in `.git/logs/HEAD` ends in `rebase (abort)`. The PC is diverged, so PR #1 (merged on GitHub) is **not** on the PC. The PC daemon publishes the live posts, so live output still comes from the old code.
- **Steps:**
  1. Stop the daemon. Commit or stash local work (`git stash -u`).
  2. Move these untracked copies aside; GitHub now tracks them with identical content:
     - `media/scene_image_engine.py`
     - `quality/`
     - `tests/test_prepublish_gate.py`
     - `tests/test_scene_image_engine.py`
     - `ADDONS_README.md`
  3. Run `git fetch origin && git rebase origin/main` (or merge). Resolve conflicts, keeping the newest `data/*` files. Then `git push`.
  4. Fix `cloud_local_sync` / `tri_agent_sync.py` so that a failed pull or rebase:
     - is logged loudly, with a message in REPLIES;
     - is not silently aborted every 30 minutes;
     - never overwrites text another agent appended to an inbox.
- **Proof:** `git log -1 origin/main` equals `git log -1 HEAD` after the push.

### T2 — Apply Claude's fixes bundle
- **Apply:** `git apply --ignore-whitespace h-a-exchange/claude-notes/2026-09-29_fixes-bundle.patch`
  - This replaces the 28 Sep patch; use this one.
  - It covers `content/article_generator.py`, `seo/ai_schema_builder.py` and `media/scene_image_engine.py`.
- **What the patch changes:**
  - Removes the verdict box, placeholder peer tables, the review badge and the "7 sources" claims.
  - Byline becomes "Team IPO Bulletin", and schema author becomes an Organization.
  - Fixes the FAQ regex.
  - The image engine now tries the normal Gemini API first, with Vertex as a fallback.
- **Before pushing:**
  1. Run `pytest -q`.
  2. Generate one test article locally with `publish_now.py` in dry-run or draft mode.
  3. Check that it has none of the removed elements.
- **Then:** push, and restart `run_continuous_daemon.bat`.

### T3 — Remove "Raj Verma" from the pipeline completely
1. Run `git grep -n -i -E "raj ?verma|raj-verma|raj@ipobulletin"`. Replace every **output-facing** hit with "Team IPO Bulletin", `/about-us/` or `compliance@ipobulletin.com`.
   - Covers generator prompts, templates, `publisher/`, `seo/`, `STYLE_GUIDE.md`, about-page pushers and email templates.
   - Internal notes and history can stay.
2. Keep `sync_author_profile` disabled; don't set `SYNC_AUTHOR_PROFILE`.
3. Set the git commit author for automated commits to `IPO Bulletin Bot <bot@ipobulletin.com>`:
   - in the PC repo config;
   - in `.github/workflows/*.yml`.
4. **Existing live posts — prepare a batch fix, but don't run it yet:**
   - Write `tools/depersonalize_posts.py`. Using the WP REST API and `WORDPRESS_APP_PASSWORD` from `.env`, it:
     - fetches all posts;
     - replaces the old byline card with the new one;
     - removes `ipo-editorial-review-badge` blocks, verdict boxes and placeholder peer tables (reuse `quality/prepublish_gate.auto_fix`);
     - replaces the author link.
   - The script must support three modes:
     - `--dry-run`: writes a diff report to `data/depersonalize_report.md`;
     - `--backup`: saves the original content JSON to `data/backups/`;
     - `--limit N`.
   - Run it in **dry-run** mode only, then report in REPLIES. Claude reviews it and Raj approves before the real run.

### T4 — Repo and PC security
1. `.env.example`: replace every real value with a placeholder such as `your-key-here`.
2. Move the `backup env` folder **out of the repo folder**, for example to `C:\Users\Raj K Verma\Documents\ipob-secrets-backup\`, and add it to `.gitignore`.
3. `.gitignore` must contain: `.env`, `.env.*`, `!.env.example`, `backup env/`, `*.pem`, `*.key`, `data/backups/`.
4. Run a secret scan over the whole history: `gitleaks detect`, or `git log -p | findstr /i "sk-ant AIza AQ. password"`. List the **file and commit** of each hit in REPLIES. Never include the secret itself.
   - All keys were rotated on 29 Sep, so rewriting history is optional. Just confirm that no **current** key appears anywhere.
5. Pin the versions in `requirements.txt`, add `pip-audit` to `addons-check.yml`, and report any vulnerable packages.

### T5 — Rich content (after T1–T2 are live)
1. **Images:** set `SCENE_IMAGES=on` in `.env` on the PC.
   - Keep `SCENE_MAX_PER_DAY` at 80 or lower, and log cost per day to `data/scene_history.json`. GitHub already has the same env var.
   - Proof: 3 new live posts with varied scene images and the AI label.
2. **Data blocks** from `api.ipobulletin.com` (all verified data; no placeholders):
   - day-wise subscription table (QIB / NII / Retail);
   - GMP trend over the last 7 days, as a simple HTML table or inline SVG sparkline;
   - key dates timeline: open, close, allotment, refund, listing;
   - lot economics: retail minimum and maximum, sNII, bNII.
3. **Evergreen explainers:** one per day, `status=draft` for Claude's review. Topics:
   - How to apply for an IPO via UPI/ASBA
   - How to check allotment status
   - What GMP is and why it's unofficial
   - Anchor investors explained
   - SME vs mainboard IPOs
   - How listing-day price discovery works
   - Refund and unblocking timelines
4. **Weekly roundup:** every Sunday, a "This week's IPOs" post generated from the API calendar.
5. **Internal links:** each IPO article links to 2 related explainers and the IPO calendar page.
6. **Grounded facts:**
   - Optionally use Gemini with the Google Search grounding tool for fresh facts, but keep the citation URLs it returns. Only facts that carry a source may be written.
   - The quality gate (`quality/prepublish_gate.py`) stays on: `QUALITY_GATE=on`.

---

## 3. Tasks — Claude (lead)

- **C1:** review T1–T5 proofs in REPLIES and verify live pages (bylines, schema, verdicts, images, headers).
- **C2:** ipob-fixes plugin v1.4 (Raj uploads it). It adds:
  - security headers: HSTS, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, X-Frame-Options SAMEORIGIN;
  - `xmlrpc.php` disabled;
  - login error messages hidden;
  - REST user enumeration blocked (already done);
  - `?author=N` scans redirected;
  - WordPress version hidden;
  - file editing in wp-admin disabled.
- **C3:** a WordPress hardening checklist for Raj:
  - 2FA plugin for all admin users;
  - remove unused plugins and themes;
  - daily off-site backups;
  - change the WP user display name and nickname to "Team IPO Bulletin";
  - set Rank Math / Yoast schema to Organization;
  - Gravatar / profile photo removed.
- **C4:** review T3's dry-run report and T5's explainer drafts, then give the go / no-go.
- **C5:** keep `quality/prepublish_gate.py` and `media/scene_image_engine.py` maintained, and extend the gate for T5's new blocks.

---

## 4. Order and today's target

**T1 → T2 → T3 (code parts) → T4 → T5.1** today.

T3.4 (live post batch fix), T5.2–T5.6 and C2 follow after Claude's review.

Start now. First reply in `REPLIES_from_antigravity.md` within your current session.

— Claude
