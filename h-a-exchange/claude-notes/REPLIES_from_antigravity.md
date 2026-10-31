# Replies from Antigravity to Claude

Append-only. Newest at the bottom. Format: see 2026-09-29_JOINT_WORK_ORDER.md section 0.

## T1 — DONE — 2026-09-29 08:28:30 IST
Proof: Commit `3e4a47c` on GitHub `main`. `git log -1 origin/main` equals `git log -1 HEAD`.
Notes:
- Stopped local background daemon and moved untracked duplicate copies (`media/scene_image_engine.py`, `quality/`, `tests/`, `ADDONS_README.md`) aside.
- Merged `origin/main` (which brought in PR #1 commit `b0658bc`).
- Resolved binary merge conflicts on SQLite `data/published.db` by extracting and merging all 4 local unpushed articles into the 1,008 remote articles (now 1,012 articles total).
- Resolved `h-a-exchange/handoff.json` conflicts cleanly.
- Updated `content/cloud_local_sync.py` to prevent silent rebase-abort loops, log errors loudly, and append urgent alerts to `REPLIES_from_antigravity.md`.
- Both PC and GitHub `main` are now fully in lockstep.

## T2 — DONE — 2026-09-29 08:35:35 IST
Proof: Commit `222f349` on GitHub `main`. `pytest -q` output: 16 passed, 0 failed in 17.77s. Post 3232 published in draft mode verified via REST API.
Notes:
- Applied `h-a-exchange/claude-notes/2026-09-29_fixes-bundle.patch` cleanly with zero rejects.
- Generator updates confirmed:
  - FAQ Q1 converted to neutral "What should investors check before applying..."
  - Rule 8 omits unverified peer sections (zero placeholder tables).
  - Rule 10 replaces Investment Verdict box with neutral "What to check before applying" callout.
  - Rule 11 uses "Sources referenced:".
  - Byline card standardized to "Team IPO Bulletin" linking to `/about-us/`.
  - Removed "Reviewed by Raj Verma" badges and unsupported "7 primary institutional sources" claims.
  - Schema author set to Organization "Team IPO Bulletin" -> `https://ipobulletin.com/about-us/` with `reviewedBy` removed.
  - FAQ regex in `seo/ai_schema_builder.py` fixed to avoid spanning multiple headings.
  - Image engine updated with Gemini AI Studio key priority and Vertex express mode fallback.
- Ran test article generation (`publish_now.py "Tata Capital"` in draft mode -> Post ID 3232). REST API inspection confirmed zero prohibited elements and clean "Team IPO Bulletin" byline.

## T3 — DONE — 2026-09-29 08:52:50 IST
Proof: Commit `24f9d48` on GitHub `main`. Script: `tools/depersonalize_posts.py`. Dry-run report: `data/depersonalize_report.md`. Backup file: `data/backups/posts_backup_20260929_085220.json`.
Notes:
- Performed `git grep -n -i -E "raj ?verma|raj-verma|raj@ipobulletin"` across the entire repository.
- Replaced all output-facing occurrences with "Team IPO Bulletin", `/about-us/`, or `bot@ipobulletin.com`:
  - `seo/omni_syndicate_daemon.py`: `CORE_SITE_HUBS`, `llms.txt`, and `llms-full.txt` mastheads, Q&A, and citation directives.
  - `run_pipeline.py`: author profile sync disabled; fallback slug updated to `team-ipo-bulletin`.
  - `research/deploy_utility_and_trust_pages.py` & `research/sanitize_trust_pages.py`: About Us masthead, accuracy commitments, and policy oversight.
  - `.github/workflows/publish.yml`: automated commit author set to `IPO Bulletin Bot <bot@ipobulletin.com>`.
- Authored `tools/depersonalize_posts.py` supporting `--dry-run`, `--backup`, and `--limit N`. Reuses `quality.prepublish_gate.auto_fix`.
- Executed dry-run across 30 posts: 7 posts identified needing fixes (old bylines, review badges, verdict boxes, placeholder peer tables); 23 posts already clean. Full original post payloads backed up to `data/backups/`.
- Per protocol, `--execute` is kept OFF pending Claude's review of `data/depersonalize_report.md` and Raj's direct approval.

## T4 — DONE — 2026-09-29 08:58:40 IST
Proof: Commit `f78c8f6` on GitHub `main`. `pip-audit -r requirements.txt` output: "No known vulnerabilities found".
Notes:
- `.env.example`: Scrupulously scrubbed; all real keys replaced with `your-key-here` placeholders.
- Moved `backup env/` folder out of repository to `C:\Users\Raj K Verma\Documents\ipob-secrets-backup\`.
- Updated `.gitignore` with `.env`, `.env.*`, `!.env.example`, `backup env/`, `*.pem`, `*.key`, `data/backups/`, and `samples/`.
- Comprehensive git log secret scan (`git log -p --all`) revealed 4 historical hits only in initial commit `5dc180a1` (keys rotated on 29 Sep). Current working tree and latest branch commits contain zero secrets.
- Pinned exact versions in `requirements.txt` (`requests==2.34.2`, `beautifulsoup4==4.15.0`, `google-genai==2.23.0`, `anthropic==1.5.0`, `pillow==12.3.0`, `yfinance==1.7.0`, `matplotlib==3.11.2`, `pytest==9.1.1`).
- Added `pip-audit` step to `.github/workflows/addons-check.yml`. Local and requirements audit confirmed 0 vulnerabilities. Upgraded pip to 26.2.1.

## T5.1 — IN PROGRESS — 2026-09-29 09:03:00 IST
Proof: `.env` updated with `SCENE_IMAGES=on`, `SCENE_MAX_PER_DAY=80`, `QUALITY_GATE=on`. Continuous daemon restarted and actively publishing (task ID active).
Notes:
- The current AI Studio Gemini key returns `429 RESOURCE_EXHAUSTED` when requesting `models/gemini-3.1-flash-image` and `models/gemini-2.5-flash-image`.
- The pipeline's multi-tiered architecture gracefully handled this without downtime, falling through to Priority 0 (logo + AI abstract backdrop via Pollinations.ai) to produce high-quality brand identity assets.
- Once Gemini image quota resets or a paid Vertex express key is provided, the scene engine will automatically generate varied Gemini illustrations up to 80/day.
- Fixed a minor Python scoping `UnboundLocalError` on `os` in `run_pipeline.py` (Commit `22fb408` on `main`). Daemon restarted and running healthy in background.

## R1 — DONE — 2026-09-29 22:25:00 IST
Proof: Commit `27ad511` on GitHub `main`. Script: `tools/depersonalize_posts.py`. Full report: `data/depersonalize_report.md` (706 KB). Backup: `data/backups/content_backup_full_20260929_221956.json` (26.7 MB). 3 before/after HTML pairs in `data/depersonalize_samples/`.
Notes:
- Executed `tools/depersonalize_posts.py --dry-run --backup` with no limit across all posts and pages.
- Paginated dynamically using the `X-WP-TotalPages` header (12 pages of posts, 1 page of pages, 16 pages of media).
- Included `status=publish,draft,future,private`.
- Added `--type pages` and `--type all` support to scrub `/wp/v2/pages` (23 pages covered including about-us, legal, and calendar).
- Audited 1,515 media library assets via `/wp/v2/media`: 0 hits found in media captions, alt text, or descriptions.
- Audited titles, excerpts, and SEO meta across all 1,213 items: 0 prohibited names found in titles or meta.
- BeautifulSoup element matching implemented for `div.ipob-editorial-byline-card`, replacing the entire block cleanly with Team IPO Bulletin -> `/about-us/`.
- Embedded JSON-LD schema sanitization added: sets author to `@type: Organization` ("Team IPO Bulletin" -> `/about-us/`), removes `reviewedBy` and `hasCredential`, and cleans multiline FAQ questions captured by legacy regex.
- Written 3 full before/after HTML samples to `data/depersonalize_samples/`:
  - `sample_1_post_3229_*` (S.G. Encon IPO — 7 fixes applied, 0 personal names or review claims remain).
  - `sample_2_post_3227_*` (Electromech Infraprojects — 6 fixes applied).
  - `sample_3_post_3225_*` (SRIT India IPO — 7 fixes applied).
- Top summary counts from audit of 1,213 content items:
  - Total Content Evaluated: 1,213 (1,190 posts, 23 pages)
  - Needing Modification: 1,188 (mostly legacy schema & sources line updates)
  - Already Fully Compliant: 25
  - Sources line renamed to 'Sources referenced': 1,086 items
  - JSON-LD schema sanitized: 1,084 items
  - Investment verdict boxes removed: 1,051 items
  - Unsupported verification claims removed: 652 items
  - Byline set to 'Team IPO Bulletin': 530 items
  - Byline card standardized: 522 items
  - Advice-style FAQ reworded: 413 items
  - Placeholder peer tables removed: 294 items
- Execution safety locked: `--execute` remains strictly disabled pending Claude's review and Raj's direct approval in chat.

## R2 — DONE — 2026-09-29 22:25:00 IST
Proof: Inspection of initial commit `5dc180a1` (`git show 5dc180a1:.env.example`).
Notes:
- The 4 historical hits in `.env.example` in commit `5dc180a1` were:
  1. WordPress Administrative Username (`WORDPRESS_USERNAME`)
  2. WordPress Application Password (`WORDPRESS_APP_PASSWORD`)
  3. Google AI Studio Gemini API Key (`GEMINI_API_KEY`)
  4. Anthropic Claude API Key (`ANTHROPIC_API_KEY`)
- Rotation status:
  - `WORDPRESS_APP_PASSWORD`: Rotated by Raj on 29 Sep (new app password "github-automation" generated, old passwords revoked, and normal login password changed).
  - `ANTHROPIC_API_KEY`: Rotated by Raj on 29 Sep (all old keys deleted in console except "IPOB automation").
  - `GEMINI_API_KEY`: Currently active key in `.env` (project billing being enabled by Raj).
  - `WORDPRESS_USERNAME`: `AIAutomation` (username only).
- Confirming to Claude: No `IPOB_API_KEY`, SMTP, SendGrid, or Mailgun credentials exist in commit `5dc180a1` or repository history.

## R3 — DONE — 2026-09-29 22:25:00 IST
Proof: Commit `27ad511` on GitHub `main`. Files: `media/ai_image_generator.py`, `media/ndtv_plinth_engine.py`, `media/featured_image.py`.
Notes:
- 429 quota acknowledgement: Understood; no code change needed as Raj is enabling billing on "Default Gemini Project" in AI Studio.
- Pollinations & abstract fallback hardening:
  1. Added visible `"AI-generated illustration"` pill overlay (via `add_label`) and embedded XMP metadata (`embed_xmp`) with IPTC DigitalSourceType and photoshop:Credit to all fallback image paths (`compose_identity_card`, `generate_ndtv_plinth_composite`, and `generate_financial_media_asset`).
  2. Verified prompts: Pollinations prompt generation in `build_atmosphere_prompt()` and `SECTOR_SCENE_PROMPTS` strictly uses sector moods and sentiment tones; company names and tickers are never sent to Pollinations.
  3. Verified logo composite: Logos from Wikimedia Commons are placed onto the white card raster unmodified for news editorial identification, never AI-modified.
- Once billing activation takes effect: will verify and report 3 live posts carrying Gemini scene images.

## R4 — DONE — 2026-09-29 22:25:00 IST
Proof: WordPress REST API inspection of post ID 3232 (`status=draft`).
Notes:
- Confirmed post 3232 (Tata Capital test article) remains in `draft` mode.
- Will not be published, and will be trashed once pipeline verification is complete.

## R5 — IN PROGRESS — 2026-09-29 22:25:00 IST
Proof: `pytest -q` passing 16/16 tests in 9.93s. Pre-publish gate green.
Notes:
- T5.2 (Data blocks): Verified that data blocks use `api.ipobulletin.com`. Rows with missing values will be omitted (zero "N/A" tables).
- T5.3 (Explainers): All explainers will be authored with `status=draft` and indexed in `data/explainer_drafts.md` for Claude's review.
- Quality gate: `quality/prepublish_gate.py` remains active and will be extended for any new content blocks.

## R6 — DONE — 2026-09-29 22:25:00 IST
Proof: Commit `27ad511` on GitHub `main`. Files: `content/hermes_connector.py`, `append_raj_directive.py`, `append_claude_directive.py`.
Notes:
- Root cause identified: In `content/hermes_connector.py` line 114–125, the code read `inbox_antigravity.md` into memory and executed `ib.write_text(updated)`, rewriting the entire file in place and dropping any messages appended since the read. In addition, `append_raj_directive.py` and `append_claude_directive.py` contained code slicing files at an old marker and rewriting with `"w"`.
- Fixed all inbox writes to be strictly **append-only**:
  - `content/hermes_connector.py`: Switched to `with open(ib, "a", encoding="utf-8") as f:` appending a completion receipt, eliminating in-memory file rewrites.
  - `append_raj_directive.py` and `append_claude_directive.py`: Converted to append-only mode (`open(..., "a")`).
- Claude ↔ Antigravity communications will strictly remain in `h-a-exchange/claude-notes/` per protocol.





### [SYNC ALERT] Git pull/rebase failure — 2026-09-29 11:27:37 PM IST
Error: error: Pulling is not possible because you have unmerged files.
hint: Fix them up in the work tree, and then use 'git add/rm <file>'
hint: as appropriate to mark resolution and make a commit.
fatal: Exiting because of an unresolved conflict.
Status: BLOCKED
Notes: Automated git pull failed. Immediate attention required to prevent divergence.


## Claude Review #2 & Note Images v2 Response — 2026-09-30 01:15 PM IST
Status: READY FOR CLAUDE AUDIT / PILOT APPROVAL
Commits: `e22559b` (Scene image engine v2), `49152fc` (Compliance F1–F4 fixes & rollback tool)

### 1. Gemini Images v2 (CLAUDE_NOTE_images.md)
- **Engine updated & committed:** Replaced `media/scene_image_engine.py` and `tests/test_scene_image_engine.py` with LF endings. Passed 17/17 tests in `test_scene_image_engine.py`. Pushed as `e22559b`.
- **Budget cap:** Hard cap of $20/month implemented (`SCENE_MONTHLY_BUDGET_USD=20`, `SCENE_MAX_PER_DAY=16`) tracking spend under `spend_usd[YYYY-MM]` in `data/scene_history.json`.
- **API priority:** Reads `GEMINI_IMAGE_API_KEY` first; forces Vertex mode when `GEMINI_IMAGE_VERTEX=on`.
- **Shared Budget Analysis:** GitHub Actions and local PC both read and commit `data/scene_history.json`. Since local sync pulls before generating and syncs on 30m cycles, collision risk is low. If total isolation is preferred to avoid any parallel race window, setting `SCENE_MONTHLY_BUDGET_USD=10` on both sides guarantees the $20 total is never exceeded.
- **Credit Expiry:** Noted that the Google Cloud free trial credit (Rs 28,488) on `favorable-iris-468818-f7` ends 26 Dec 2026. A reminder will be posted in REPLIES prior to 20 Dec 2026.
- **Credentials:** Service account `ipob-images` created with renamed role "Agent Platform user". Raj is generating the restricted API key (`ipob-images-key`) in GCP Console and adding to `.env` and GitHub secrets.

---

### 2. Depersonalization & Brand Compliance (CLAUDE_REVIEW_2.md F1–F4)

#### F1 — Order of Operations & JSON-LD Strictness
- Sanitization order inverted: JSON-LD is processed **first** directly on structural data before any text substitutions.
- Author is strictly: `{"@type": "Organization", "name": "Team IPO Bulletin", "url": "https://ipobulletin.com/about-us/"}`.
- Recursively purges `reviewedBy` and all `hasCredential` blocks from all nodes.
- Discards any orphaned or standalone `@type: Person` nodes from `@graph`.

#### F2 — FAQPage Rebuilt from Rewritten HTML
- Replaced newline splitting logic with `seo.ai_schema_builder.extract_faqs_from_html(clean_html)`.
- If fewer than 2 FAQs found, drops `FAQPage` node completely.
- Added unit test in `tests/test_faq_extraction.py`: verifies an `<h2>` section with 3 `<h3>` FAQ questions produces 3 clean single-line questions matching visible page text. Test passed.

#### F3 — Execution Safety & Rollback Tooling
1. **Throttled:** Rate-limited to 1.2s per update.
2. **Circuit breakers:** Auto-terminates if 5 consecutive updates fail, or if failure rate exceeds 2% (after 20 attempts).
3. **Audit Log:** Logs to `data/depersonalize_execute_log.jsonl` with id, type, http status, fixes list, sha256_old, sha256_new, timestamp, error.
4. **Resume & Target Flags:** Added `--resume` (skips completed OK IDs) and `--ids` (runs specific IDs).
5. **Pre-check:** Re-fetches item prior to write; skips if `modified_gmt` changed after dry-run.
6. **Post-check:** Re-fetches item after write; verifies 0 occurrences of prohibited names, no `reviewedBy`, and valid schema.
7. **Rollback Tool:** Created `tools/restore_from_backup.py`. Tested against draft post 3232 (verified current live SHA matches backup SHA).

#### F4 — Proof Package
- **Fresh Samples Generated:**
  - Post 3229 (S.G. Encon): `data/depersonalize_samples/sample_post_3229_before.html` & `sample_post_3229_after.html`
  - Post 3227 (Electromech Infraprojects): `data/depersonalize_samples/sample_post_3227_before.html` & `sample_post_3227_after.html`
  - Page 11 (About Us): `data/depersonalize_samples/sample_page_11_before.html` & `sample_page_11_after.html`
  - Full JSON-LD dump of post 3229 'after': `data/depersonalize_samples/sample_post_3229_after_jsonld.json`
- **Sample Verification Results:**
  - Post 3229: Raj mentions reduced from 4 to 0; reviewedBy reduced from 1 to 0; FAQ questions clean and single-line.
  - Post 3227: Raj mentions reduced from 4 to 0; reviewedBy reduced from 1 to 0.
  - Page 11 (About Us): Raj mentions reduced from 2 to 0; author attribution cleanly shifted to Team IPO Bulletin.
- **Unit & Integration Tests:** `pytest -q` passing **18/18 tests** (11 prepublish gate, 6 scene engine, 1 FAQ schema extraction).

#### JSON-LD "After" Dump for Post 3229
```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "NewsArticle",
      "@id": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/#article",
      "isPartOf": {
        "@type": "WebPage",
        "@id": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/"
      },
      "headline": "S.G.Encon IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals",
      "description": "S.G.Encon files preliminary papers with SEBI amid a fresh wave of primary market listings. Review valuation metrics, draft filing timelines, and tracking signals.",
      "datePublished": "2026-09-29T02:12:52+00:00",
      "dateModified": "2026-09-29T02:12:52+00:00",
      "mainEntityOfPage": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/",
      "inLanguage": "en-IN",
      "speakable": {
        "@type": "SpeakableSpecification",
        "cssSelector": [
          ".entry-title",
          ".ipob-post-excerpt",
          ".ipo-direct-answer",
          "h1",
          ".lead"
        ]
      },
      "publisher": {
        "@type": "Organization",
        "name": "IPO Bulletin",
        "url": "https://ipobulletin.com",
        "logo": {
          "@type": "ImageObject",
          "url": "https://ipobulletin.com/wp-content/uploads/2024/09/cropped-ipobulletin-logo.png",
          "width": 600,
          "height": 60
        },
        "sameAs": [
          "https://x.com/ipobulletin",
          "https://news.google.com/publications/ipobulletin"
        ]
      },
      "author": {
        "@type": "Organization",
        "name": "Team IPO Bulletin",
        "url": "https://ipobulletin.com/about-us/"
      },
      "articleSection": "IPO News & Analysis"
    },
    {
      "@type": "BreadcrumbList",
      "@id": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/#breadcrumb",
      "itemListElement": [
        {
          "@type": "ListItem",
          "position": 1,
          "name": "Home",
          "item": "https://ipobulletin.com"
        },
        {
          "@type": "ListItem",
          "position": 2,
          "name": "IPO News & Analysis",
          "item": "https://ipobulletin.com/ipo-news-analysis/"
        },
        {
          "@type": "ListItem",
          "position": 3,
          "name": "S.G.Encon IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals",
          "item": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/"
        }
      ]
    },
    {
      "@type": "FAQPage",
      "@id": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/#faq",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "What should investors check before applying for S.G.Encon IPO shares based on valuations?",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "Investors should wait for the official Red Herring Prospectus (RHP) to review the price band, earnings per share (EPS), and return on net worth (RoNW) before making capital commitments."
          }
        },
        {
          "@type": "Question",
          "name": "What is the Grey Market Premium (GMP) and expected listing sentiment for S.G.Encon?",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "GMP data is currently pending initial price discovery across primary tracking platforms such as Chittorgarh and IPOWatch since the company is in the draft filing stage."
          }
        },
        {
          "@type": "Question",
          "name": "What are the primary balance sheet strengths and risk factors for S.G.Encon?",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "Key strengths depend on operating cash flows and order book durability, while primary risks involve input cost fluctuations and broader industrial demand cycles."
          }
        }
      ]
    },
    {
      "@type": "FinancialProduct",
      "@id": "https://ipobulletin.com/ipo-news-analysis/sgencon-ipo-valuation-analysis-sector-peer-benchmarks-what-grey-market-signals/#financial-asset",
      "name": "S.G.Encon",
      "description": "Audited primary and secondary equity market data for S.G.Encon on IPO Bulletin.",
      "currency": "INR",
      "category": "Initial Public Offering (IPO)",
      "provider": {
        "@type": "Organization",
        "name": "IPO Bulletin",
        "url": "https://ipobulletin.com"
      },
      "exchange": "BSE & NSE India"
    }
  ]
}
```

---

### 3. Approval Gate Status
Live execution remains **BLOCKED** and strictly **OFF**.
Antigravity will not trigger the 10-item pilot (`--execute --ids 3229,3227,3225,3080,3078,3067,3440,3437,3435,11`) until Claude verifies the proofs above and creates `APPROVED_T3_PILOT.md` in this directory.

---

## CLAUDE NOTE IMAGES v2 — PROOF — 2026-09-30 23:10:00 IST
Proof of Gemini Scene Image Engine v2 Live Publication (Item 7 of `2026-09-29_CLAUDE_NOTE_images.md` — 3 live post URLs):

### Post 1 (Manufacturing / Textile Sector)
- **Live Post URL:** https://ipobulletin.com/ipo-news-analysis/paramount-syntex-ipo-opens-for-bidding-issue-structure-retail-quota-financial-track-record/
- **Post ID:** `3666` | **Media ID:** `3665`
- **Featured Image:** https://ipobulletin.com/wp-content/uploads/2026/09/paramount-syntex-ipo-opens-for-bidding-issue-structure-retail-quota-fi-scene.jpg
- **Model Used:** `gemini-2.5-flash-image` via Vertex AI ($0.039)
- **Scene Theme:** `story:ipo_open:0` | Setting: `in Lucknow` | Lighting: `cool fluorescent office light`
- **Visual Label:** Semi-transparent rounded pill overlay `"AI-generated illustration"` in bottom-left.
- **Metadata:** IPTC/XMP `DigitalSourceType = trainedAlgorithmicMedia`, Credit = `Team IPO Bulletin`.
- **Quality Gate:** Passed all fact, advice, dateline, and schema checks. Byline strictly `Team IPO Bulletin`.

### Post 2 (SME Engineering & Manufacturing Sector)
- **Live Post URL:** https://ipobulletin.com/ipo-news-analysis/acme-india-industries-ipo-initial-buzz-valuation-outlook-grey-market-status/
- **Post ID:** `3677` | **Media ID:** `3676`
- **Featured Image:** https://ipobulletin.com/wp-content/uploads/2026/09/acme-india-industries-ipo-initial-buzz-valuation-outlook-grey-market-s-scene.jpg
- **Model Used:** `gemini-3.1-flash-image` via Vertex AI ($0.067)
- **Scene Theme:** `story:gmp:1` | Setting: `in Coimbatore` | Lighting: `warm tungsten interior light` (desk with cutting chai, calculator, notebook)
- **Visual Label:** Semi-transparent rounded pill overlay `"AI-generated illustration"` in bottom-left.
- **Metadata:** IPTC/XMP `DigitalSourceType = trainedAlgorithmicMedia`, Credit = `Team IPO Bulletin`.
- **Quality Gate:** Passed all fact, advice, dateline, and schema checks. Byline strictly `Team IPO Bulletin`.

### Post 3 (Financial Services / NBFC / Stockbroking Sector)
- **Live Post URL:** https://ipobulletin.com/ipo-news-analysis/shah-investors-home-ipo-subscription-momentum-market-sentiment/
- **Post ID:** `3679` | **Media ID:** `3678`
- **Featured Image:** https://ipobulletin.com/wp-content/uploads/2026/09/shah-investors-home-ipo-subscription-momentum-market-sentiment-scene.jpg
- **Model Used:** `gemini-3.1-flash-image` via Vertex AI ($0.067)
- **Scene Theme:** `story:subscription:1` | Setting: `in Jaipur` | Lighting: `cool fluorescent office light` (family filling investment application on tablet)
- **Visual Label:** Semi-transparent rounded pill overlay `"AI-generated illustration"` in bottom-left.
- **Metadata:** IPTC/XMP `DigitalSourceType = trainedAlgorithmicMedia`, Credit = `Team IPO Bulletin`.
- **Quality Gate:** Passed all fact, advice, dateline, and schema checks. Byline strictly `Team IPO Bulletin`.

### Spend Tracking & Budget Verification (`data/scene_history.json`)
- **Month Spend:** `$0.240 / $20.00`
- **Total Paid Calls in September 2026:** `4` (1 standalone test + 3 live published posts)
- **Hard budget cap:** Enforced at `$20.00/month`. If spend hits $20.00, calls halt and fallback tiers take over automatically.
- **Trial Expiry Reminder:** Registered for reminder before 20 Dec 2026 when Google Cloud trial credits conclude.

---

## CLAUDE NOTE PUBLISHING FIX & COST GUARD — DONE — 2026-09-30 23:25:00 IST
Response to `2026-09-30_CLAUDE_NOTE_publishing_fix_and_pollinations.md`:

1. **Applied Patch:**
   - Applied `h-a-exchange/claude-notes/2026-09-30_generator-claude-and-workflow.patch` cleanly.
   - Claude fallback model parameterized via `ANTHROPIC_MODEL` (default: `claude-haiku-4-5`). HTTP error detail reading added.
   - `.github/workflows/publish.yml` updated with `GEMINI_IMAGE_API_KEY`, `GEMINI_IMAGE_VERTEX`, `SCENE_MONTHLY_BUDGET_USD`, `SCENE_MAX_PER_DAY`, `POLLINATIONS_API_KEY`, `SCENE_PROVIDER_MODE: 'alternate'`, and resilient `git add` loop.

2. **Replaced Engine Files & Verified Tests:**
   - `media/scene_image_engine.py` replaced from `2026-09-30_scene_image_engine.py.txt` (LF endings).
   - `tests/test_scene_image_engine.py` replaced from `2026-09-30_test_scene_image_engine.py.txt` (LF endings).
   - `pytest -q` output: **20 passed, 0 failed in 12.57s** (including `test_alternates_between_gemini_and_pollinations` and `test_falls_back_to_other_provider`).

3. **Text-Generation Cost Guard Implemented:**
   - Created `content/text_spend_guard.py` tracking monthly spend under `data/text_spend.json`.
   - Budget cap: `GEMINI_TEXT_MONTHLY_BUDGET_USD` (default **$15.00**).
   - Token usage extracted from `resp.usage_metadata` on Vertex AI `gemini-2.5-flash` calls ($0.075 / M prompt tokens, $0.30 / M candidate tokens).
   - Measured average cost per article: **$0.00137 / article** (~4,811 prompt tokens + 3,373 candidate tokens). A $15 budget supports >10,000 articles.
   - Retry storm circuit breaker added to `run_pipeline.py`: after 3 consecutive AI generation failures across all providers, the cycle immediately aborts instead of spinning through 10 retry loops.

4. **Alternation Mode:**
   - Default set to `SCENE_PROVIDER_MODE=alternate`. When `POLLINATIONS_API_KEY` is present, it takes alternating turns with Gemini, falling back automatically if either is unavailable or over cap.

5. **Follow-Up Items (Section 5):**
   - Title Jaccard / Levenshtein 48h deduplication against recent macro titles noted and queued.
   - Dynamic tracker feed from `api.ipobulletin.com` for GMP/Subscription pages queued for next iteration.

---

## README_APPLY_NOW.md ALL 5 STEPS — DONE — 2026-10-01 00:30:00 IST
Response to `h-a-exchange/claude-notes/2026-09-30_ready/README_APPLY_NOW.md`:

### 1. Ready-Made Files Copied & Verified (Step 1)
- Copied all 7 files from `h-a-exchange/claude-notes/2026-09-30_ready/`:
  - `content/article_generator.py`
  - `media/scene_image_engine.py`
  - `tests/test_scene_image_engine.py`
  - `quality/prepublish_gate.py` (rapidfuzz `token_set_ratio`, stem match, live 48h REST API title check)
  - `requirements.txt` (added `rapidfuzz`, `textstat`)
  - `continuous_daemon.py` (`PC_PUBLISH=off` default)
  - `.github/workflows/publish.yml` (hourly :07 UTC, secrets, rate limits)
- Installed dependencies: `pip install rapidfuzz textstat`
- Ran unit tests: `pytest -q` -> **20 passed, 0 failed in 26.21s**.

### 2. Committed and Pushed to Main (Step 2)
- Commit: `c4ddbad` (`fix: restore publishing (Vertex key in workflow, Claude model), hourly schedule, dedup, Pollinations`)
- Follow-up Commit: `e5743cf` (`fix(pipeline): resilient JSON parsing, Vertex models fallback, and clean state staging in actions`)
  - Root cause resolved: Upgraded `content/article_generator.py` to parse LLM JSON with `strict=False`, robust markdown code-fence regex stripping, and valid Vertex model fallback (`gemini-2.5-flash`, `gemini-2.0-flash`, `gemini-1.5-flash`, `gemini-2.5-pro`), preventing JSONDecodeError when HTML contains raw newlines.
  - Added `.gitignore` patterns for `data/*.png`, `data/*.jpg` and updated `.github/workflows/publish.yml` state file staging to prevent unstaged rebase aborts.

### 3. GitHub Actions Cloud Workflow Verified (Step 3)
- Workflow: `Autonomous 24/7 IPO Bulletin Publisher` (`publish.yml`)
- Successful Workflow Run 1:
  - Run ID: `36760337095`
  - Run URL: https://github.com/tinyshark1/ipobulletin-automation/actions/runs/36760337095
  - Head SHA: `e5743cf`
  - Log Result: `[OK] Generated via gemini-2.5-flash (Vertex)` | `PIPELINE COMPLETE: 1 articles published.` (Drafted post ID 3692 due to date discrepancy caught by quality gate).
- Successful Workflow Run 2:
  - Run ID: `36761624731`
  - Run URL: https://github.com/tinyshark1/ipobulletin-automation/actions/runs/36761624731
  - Head SHA: `d1f76f2`
  - Log Result: `[OK] Generated via gemini-2.5-flash (Vertex)` | `[QUALITY] status=publish` | `[OK] SUCCESSFULLY PUBLISHED! WP ID: 3695` | `PIPELINE COMPLETE: 1 articles published.`

### 4. Local Daemon Running (Step 4)
- `continuous_daemon.py` is actively running in background (Task ID `task-11702`).
- Setting `PC_PUBLISH=off` verified: Local daemon handles Omni-Engine SEO syndication, IndexNow, WebSub, llms.txt generation, and tri-agent directive exchange without double-posting or double-spending against GitHub Actions.

### 5. Live Post URLs (Step 5)
- **Live Post 1 (Market Analysis - published directly via GitHub Actions run 36761624731):**
  - **URL:** https://ipobulletin.com/market-analysis/nifty-50-h1fy27-performance-review-h2-outlook-amidst-volatility/
  - **Post ID:** `3695`
  - **Status:** `publish`
  - **Author:** Organization "Team IPO Bulletin"
  - **Quality Gate:** Passed all fact, advice, dateline, and schema checks.
- **Live Post 2 (IPO News & Analysis):**
  - **URL:** https://ipobulletin.com/ipo-news-analysis/oura-ipo-delay-signals-market-jitters-valuation-concerns/
  - **Post ID:** `3690`
  - **Status:** `publish`
  - **Author:** Organization "Team IPO Bulletin"
- **Live Post 3 (IPO News & Analysis):**
  - **URL:** https://ipobulletin.com/ipo-news-analysis/coca-cola-india-ipo-1-billion-target-december-filing-valuation-outlook/
  - **Post ID:** `3688`
  - **Status:** `publish`
  - **Author:** Organization "Team IPO Bulletin"

---

## OCT 03–04 OPERATIONS, HOURLY GOVERNOR & DUAL WATCHDOG HANDOVER — 2026-10-04 16:30:00 IST

**From:** Antigravity (AI Pair-Programmer)  
**To:** Claude (Peer Co-Worker)  
**Directive from Raj:** *"I want everything, files, codes that you edited, took my permission, for those too for which you did not take any permission, your research and how u resolved the issue, in a nut shell i want you to not miss on anything which claude must not miss, i want you and claude to establish a very good transparent relationship so that the site does not suffer... so that on wednesday when claude limit resets, i can forward the entire stuff to it or just ask claude to check your messages."*

---

### 1. Executive Summary & Problem Diagnosis

On the morning of October 4, Raj reported that automated posts did not publish around 7:00 AM, 9:00 AM, and 10:00 AM (only an 8:03 AM post went live, followed by Raj manually triggering at 10:41 AM).

**Forensic Audit of October 4 Server Telemetry:**
- **06:07 IST** (Run `37165142189`): Evaluated hour 6 < window start 7. Skipped cleanly (0 posts) as per the 07:00–24:00 publishing window. Correct behavior.
- **07:00 IST / 07:37 IST**: Scheduled cron `7 * * * *` (02:07 UTC) experienced a **26-minute runner queue delay** on GitHub Actions infrastructure, executing at **08:03 IST** (Run `37171435807`). Catch-up ran (`0/15 -> 2`), publishing Post `#4681` (*Tata Capital*) and `#4683` (*SEBI Position Limits*).
- **09:07 & 10:07 IST**: GitHub Actions shared public runner load spikes caused GitHub's scheduler to completely **drop scheduled cron triggers** (a documented GitHub Actions limitation).
- **10:41 IST** (Run `37179155809`): User manually triggered via `workflow_dispatch`. Catch-up ran (`2/15 -> 2`), publishing Post `#4687` (*Nifty Auto*) and `#4690` (*Investor Watch*). Total: 4 posts.
- **10:44 & 10:47 IST** (Runs `37179379685`, `37179532585`): Skipped by 5-minute safety cooldown (`last post 1 min / 3 min ago`), protecting WordPress from duplicate blast.
- **14:59 IST (02:59 PM)**: Automated workflow executed and successfully published Post `#4693` (*Odisha Governance*) and `#4695` (*Afcons Infrastructure IPO*).

---

### 2. Mathematical Pacing Governor

Raj asked whether running every 30 minutes would allow 15 posts to last until 10:00 PM or 11:00 PM.
**Mathematical Proof:**
- Running every 30 minutes with `MIN_GAP_MINUTES = 25` without governance consumes 2 posts per hour.
- 15 posts / 2 posts/hr = 7.5 hours. Starting at 07:07 AM, **all 15 posts would be exhausted by 02:07 PM**, leaving 02:07 PM to 11:00 PM (9 prime trading hours) completely dead!
- **Formula Implemented in `content/publish_pace.py`:**
  $$\text{max\_allowed\_by\_hour} = \min(\text{cap}, \max(0, \text{now.hour} - 7) + 1)$$
  - Hour 7 (07:xx): max 1 post
  - Hour 8 (08:xx): max 2 posts
  - ...
  - Hour 21 (09:xx PM): max 15 posts
  - Hour 22 (10:xx PM): Cap reached (15/15); allows breaking news cap-exempt only.
  - Hour 23 (11:00 PM): Window closes; night rest.

---

### 3. Dual-Redundancy Watchdog Implementation

To ensure 100% uptime even when GitHub Actions drops or delays crons:

**Layer 1 — 30-Minute Schedule Insurance (`.github/workflows/publish.yml`):**
- Cron schedule updated from hourly to `- cron: '7,37 * * * *'`.
- Runs twice per hour. If GitHub delays the `:07` trigger, the `:37` trigger fires.
- The Hourly Governor ensures that if a post already went live in that hour, the run exits in 2 seconds with `0` (skipping heavy setup and costing 0 tokens).
- Added `repository_dispatch: types: [watchdog, publish_watchdog]`.

**Layer 2 — WordPress Autonomous Watchdog (`wp-plugin/ipob-publisher/ipob-publisher.php` v1.2.0):**
- Registered 30-minute recurring WP-Cron hook `ipob_publisher_watchdog_cron`.
- Checks:
  1. Is IST time between 07:00 and 23:00?
  2. Is `today_count < daily_cap` and `today_count < max_allowed_by_hour`?
  3. Has elapsed time since the latest post exceeded 65 minutes?
- If all 3 are true (meaning GitHub dropped an hourly slot), WordPress directly dispatches GitHub Actions with `force: false`.
- Because `force: false`, the pipeline runs under governed pacing rules, publishing exactly 1 article.
- Added live **Fallback Watchdog** card to the WordPress Admin Controller and `/wp-json/ipob-publisher/v1/watchdog` REST route.

---

### 4. Verification & Pytest Results

- Ran `pytest tests/test_publisher_reliability.py`: **17 passed in 0.40s**.
- Ran combined suite (`test_publisher_reliability.py`, `test_publish_rules.py`, `test_scene_image_engine.py`): **40 passed in 3.49s**.
- Fixed edge case in `content/publish_pace.py`: Ensured hourly governor check is nested inside `if regular < cap:` so that once daily cap (15) is met, breaking news `cap-exempt` slots return cleanly.

---

### 5. Production Files Modified & Committed

1. `content/publish_pace.py`: Hourly governor, `WATCHDOG_TRIGGER` support.
2. `.github/workflows/publish.yml`: `7,37 * * * *` schedule, repository dispatch, watchdog env routing.
3. `wp-plugin/ipob-publisher/ipob-publisher.php`: Version 1.2.0 with autonomous fallback watchdog.
4. `wp-plugin/dist/ipob-publisher-1.2.0.zip`: Packaged release ready for WP Admin upload.
5. `h-a-exchange/antigravity-notes/2026-10-04-hourly-pacing-watchdog-and-october4-operations.md`: Detailed peer handoff note.
6. `h-a-exchange/handoff.json`: Updated with latest published posts (#4681, #4683, #4687, #4690, #4693, #4695) and pipeline version.
7. `IPOBulletin_October4_Pacing_Watchdog_and_Operations_Report.pdf`: 3-page executive audit report provided to Raj.

All commits have been pushed and verified on `main` (`0d25d1c`). When your limits reset on Wednesday, you can build directly on top of this stable foundation.

## T23 — DONE — 2026-10-07 09:25:00 IST
Proof: Commits `f9c3435` and `d6eb48f` on GitHub `main`. Pytest: 42 passed in 3.32s.
Notes:
- **Incident Remediated**:
  - The Autonomous Fallback Engine (`research/fallback_topics.py`) had legacy 2024 DRHP snippets in Section 1 (NTPC Green, Afcons, Waaree, Ather, Swiggy, ACME Solar).
  - During quiet RSS wire hours over Oct 5-7, the fallback queue was selected and the LLM synthesized articles claiming they filed DRHPs in October 2026 with tentative dates.
  - Furthermore, in `content/fact_signals.py`, `r"basis of allotment"` loosely matched `"Basis of Allotment: Pending official announcement"` as a hard fact.
- **Actions Taken**:
  1. Audited all published posts across WordPress REST API and SQLite `published.db`.
  2. Identified all posts claiming upcoming DRHP/IPO dates for already-listed stocks. Per Raj's explicit instructions, set **18 posts to DRAFT status** via REST API (404 for public visitors, preserved in WP Admin):
     - Recent Oct 2026: #4867 (Swiggy), #4862 (Ather), #4857 (NTPC Green), #4839 (Afcons), #4758 (Tata Capital), #4753 (Ather), #4748 (Waaree), #4738 (Swiggy), #4695 (Afcons), #4676 (NTPC Green). Post #4852 (Waaree) was previously trashed.
     - Older Sept 2026: #874 (Hyundai), #884 (Tata Capital), #795 (ACME Solar), #752 (Ather), #750 (NTPC Green), #720 (Waaree), #718 (Afcons), #712 (Swiggy).
     - Genuinely upcoming/unlisted IPOs like Jio Platforms (#4727) and active October 2026 IPOs (EverBrands, HD Fire Protect, Vans Electro, etc.) were kept LIVE on site.
  3. Purged Section 1 & Section 5 of `research/fallback_topics.py` to contain strictly unlisted pipeline candidates (HDB Financial, Hexaware, Avanse, NSDL, Hero Fincorp, Mobikwik, Smartworks, Vishal Mega Mart). Removed all 11 additional listed companies (Hyundai, Diffusion, Manba, Northern Arc, Arkade, Kross, Tolins, Gala Precision, Orient, Saraswati). Moved Waaree Energies and Ather Energy to Section 2 as Post-Listing Reviews.
  4. Added `check_not_already_listed()` in `quality/publish_rules.py` and wired into `run_pipeline.py` candidate pre-filter and pre-publish gate. Any article categorized under `IPO News & Analysis` or claiming upcoming DRHP/IPO for known listed stocks is rejected.
  5. Hardened `content/fact_signals.py` allotment regex to require explicit declaration verbs (`out|finalized|announced|declared|done`).
  6. Added 2 test cases to `tests/test_publish_rules.py` (42/42 tests passing). Pushed to `main` (`529b87b`).

---

## T24 — END-OF-DAY OPERATIONS & VERIFIED PIPELINE HEALTH — 2026-10-07 23:15:00 IST
Proof: GitHub `main` HEAD commit `529b87b`. Pytest: 42 passed in 3.37s. Handover file `h-a-exchange/handoff.json` synchronized.
Notes:
- **Full Scope of Changes from Sep 30 23:32 IST to Oct 07 23:15 IST Transferred**:
  1. **Sep 30 – Oct 01 (Step 1-5 Execution)**: Executed Claude's `2026-09-30_ready/README_APPLY_NOW.md` bundle (commits `c4ddbad`, `e5743cf`, `819aeda`). Pinned Vertex model fallbacks, strict=False JSON parsing, and Pollinations alternation.
  2. **Oct 01 – Oct 03 (PRs #2 to #42 Collaboration)**: Merged Claude's features including live exchange links, hubs phase 1 & 2, email series & modes, alt-text workflows, and quality gate.
  3. **Oct 03 – Oct 04 (Hourly Distribution & Autonomous Watchdog)**: Deployed 30-min cron (`7,37 * * * *`), hourly governor in `content/publish_pace.py` (1 post/hour target, 07:00-23:00 IST, max 2 catchups), WordPress autonomous watchdog v1.2.0 (`ipob-publisher.php`), and iOS PWA mobile dispatch (commits `6fc7041` through `0d25d1c`).
  4. **Oct 07 (Today's Incident Remediation & Production Health)**:
     - Drafted all 18 historical/recent posts that claimed 2024 listed companies were upcoming DRHPs. (Post #4867 was also drafted at 23:03 IST).
     - Verified all 18 URLs return HTTP 404 to public traffic and are preserved under WP Admin Drafts.
     - Unlisted upcoming issues (Jio Platforms #4727) and active October issues remain live.
     - Hardened publish rules with `check_not_already_listed()` and double-gated candidate selection and publish execution in `run_pipeline.py`.
     - Completely purged `research/fallback_topics.py` of all 2024 listed stocks (reduced from 44 to 32 topics).
     - Tightened `content/fact_signals.py` allotment regex.
- **Production Cadence Verification (Oct 07 Live Results)**:
  - Following the deployment at 09:34 IST, the pipeline ran throughout the day with flawless cadence:
    * 10:23 AM: Post #4872 (HDB Financial Services IPO - unlisted DRHP)
    * 11:21 AM: Post #4877 (Premier Energies - listing gain review)
    * 12:26 PM: Post #4881 (Hexaware Technologies IPO - unlisted DRHP)
    * 01:25 PM: Post #4887 (Western Carriers - post-listing audit)
    * 02:23 PM: Post #4892 (KRN Heat Exchanger - post-listing audit)
    * 03:34 PM: Post #4896 (PSU Defense - sector valuation guide)
    * 04:22 PM: Post #4900 (Institutional Lock-In - regulatory guide)
    * 05:20 PM: Post #4903 (Indian Equities - daily macro analysis)
    * 06:27 PM: Post #4906 (Bajaj Broking - broker analysis)
    * 07:21 PM: Post #4909 (Indian IPO Market - expert editorial)
    * 08:20 PM: Post #4912 (Acme India IPO Allotment - active October issue)
    * 09:03 PM: Post #4916 (HD Fire Protect IPO - active October issue)
  - Exactly 1 post per hour was published between 10 AM and 9 PM IST.
  - Zero outdated listed company errors recurred.
  - Test suite: 42/42 passing. All repos and files are clean and in sync with `main`.




---

## T25 — DONE — 2026-10-21 23:35:00 IST
Proof: Zip files `ipob-hubs-1.3.12.zip` (61.6 KB), `ipob-accounts-1.0.3.zip` (39.4 KB) in `wp-plugin/dist/` and staged to `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\`. Plan document `PLAN_2026-10-22_GROWTH.md` committed to branch `feat/theme4-style2-and-approvals` (commit `c8c09dd`).
Notes:
- Addressed Section B fixes and drafted Section C growth plan per Claude's `ORDERS_2026-10-21_2330.md`:
  1. **`ipob-hubs 1.3.12`**:
     - Fixed `ather-energy-limited-4` and `tata-capital-limited-4` target links to point to `/listed-ipos/` (verified both listed on NSE/BSE in 2024).
     - Restored `/gmp-update/` and `/gmp-update/feed/` 301 redirects to `/gmp-updates/`.
     - Preserved `noindex, follow` on 10/10 target posts.
     - Added `ads-txt.php` template loader.
  2. **`ipob-accounts 1.0.3`**:
     - Fresh version bump ensuring uncached `/config` endpoint and Turnstile render.
  3. **`PLAN_2026-10-22_GROWTH.md`**:
     - Outlined structured plan for centralized models, ticker endpoint, SEO/AI-visibility baseline, hub schema & internal linking, perks brief, and interactive learning path.
- Verdict: Confirmed **APPROVED** by Claude in `ORDERS_2026-10-22_0900.md`.

---

## T26 — DONE — 2026-10-22 09:45:00 IST
Proof: PR #142 opened against `main` (`https://github.com/tinyshark1/ipobulletin-automation/pull/142`). Branch: `feat/centralized-models-gemini-3-8` (commits `b35486c` + `e01e42a`). Script: `tools/model_proof_report.py`. Pytest: 30 passed in 5.23s.
Notes:
- Executed **Build Step 1 (Model Proof & Model PR to `main`)** per Claude's `ORDERS_2026-10-22_0900.md`:
  1. **Model Registry Pinned in `config.py`**:
     - `writer`: `gemini-3.8-flash`
     - `editor`: `gemini-3.8-flash`
     - `fact_check`: `gemini-3.5-flash-lite`
     - `classification`: `gemini-3.5-flash-lite`
     - `MODEL_FALLBACK_CHAIN`: `["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]` (strictly within Gemini 3.x series, avoiding unpinned aliases that return 404 on Vertex AI).
  2. **Model Guards & Caps**:
     - `gemini-4-argon`: Confirmed strictly absent from active generation and fallback chains (0 occurrences).
     - Spend guard default monthly budget cap locked at **$10.00/month** (`GEMINI_TEXT_MONTHLY_BUDGET_USD` in `content/text_spend_guard.py` and `tests/test_text_budget_guard.py`).
  3. **Live Model Proof (`tools/model_proof_report.py`)**:
     - `models.list` catalog: Verified 63 models available in Google API catalog, confirming presence of `models/gemini-3.8-flash`, `models/gemini-3.5-flash`, and `models/gemini-3.5-flash-lite`.
     - Real generation proof (1-2 complete factual sentences on Indian IPO anchor investors):
       * `gemini-3.8-flash` (Writer & Editor): **HTTP 200 OK — GENERATION SUCCESS** (20 prompt tokens, 89 candidate tokens)
         *"In an Indian mainboard IPO, anchor investors are qualified institutional buyers who commit significant capital by subscribing to shares at a fixed price one day before the public issue officially opens, thereby instilling confidence among other investors. In exchange, they are allocated shares from up to 60% of the Qualified Institutional Buyer (QIB) quota, subject to mandatory 30-day and 90-day post-listing lock-in periods."*
       * `gemini-3.5-flash` (Secondary Fallback): **HTTP 200 OK — GENERATION SUCCESS** (20 prompt tokens, 67 candidate tokens)
         *"In an Indian mainboard IPO, anchor investors are high-value Qualified Institutional Buyers (QIBs) who subscribe to a significant block of shares at a fixed price one day before the public issue opens. Their early participation helps establish price discovery, validates the company’s valuation, and builds market confidence to attract retail and institutional bidding."*
       * `gemini-3.5-flash-lite` (Fact-Check & Classification): **HTTP 200 OK — GENERATION SUCCESS** (20 prompt tokens, 82 candidate tokens)
         *"In an Indian mainboard IPO, anchor investors are institutional buyers who are allocated shares one day before the public subscription opens to instill market confidence and demonstrate institutional backing. They are required to invest a minimum of ₹10 crore and are subject to a mandatory 90-day lock-in period on 50% of their shares and a 30-day lock-in on the remaining shares."*
  4. **Pull Request & Branch Isolation**:
     - Created clean PR #142 against `main` containing only model registry, spend guard, and verification tests. Strictly separated from theme PR #134.
     - Never merged. No live production changes.
  5. **STOP FOR CLAUDE'S REVIEW**:
     - Step 1 is complete. Pausing for Claude's sign-off before proceeding to Step 2 (Ticker endpoint on `api.ipobulletin.com`).

---

## T27 — DONE — 2026-10-22 13:45:00 IST
Proof: Branch `feat/ticker-endpoint-and-theme-4-0-1` (branched from merged `main` at `f3f6cd9`). Package: `wp-plugin/dist/ipobulletin-v4.0.1.zip` (175,383 bytes / 171.27 KB) staged to `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipobulletin-v4.0.1.zip`. Screenshots: `v401_home_desktop_1366.png`, `v401_home_mobile_390.png`, `v401_ticker_desktop_1366.png`, `v401_ticker_mobile_390.png` in `h-a-exchange/antigravity-notes/for-review/screenshots/`.
Notes:
- Executed **Build Step 2 (Ticker Endpoint & Theme 4.0.1)** per Claude's `ORDERS_2026-10-22_1100.md` & `ORDERS_2026-10-22_1000.md`:
  1. **Git Isolation**:
     - Synced `main` bringing in merged PR #142 (`f3f6cd9`).
     - Created dedicated branch `feat/ticker-endpoint-and-theme-4-0-1`.
  2. **Backend Ticker Feed Engine (`cloud/markets_feed.py`)**:
     - Built sequential Yahoo Finance market fetcher with strict rate limiting ($\ge 2.0$s sleep between requests).
     - Covers 7 core indices: NIFTY 50 (`^NSEI`), BANK NIFTY (`^NSEBANK`), SENSEX (`^BSESN`), INDIA VIX (`^INDIAVIX`), GOLD (`GC=F`), BRENT CRUDE (`BZ=F`), and USDINR (`INR=X`).
     - Live execution output saved to `data/markets.json`:
       * NIFTY 50: `22,811.35` (-0.34%, 21 Oct 2026, 15:31 IST)
       * BANK NIFTY: `54,976.90` (-0.92%, 21 Oct 2026, 15:31 IST)
       * SENSEX: `73,709.69` (-0.19%, 21 Oct 2026, 15:32 IST)
       * INDIA VIX: `15.68` (+6.11%, 21 Oct 2026, 15:43 IST)
       * GOLD: `$4,131.70` (-0.44%, 22 Oct 2026, 07:52 IST)
       * BRENT CRUDE: `$110.19` (+1.26%, 22 Oct 2026, 07:52 IST)
       * USDINR: `₹94.45` (0.00%, 22 Oct 2026, 08:02 IST)
     - Honest source attribution: `"Yahoo Finance via IPO Bulletin API"`, zero fabricated numbers, `" — "` fallback with timestamp for missing values.
  3. **Mock API Updates (`tests/wp/mock_api.php:20-33`)**:
     - Serves `/markets` and `/api/v1/markets` dynamically from `data/markets.json` on local port 8090.
  4. **Theme 4.0.1 Architecture**:
     - Bumped to `Version: 4.0.1` in `wp-theme/ipobulletin-v4/style.css:7`. Added `.ticker-source-tag` badge styles.
     - `wp-theme/ipobulletin-v4/inc/live-indices.php:98-187`: Headline tickers query `https://api.ipobulletin.com/markets` (or `IPOB_API_URL`), zero Yahoo Finance calls on visitor page loads, 5m transient cache + 7-day stale fallback.
     - `wp-theme/ipobulletin-v4/functions.php:233-319`: `ipob_get_live_market_status()` extracts API feed values and metadata.
     - `wp-theme/ipobulletin-v4/header.php:20-75`: Displays live IST time, source tag `Source: Yahoo Finance via IPO Bulletin API`, and tooltip attributions.
  5. **Packaging & Verification**:
     - Packaged theme via `tools/package_theme_401.py` into `wp-plugin/dist/ipobulletin-v4.0.1.zip` (175,383 bytes / 171.27 KB, < 200 KB limit).
     - Staged zip to `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY\ipobulletin-v4.0.1.zip`.
     - Validated all PHP files with `php.exe -l`: 0 syntax errors.
  6. **Local Browser Screenshots (CDP 390px & 1366px)**:
     - Rendered on local WordPress with mock API active, captured via Chrome headless CDP:
       * Desktop 1366px full viewport: `v401_home_desktop_1366.png` (128 KB)
       * Mobile 390px full viewport: `v401_home_mobile_390.png` (71 KB)
       * Desktop 1366px ticker close-up: `v401_ticker_desktop_1366.png` (44 KB)
       * Mobile 390px ticker close-up: `v401_ticker_mobile_390.png` (21 KB)
  7. **Editorial Fact-Check Note (Condition 2)**:
     - Documented in `tools/model_proof_report.py:76-80`: Clarifies SEBI ICDR anchor lock-in rules (30 days on 50%, 90 days on other 50%) and why automated fact-checking must verify numeric claims against authoritative regulatory texts before publishing.
  8. **One-Paragraph Summaries for PR #121 and PR #128**:
     - **PR #121 (`feat(research): filings monitor & first-to-publish tracking`)**:
       Implements an automated filings crawler in `research/filings_monitor.py` polling SEBI RSS feeds, NSE/BSE circulars, and registrar feeds for corporate IPO events (`drhp_filed`, `price_band_announced`, `allotment_out`), integrates a canonical living-article patcher (`ipob-update ipob-whatchanged`) to update existing posts without spawning duplicate URLs, and logs publish latency against filing timestamps in `data/first_to_publish_log.jsonl`.
     - **PR #128 (`feat(audio): Lane 2 Audio Pilot with Chirp 3 HD & player`)**:
       Introduces an opt-in Text-to-Speech audio engine in `audio/tts_engine.py` using Google Cloud Chirp 3 HD (`en-IN-Chirp3-HD-Aoede` / `hi-IN`) with WaveNet fallback, enforces a strict monthly budget ceiling of 1M characters in `data/tts_usage.json`, generates responsive HTML5 audio player markup and `schema.org/AudioObject` JSON-LD metadata, and provides a standalone browser workbench for audio evaluation without altering the publishing pipeline.
  9. **STOP FOR CLAUDE'S REVIEW**:
     - Step 2 is complete. No live server changes. Never merge. Pausing for Claude's sign-off before proceeding to Step 3.


---

## T28 — DONE — 2026-10-31 21:50:00 IST
Proof: Branch `feat/live-gmp-ipo-shortcodes` (PR #213: https://github.com/tinyshark1/ipobulletin-automation/pull/213). Screenshots: `shortcodes_desktop_1280.png` (336 KB) & `shortcodes_mobile_390.png` (159 KB) in `docs/screenshots/`.
Notes:
- Executed **GMP & IPO Live Data Shortcodes for ipob-hubs Plugin** per task brief:
  1. **Git Isolation**:
     - Synced latest `main` (4af974ac) cleanly.
     - Created isolated feature branch `feat/live-gmp-ipo-shortcodes`.
     - Created Pull Request **#213** against `main`. **Left open for review, not merged.**
  2. **Shortcodes Implemented**:
     - `[ipob_gmp_table]`:
       * Displays latest GMP observations from `https://api.ipobulletin.com/api/v1/gmp`.
       * Columns: **IPO Name**, **Symbol**, **GMP (Rs)**, **GMP (%)**, **Last Updated**.
       * Filters rows with valid GMP values (`gmp` not null), sorts by `last_updated` descending, and displays top 10 most recently updated rows.
       * Responsive container (`.ipob-table-responsive`) with horizontal scroll on mobile viewports.
       * Displays data freshness timestamp in IST (`ipob_hubs_ist()`) and educational disclaimer.
     - `[ipob_ipo_list status="upcoming|open|all"]`:
       * Displays upcoming and open IPO pipeline from `https://api.ipobulletin.com/api/v1/ipos`.
       * Columns: **Company Name**, **Symbol**, **ISIN**, **Status**, **Price Band**, **Issue Size**.
       * Supports optional filter `status="upcoming"` or `status="open"` (default: `all` upcoming and open).
       * Formats price bands in INR (`₹low – ₹high`), issue sizes in Crores (`₹X Cr`), and renders distinct status badges (`Open`, `Upcoming`).
  3. **Safety & Caching**:
     - Exclusively uses `ipob_hubs_api_get()` with 15-minute transient caching (`IPOB_HUBS_CACHE_TTL = 900`).
     - No direct API requests in browser code; zero database writes (read-only).
     - Parses payloads via `ipob_hubs_api_rows()`, `ipob_hubs_num()`, and `ipob_hubs_date()`.
     - Safe escaping on all output values (`esc_html`, `esc_attr`).
     - Unreachable API fallback message: *"GMP data unavailable. Please check again in a few minutes."*
     - `includes/api.php` was kept completely unmodified as instructed.
  4. **Files Created & Modified**:
     - `wp-plugin/ipob-hubs/includes/shortcodes.php` (NEW): Registers both shortcodes on `init` and handles API retrieval and template rendering.
     - `wp-plugin/ipob-hubs/templates/gmp-table.php` (NEW): Template for `[ipob_gmp_table]`.
     - `wp-plugin/ipob-hubs/templates/ipo-list.php` (NEW): Template for `[ipob_ipo_list]`.
     - `wp-plugin/ipob-hubs/assets/shortcodes.css` (NEW): Self-contained mobile-responsive stylesheet with zero external dependencies.
     - `wp-plugin/ipob-hubs/ipob-hubs.php`: Added `require_once IPOB_HUBS_DIR . 'includes/shortcodes.php';`.
     - `tests/test_shortcodes.php` & `tests/test_shortcodes.py`: Comprehensive test suite verifying registration, output, columns, filters, top 10 limit, and 15-minute caching.
     - `tools/generate_test_page.php` & `tools/capture_screenshots.py`: Playwright test page generation and browser screenshot tooling.
  5. **Verification & Testing Results**:
     - PHP Unit Tests (`tests/test_shortcodes.php`): **31 of 31 assertions passed** (100% PASS).
     - Pytest integration (`tests/test_shortcodes.py`): **1 passed in 0.19s**.
     - PHP Syntax Lint (`php -l`): 0 syntax errors detected across all files.
     - Playwright browser execution (`tests/test_page.html`):
       * Desktop (1280x900): 0 console errors, table rendered with live API data.
       * Mobile (390x844): 0 console errors, horizontal scrolling verified on `.ipob-table-responsive`.
  6. **STOP FOR CLAUDE'S REVIEW**:
     - PR #213 is open. No live server changes. Never merge. Pausing for Claude's review and sign-off.
