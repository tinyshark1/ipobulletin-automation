# APPENDIX B: Skills and roles (full)

# Antigravity: build the IPO Bulletin skill library (and new roles)

From the owner, RB, via Claude. Save this file as `h-a-exchange/claude-notes/2026-10-10_SKILLS_AND_ROLES.md`.

## 1. New way of working (from today)

| Role | Who | Does |
|---|---|---|
| Owner | RB | Sets goals, merges PRs, uploads plugins, enters keys, approves anything risky. |
| Observer / reviewer | **Claude** (Cowork) | Watches the live site and the publishing runs, reviews PRs and diffs, checks facts, catches problems, and writes work orders. Claude does not build. |
| Builder / executor | **Antigravity** | Builds, fixes and ships everything through PRs, follows Claude's work orders and review notes, and reports daily. |

Rules for working together:

- Every PR description must include: what changed, why, how it was tested, what was verified live, and the rollback steps. Claude reviews when available. The owner merges.
- Daily report in `h-a-exchange/antigravity-notes/DAILY_<date>.md` covering posts published, slots missed with reasons, PRs, live checks, and open questions.
- Claude's review notes go in `h-a-exchange/claude-notes/REVIEW_<date>.md`. Antigravity must address every point, or explain why not.
- The DO-NOT-TOUCH list in the handoff file applies to everything here, including skills.

## 2. What a "skill" is here

A skill is a reusable instruction folder that any agent (Antigravity, Claude or Hermes) loads before doing a recurring kind of task, so the work comes out the same, correct way every time.

- **Location:** `.agent/skills/<skill-name>/SKILL.md`, the Antigravity workspace skills folder. If your Antigravity version keeps skills somewhere else (Customizations), use that, and **also** keep a copy in `skills/<skill-name>/` in the repo, so Claude and Hermes can read it.
- **Format of `SKILL.md`:**
  ```
  ---
  name: <kebab-case-name>
  description: <one sentence: WHEN to use this skill (trigger words), under 200 chars>
  ---
  # <Title>
  ## When to use
  ## Inputs needed
  ## Steps (numbered, concrete)
  ## Rules / must-not
  ## Quality checklist (pass/fail items)
  ## Examples (1 good, 1 bad, with why)
  ```
  Put supporting files (style guides, templates, word lists, scripts) next to `SKILL.md` and link them.
- **Pipeline hook:** where a skill guides automated content (the writer, fact-check, thumbnail and SEO skills), also wire its rules into the publisher. The writer's style guide becomes part of the generation prompt (`content/` prompt files). The checklists become automated checks in `quality/` where they can be tested. Add tests for each.
- One PR per skill (or a small group), using branch names like `skills/<name>`.

## 3. Skills to build, in priority order

### S1. `fintech-editorial-writer` (owner's request; highest priority)

A senior Indian markets, tech and fintech editor's voice for every article.

- **Voice:** clear, confident, neutral, explanatory. Readers are Indian retail investors, from beginner to intermediate. Write in plain English, explain jargon once (GMP, RHP, anchor book, lot size), and use Indian number formats (₹ crore, lakh).
- **Structure:**
  1. Headline: 55–65 characters, with the company name first and one concrete fact.
  2. A 2-sentence standfirst with the key fact and why it matters.
  3. "Key facts" table (only verified numbers: date, price band, issue size, lot, listing date or status, source).
  4. What happened.
  5. Business explained simply.
  6. Numbers and valuation, versus 2–3 listed peers with sourced figures.
  7. Risks (at least 3, concrete).
  8. What it means for investors (no buy or sell advice).
  9. Sources.
  10. The standard SEBI/disclaimer line.
- **Length:** 800–1,200 words. No filler, no generic FAQ.
- **Sourcing:** every IPO date or number traces to the RHP, DRHP, NSE, BSE, SEBI, a company filing or a named reputable outlet. Link the primary source. If a number can't be verified, leave it out.
- **Banned:**
  - "Investment verdict", "should you apply", "guaranteed".
  - Hype words ("skyrocket", "massive").
  - Invented quotes, people or companies.
  - "Upcoming" for any company that has already listed.
  - Past dates written as future ones.
  - Personal author names (the byline is "Team IPO Bulletin").
- **Tech and fintech depth:** for AI, SaaS, payments, broking or insurance-tech companies, explain the business model (how they make money), unit economics (take rate, ARPU, CAC/LTV where disclosed), regulation (RBI, SEBI, IRDAI) and competitive moat, in simple words.
- **Headline formulas library**, e.g. "<Company> IPO: ₹<size> Cr issue, price band ₹<x>–<y>, what to know", "<Company> lists at <x>% premium: what drove it". Fill in only verified values.
- **Supporting files:** `style_guide.md`, `banned_phrases.txt`, `article_template.md`, and 3 gold-standard example articles written from real recent IPOs.
- **Pipeline:** feed the style guide and template into the generator prompt. Add tests that reject banned phrases, check structure, and keep headline length within limits.

### S2. `ipo-fact-checker`

Run this before publishing and in the daily audit.

- Steps:
  - Check listing status against the NSE/BSE register.
  - Check every IPO date and figure against the dossier or exchange feed.
  - Check that there are no future-dated claims for past events.
  - Check that the company exists and that name spellings are correct.
  - Check that peer figures are sourced.
- Output: PASS, or a list of problems with fixes. If a claim can't be verified, remove it or hold the article as a draft.
- Include the retire flow: draft plus 301 via `tools/retire_posts.py`, dry run first, and respect the keep-list.

### S3. `seo-growth-auditor`

- **Weekly routine:**
  - Search Console: clicks, impressions, CTR, position, indexed versus not indexed, and the reasons.
  - Sitemaps: all URLs return 200, retired URLs are absent, canonicals point to themselves.
  - Schema: one Organization and one WebSite block; NewsArticle on posts; BreadcrumbList.
  - Core Web Vitals.
- **Title and meta rules:** title 50–60 characters, primary keyword first, brand at the end ("| IPO Bulletin"); meta description 140–155 characters with the fact and a benefit.
- **Internal links:** every post links 2–3 related posts plus its IPO or stock hub.
- Output: a weekly report in `reports/seo/<date>.md` with before and after numbers and the top 10 actions.

### S4. `thumbnail-art-director`

- Rule: a first-time viewer must know **who** and **what happened** at a glance.
- The composition is a concrete product, equipment or workplace scene as the hero, plus a story cue (exchange board or bell for an IPO, a chart for results, mood for a share move), plus a PIL label "COMPANY · STORY".
- For market-wide stories use a topic label ("NIFTY · OUTLOOK").
- Never use abstract scenes (glowing orbs, generic phones, generic offices for a company story). No brand logos or faces in the AI image.
- Review checklist and the regeneration command (`image-regen.yml`, by post IDs, respecting the budget).

### S5. `publishing-ops-monitor`

- Daily checks:
  - 00:50 UTC audit result.
  - 07:xx first post.
  - Cadence roughly hourly; cap.
  - The L1, L2 and L3 status table on the IPO Publisher page.
  - The watchdog.
  - Gemini quota errors (429).
- Missed-slot triage tree: no candidate, then recovery mode; held as draft, then read the reason; API error, then the backup model; GitHub down, then L2 or L3.
- Output: the daily report format.

### S6. `safe-change-pr`

- Branch, then make the change, add or update tests, run the full suite locally and in CI, and write the PR description template. Verify live after the merge, then write the rollback note.
- Embed the DO-NOT-TOUCH list.
- Windows-specific: always open files with `encoding='utf-8'`.

### S7. `wp-plugin-release`

- Bump the version in the plugin header and the changelog, then run `php -l`. Build the zip with the **correct top-level folder name** (it must match the installed plugin folder).
- Put the zip in `wp-plugin/dist/`, then write plain-language upload steps for the owner (Plugins → Add New → Upload → Replace current).
- After the owner uploads, check the version on the Plugins page and smoke-test the feature.

### S8. `traffic-analyst`

- Weekly and on drops: GA4 by channel, landing page and device; Search Console 7-day versus previous 7 days by page; the impact of retired or redirected pages; tracking health (exactly one gtag); email sends.
- Output: the 3 biggest causes, each with evidence and a fix.

### S9. `newsletter-and-social-writer`

- Morning Brief (live posts only, at most 5 items, 1 line each plus a link, a market snapshot, no advice).
- For each new post, social copy for X (≤ 270 characters), LinkedIn (3 short lines), and Telegram or WhatsApp (2 lines plus a link), with relevant hashtags (#IPO #GMP #<Company>) and no hype or advice.
- Only share live, verified posts.

### S10. `owner-guide-writer`

The owner isn't technical. Any manual step for him must be click-by-click: where to log in, what menu to open, what to type, what he should see when it worked, and what to do if it didn't. Never ask him to use a terminal.

### More skills (S11–S22)

Same format as above. Build these after S1–S10 unless marked ⚡ (build early).

- **S11 ⚡ `sebi-compliance-guard`.** Indian legal and regulatory guardrails for every page and post:
  - SEBI rules on research and investment advice: no buy, sell or hold calls, no target prices, a disclaimer on every post.
  - IT Rules 2026 labelling of AI-generated content.
  - DPDP Act privacy for subscriber data.
  - Copyright: images and logos only from licensed sources, quotes under 2 lines with attribution.
  - The grievance officer and corrections policy.

  Output: PASS or a list of fixes. Run it inside the publish gate.
- **S12 ⚡ `gmp-data-curator`.** How GMP (grey market premium) data is sourced, checked and shown:
  - At least 2 sources, flag outliers, show a "last updated" time.
  - Label the data "unofficial", and never present it as a prediction.
  - When data is stale or missing, say so and show no number.
  - Fill the empty GMP tab safely.
- **S13 `ipo-data-steward`.** Keep upcoming, open and listed IPO data correct: cross-check NSE, BSE, the exchange feeds and api.ipobulletin.com. Fix wrong dates or sizes, mark issues closed or listed on time, and keep the homepage tabs accurate.
- **S14 ⚡ `ipo-hub-builder`.** Build and maintain one evergreen hub page per IPO and per listed stock (`/ipo/<slug>/`, `/stock/<symbol>/`). Each hub has a timeline (DRHP → RHP → open → allotment → listing → results), key facts, all related posts, and an FAQ from real questions. Hubs are what Google ranks long-term.
- **S15 ⚡ `content-refresh-updater`.** Update old posts when the story moves on, e.g. an "upcoming" post after listing, with allotment status or listing gain. Add an "Updated <date>: …" note at the top, and refresh the title and meta if needed. Don't publish a duplicate new post when an update is the right thing; link the latest post from the hub.
- **S16 `evergreen-guide-writer`.** An IPO education library: how to apply via UPI, what GMP is, anchor investors, lot size, SME vs mainboard, allotment odds, taxation of listing gains. One deep guide each, updated yearly. These bring steady search traffic and build trust.
- **S17 `incident-response`.** A playbook for the site being down, a wrong post going live, a plugin breaking the site, publishing stopping, or a leaked key:
  - who to alert;
  - first 10-minute actions (draft the post, deactivate the plugin via a safe route, pause the workflow);
  - rollback steps;
  - a post-mortem note in `h-a-exchange/`.
- **S18 `security-auditor`.** A weekly read-only check:
  - Exposed REST endpoints (subscribers, users) return 401 or 404.
  - Security headers are set, and xmlrpc is off.
  - No secrets in the repo (scan the git history).
  - Plugins are current, and admin users are known.

  Output: a report only. The owner fixes anything that needs a login.
- **S19 `site-speed-optimizer`.** Core Web Vitals:
  - LiteSpeed cache settings proposals.
  - WebP thumbnails, lazy loading, deferring heavy JS.
  - Checking homepage size.
  - Measuring with PageSpeed Insights before and after.
- **S20 `google-news-discover-optimizer`.** Google News and Discover readiness:
  - large 1200 px+ images with the `max-image-preview:large` setting;
  - an accurate, non-clickbait headline;
  - NewsArticle schema with the publisher logo and dates;
  - a transparent about page and policies;
  - the Publisher Center checklist for the owner.
- **S21 `visual-qa-tester`.** After every site change, take Playwright screenshots (desktop and mobile, light and dark) of the homepage, one post, one hub, the IPO tabs and the subscribe form. Compare them with the last good screenshots and attach them to the PR. This catches layout breaks before readers see them.
- **S22 `api-cost-guard`.** Track spend on Gemini, Vertex and images per day and month against the budgets. Warn at 70% and 90%, switch to cheaper models or skip images before the budget runs out, and alert the owner about free-tier quota errors.

Optional, for growth later (owner decides): **S23 `hindi-edition-writer`** for a Hindi version of key posts, reaching a much larger audience. **S24 `competitor-gap-analyst`**, a weekly comparison of the IPO topics covered by the major Indian IPO sites against ours, listing the topics we miss. **S25 `adsense-readiness`**, a policy and content checklist before applying for ads.

## 4. Definition of done for each skill

- `SKILL.md` follows the format above, with a precise description and trigger words.
- Supporting files are present. Examples are real and accurate.
- If it's wired into the pipeline, there are tests and CI passes.
- It has been used once on a real task, and the result is attached to the PR. For example: S1 writes one article as a draft for review, and S4 regenerates one thumbnail.
- The PR has been reviewed by Claude when available, and merged by the owner.

## 5. Order of work

Finish the P0 and P1 items in the handoff file first: SEO, the views investigation, publishing reliability and the thumbnail fix. Build **S1, S2 and S4** alongside them, because they directly fix quality. Then build S3, S5 and S6, and after that S7–S10.
