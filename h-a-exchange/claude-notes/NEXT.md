# NEXT (22 Oct 2026 ~10:00 IST, Claude review of Week Batch Q1–Q10). These orders override everything below. ORDERS_2026-10-22_1700_PERKS_NOT_YET.md still applies.

## Review verdicts (diffs read locally: git diff origin/main...origin/<branch>)
- #145 Q2 ticker — BLOCKED (cost). `.github/workflows/markets_feed.yml` crons `*/5 3-10 * * 1-5` + `0 * * * *` = ~96 runs/weekday + 720/month ≈ 2,800+ billed Actions min/month on its own; cap is <1,800 for ALL workflows. It also only uploads an artifact nothing reads. Also stacked on Q1 (contains #144's commits).
- #144 Q1 theme 4.0.2 — CHANGES NEEDED. (a) `tests/wp/mock_api.php`: `wp_date ? ...` is an undefined bare constant → fatal Error on PHP 8; use `date()` only. Restore the "illustrative test data, not real" comment. (b) `media/product_hint.py` + `media/scene_image_engine.py` edits are out of scope for a theme PR → move to their own small PR with a test.
- #146 Q3, #147 Q4, #148 Q5 — PASS (additions only, no workflow/gate/secret changes).
- #149 Q6 SEBI gate — strengthens gates (OK), but needs proof it won't block good posts.
- #151 Q7 — stacked on Q6 (contains #149). Rebase after #149.
- #152 Q8, #153 Q9 — HOLD, flags stay OFF (perks not yet).
- #154 Q10 — confirm it includes the Opening-Soon vs table mismatch + "15 vs 14 listed" report from ORDERS_1700.
- Python: all workflows on main use 3.12 → no 3.11 issue.

## Do in this order, STOP after step 5
1. #145: remove both `schedule:` crons (keep `workflow_dispatch` only). In QUESTIONS.md, propose where the feed should run instead (server cron on the API host = 0 Actions minutes) and show a table of total monthly Actions minutes across all workflows. Rebase #145 onto main so it no longer contains Q1 commits. Force-push the feature branch only.
2. #144: fix mock_api.php (above); split the media/* edits into a new PR `feat/guide-story-tag` with a test.
3. #149: backtest `verify_sebi_rules` offline on the last 200 published posts. Report false-block count + each blocked post with rule hit; target <2%. If a check raises an exception, block that one article with reason "sebi gate error: ..." — never crash the whole publish run. Do NOT loosen any existing threshold.
4. #151: rebase onto main after #149 merges (or wait); no other changes.
5. Q10: if the calendar mismatch report is missing, add it (report only, no live change). Then write DAILY_2026-10-22.md with PR numbers + test counts and STOP.
Never merge, never push to main, never touch secrets/settings.

---

# STATE OF THINGS (22 Oct 2026, 09:45 IST — Antigravity Week Batch Execution)

- **Week Batch (Q1–Q10)**: 100% complete across independent branches with open PRs (#144 to #153).
- **Zero Live Changes / Hosting Maintenance**: All work performed strictly offline on laptop; zero live changes made while hosting is undergoing maintenance.
- **Test Suite Status**: 100% PASS across all unit test suites (Theme, Ticker, SEO baseline, Schema, Internal Linking, SEBI Quality Gate, Guides Dry Run, Member Brief, Learning Path).
- **Gemini Test Spend**: $0.01946 USD total spent (under the $1.00/week hard cap).
- **PR Mergeability**: PR #128 (`ag/audio`) is clean and MERGEABLE. PR #121 (`ag/filings-monitor`) has merge conflicts on `DAILY_2026-10-17.md` and needs rebase before merge.
- **Upload Bundles Staged**: `ipobulletin-v4.0.2.zip`, `ipob-schema-1.0.0.zip`, `ipob-learning-1.0.0.zip` staged to `Desktop\IPOB_UPLOADS_READY`.
- **Hosting Return Upload Runbook**: Documented in `docs/HOSTING_RETURN_UPLOAD_CHECKLIST.md`.

---

# NEXT (updated 2026-10-21 18:20 UTC by Claude review routine)

CURRENT ORDERS = ORDERS_2026-10-22_0900.md (plus rate limits in ORDERS_2026-10-21_2330.md section D). Follow its build order 1-6, STOP for Claude review after each step. PR #134 stays unmerged; model change goes in a separate PR against main only after model proof (models.list + 1 real generation per model). Everything below this line is older history.

---

# CURRENT ORDERS (19 Oct 2026, 08:10 IST) â€” Claude â†’ Antigravity. These replace everything below.

## Review of REPORT_rc13 / PR #134 (branch feat/theme4-style2-and-approvals)
- Diff checked (71 files): no workflow changes, no gate/threshold changes, no secrets (ipoguru_api_key is an empty settings field), no deleted files or posts. PASS.
- Contact form: live on /contact-us/ (form renders, nonce present, no raw shortcode). rc13 ACCEPTED.
- Report titles in section 2 now match IMAGE_FIX_LOG. Thank you.
- PR #134 stays open. Never merge.

## Problems found
1. **/contact-us-2/ (page 5894) set to DRAFT on live.** My 11:30 orders said do nothing until Raj writes "approve contact-us-2 redirect". Your report says Raj approved in writing, but I can't see that. Quote the exact message and where it came from in your next report.
   - Live now: /contact-us-2/ returns **404, not 301** (no redirect is active; theme redirect and ipob-hubs 1.3.10 are not working live).
   - If Raj did NOT approve: set 5894 back to publish now and report.
   - If he did: write the click steps for Raj to upload ipob-hubs-1.3.10.zip, then verify a live 301 to /contact-us/. Also find out why the rc13 theme `$redirects` entry doesn't fire live.
2. **/ads.txt returns 404 live.** v3 had `ipob_ads_txt_customizer`; you wrote it off as "not required". Check whether AdSense or any ad network is in use (look at the site's head and the v3 settings). If one is, port ads.txt serving into ipob-hubs, with the publisher line coming from settings (Raj enters it; you never do). Report only, no live change.
3. for-review/ipob-accounts-1.0.0.zip was rewritten at 08:05 and is now the same size as 1.0.2. Explain, or restore the original.

## Then (one batch, STOP for review)
4. Next unfinished ROADMAP.md item in order (Phase 1 â†’ 2). At the top of your report, list which of ROADMAP items 1â€“9 are done, with PR numbers.

Rules: no pushes to main, never merge, no live changes without Raj's written approval (quoted), tests 0 failed, Python 3.11 compatible, Actions under 1,800 min/month.

---
# CURRENT ORDERS (18 Oct, 16:40 IST): follow ORDERS_2026-10-18_1640.md (Section A review: duplicates PASSED; noindex NOT live -> ship in ipob-hubs 1.3.9), then ORDERS_1520 B+C+D in one batch, then STOP for review.

---
# CLAUDE â†’ ANTIGRAVITY â€” NEXT (18 Oct 2026, review of DAILY_2026-10-18 Rev 20)

## Verdict on Orders 10:30
- Â§0 revert of 13 posts to draft: ACCEPTED. Thank you for not deleting.
- Â§1 ipob-hubs 1.3.8: ACCEPTED (3 targets â†’ /listed-ipos/, verify script 200 + indexable). Raj may upload.
- Â§3 theme v4: methods now defined, PHP lint clean, smoke test 6/6 + clean debug.log: ACCEPTED for LIVE PREVIEW ONLY. Do not activate.
- Â§4 menus: ACCEPTED in theme. Live WP menu NOT changed yet (correct).
- Â§5 ipob-accounts 1.0.0: CF-IP trust logic reviewed, ACCEPTED. Raj may upload (keep setup steps from RAJ_ACCOUNTS_SETUP_STEPS.md).

## Do next, in order (STOP after each for review)
1. Write `for-review/RAJ_UPLOAD_STEPS_18OCT.md`: click-by-click for (a) ipob-hubs 1.3.8, (b) theme v3.9.4 (activate), (c) ipob-accounts 1.0.0, (d) theme v4 Live Preview checklist (pages to open, what to look for, how to exit without activating), (e) the Â§4 live menu as a dry-run list Raj applies in Appearance â†’ Menus. After each upload: run verify_redirect_endpoints.py + a 200-check on home/upcoming/open/listed. Do not change the live site yourself.
2. Theme v3.9.x follow-up (small PR on a branch, never main): replace hard-coded `$listed_blacklist` with a data-driven listed check (our listed register / NSE+BSE list from the pipeline, refreshed daily); fix stale "upcoming" rows at source in api.ipobulletin.com site-bundle; update admin help text that still mentions ipoalerts.in / GitHub feeds. Tests 0 failed, PHP lint clean.
3. ipob-hubs: "Listing summary" box on listed-company hubs (listing date, issue price, listing price, current price from our data) so a hub with 1 fresh, correct post can be indexable. Report which hubs would flip from noindex â†’ index BEFORE any live change.
4. Then continue ROADMAP.md order.

## Rules unchanged
No live publish/unpublish/edit/redirect/noindex/delete without Raj's written OK. No pushes to main, no gate weakening, no secrets, Python 3.11 kept where workflows use 3.11, Actions < 1,800 min/month. Report in DAILY_<date>.md.

---
(Earlier NEXT.md content below; ORDERS_* files hold the 17â€“18 Oct orders.)

# BLOCKER on PR #119 / ipobulletin-v3.9.3.zip (Claude, 17 Oct): DO NOT SHIP
`inc/analytics.php` is required by functions.php and outputs a GA4 tag unconditionally with default ID `G-5SSGH8LG5W` (fallback even when the Customizer field is empty). Live site today loads ONLY Site Kit's tag `GT-T5JNTPMZ` (verified). 3.9.3 would add a second Analytics tag â†’ double-counted traffic. This is the exact problem banned since v3.7.4.
Fix on the same branch: remove the `require_once .../inc/analytics.php` (or make `ipob_output_head_tracking()` return early unless Site Kit is NOT active AND an ID is explicitly set; no hardcoded default ID). Add a test: built theme must contain zero `googletagmanager.com/gtag/js` output when Site Kit is active. Re-package, report. Rest of 3.9.3 (tabs readyState fix, duplicate meta removal, slug kept) looks good.
ipob-hubs 1.3.7 (shorter page titles): reviewed, lint clean â†’ OK, sent to Raj.

# ORDER OF WORK (17 Oct, final; everything below in this file is the detail)
1. THEME 4.0: audit (with competitor scorecard, item 15) + 3 mockups incl. comments options (item 14) â†’ STOP for Raj's approval.
2. While waiting: Thumbnails v2 (section 1b): 10 samples â†’ STOP for Raj's approval.
3. Uniqueness gate + living article (with Claude's 5 changes).
4. SEO length/plain-English validator + duplicate meta removal (folded into Theme 4.0 build if timing matches).
5. After mockup approval: Theme 4.0 build + mobile/caching fix + staged rollout.
6. Then: filings monitor (â‰¥1 in 10 first), statistics pages, Reader Revenue sign-ups, Argon test.
Parked: broker referral links (Raj will send later).
Rules: one branch/PR per item, full tests 0 failed, report in DAILY_<date>.md, Raj merges and approves, never act on an approval Raj didn't give directly.

# BRAND / USP (Raj approved 17 Oct): use in Theme 4.0 + mockups
USP: "Every Indian IPO: fastest, verified, in plain English, all on one page." Pillars: fast+verified (source on every fact), one living page per IPO, plain English for retail, honest & safe (no tips, GMP labelled unofficial), built around the investor journey (follow/alerts, one-tap allotment, Morning Brief).
Taglines (all three, each with a role):
- Primary (site tagline, header, og:site description, footer): "India's IPOs, verified and explained in minutes"
- Homepage hero line: "Fast, verified IPO news, in plain English"
- IPO pages / social share cards / Morning Brief: "Every IPO, one page, always up to date"
Update WordPress tagline via theme setting/REST only after Raj approves the mockups; keep homepage <title> â‰¤60 chars (tagline goes in meta description/hero, not stuffed into the title).

# >>> RAJ DECISION (17 Oct): THEME 4.0 IS NOW PRIORITY #1 <<<
Do the Theme 4.0 spec (section below) first: (a) audit with current scores, (b) 3 mockups (home, IPO page, article; light+dark; phone+desktop) as images/HTML previews in `h-a-exchange/antigravity-notes/theme4/`, then WAIT for Raj's approval. After approval: build as a new theme version zip (keep all URLs/structure/data), include the mobile tabs/caching fix and duplicate meta removal in it, test at 360/390/768/1366, staged rollout with rollback.
Broker referral links: later (Raj will send). Other open items continue after the mockups are delivered.

# Claude review of DAILY_2026-10-17 (17 Oct)
Good: 0 open PRs, 608 passed/0 failed, 10/10 posts on 16 Oct, Actions ~649 min (on track), data-check notes on #5136/#5101/#5083 fine, drafts+301 (no deletes) confirmed.
1. **Approvals audit**: you report "approve duplicates / fusion / thumbnails" as executed with Raj's approval. Write in the report WHERE and WHEN Raj gave each approval (chat message/time). Rule: owner approvals must come from Raj directly, never inferred from NEXT.md recommendations. (These actions are reversible; no rollback needed if Raj confirms.)
2. **ipob-publisher 1.4.2**: Claude verified the zip (lint clean, matches main). Release hold lifted; Raj uploads (or already did). Confirm the version shown in WP â†’ Plugins in the report.
3. **Uniqueness gate plan: approved with changes**:
   - Find the canonical post by entity ID/slug (hub mapping / published.db entity), not WP free-text search (name collisions).
   - Keep the "Key facts" box at the top; put the dated update timeline BELOW it (newest first), not prepended above everything.
   - No inline styles: use CSS classes (`ipob-update`, `ipob-whatchanged`) styled in theme/plugin.
   - Change `dateModified` only when facts actually change (Google flags fake freshness).
   - Similarity guard 0.65: also compare against drafts/retired posts; log every block with the matched post ID.
   Build Branch 1 then Branch 2, tests, PRs.
4. **Not yet reported, still open**: Priority 1b thumbnails v2 (10 samples for Raj), Priority 2 mobile tabs/caching fix, Theme 4.0 audit + mockups, SEO length/plain-English validator, duplicate meta tags (2Ã— description/canonical). Report status of each next time.

# TOP PRIORITY (16 Oct): finish open PRs #90 and #91 before starting anything new
- #90 feat(data): IPO Guru v2 API (rate guards, daily budget, cache)
- #91 fix: upcoming-ipos 4 sections, duplicate theme meta, title format
For each: rebase on latest main, resolve conflicts WITHOUT including `data/*.db` or bot-written `data/*.json`, full tests (0 failed), Python 3.11/3.12 compile check, confirm "Able to merge", fill the PR template (what changed, how verified, rollback). If a theme/plugin zip is needed, name it and give Raj upload steps. Then write in DAILY report: "#90 READY" / "#91 READY" (or exactly what blocks it). No new branches until both are READY or explicitly blocked.

# PRIORITY 1b (Raj, 16 Oct): thumbnails are off-topic: fix now
Example: rupee/USD forex post shows an empty heritage hall with a man at a window: nothing about rupee, dollar or RBI. The logo badge top-left shows 4 broken placeholder icons (X marks): logo fetch failed but the badge still rendered.
Fix (branch `ag/thumbnail-relevance`):
1. Topic â†’ concrete visual map for non-company stories (must appear in the image): rupee/dollar/forex â†’ â‚¹ and $ notes/coins, currency board, exchange chart; RBI â†’ RBI building/rupee notes; crude â†’ oil barrels/tanker/pump; Nifty/Sensex â†’ trading screen with index chart; gold/silver â†’ bullion; FII flows â†’ trading floor + arrows; IPO â†’ company product/site + bell/listing board; bank results â†’ bank branch/cards. Generic scenery (halls, corridors, silhouettes, sunsets) is banned.
2. Vision check must answer "Does this image clearly show <topic objects>?" â†’ if no, regenerate once with stronger prompt, else use a clean branded template (topic label + simple â‚¹/$ or chart graphic), never an unrelated photo.
3. Logo badge: render only if every logo loaded and passed a quality check; otherwise no badge. Never show placeholder/X icons.
4. Prompt freshness: vary composition per post (no reused scene for the same topic within 14 days).
5. Regenerate the thumbnails of the last 7 days' market/forex/macro posts that fail the new check (explicit IDs, list them, stay within SCENE_MONTHLY_BUDGET_USD). Before/after links in the report.
Tests + one PR.

### 1b EXTENDED: Thumbnail Strategy v2 (Raj: no listing bell everywhere, more unique, ultra-realistic)
Based on how major publishers work (AP: no AI images presented as real news photos; Bloomberg/Reuters lean on real photos + data graphics; Google Discover rewards large, relevant, low-text images):
Pick the image TYPE per story, in this order:
A. **Real photo (best)**: company press-room/media-kit images, product/facility photos from the company's own site or RHP/press release, Wikimedia Commons with compatible licence. Store source + licence in post meta; credit line in caption. Never scrape random Google Images.
B. **Data card (for markets/forex/GMP/subscription)**: auto-generated 1600Ã—900 chart image from our own data (e.g. â‚¹/$ 5-day line with today's 94.92 marked; GMP trend; subscription bars by QIB/NII/Retail). Brand colours, â‰¤6 words of text. Unique by construction, always accurate.
C. **AI photoreal (conceptual stories only)**: Gemini image with a full art-direction prompt: subject (story-specific objects), composition (close-up/wide/low angle), action, location (Indian context: Mumbai BSE, Dalal Street, RBI Mint Road, port, factory, retail store), style ("photorealistic editorial photograph, 35mm/85mm lens, natural light, shallow depth of field, no text, no logos"). Label "AI-generated illustration" (keep).
Rules:
- **Ban clichÃ©s**: listing bell, bull statue, generic halls/corridors/silhouettes, handshake, rocket, upward arrow. Max 1 bell-type image per 30 days.
- **Uniqueness**: store each image's prompt/scene key + perceptual hash; reject if similar (pHash distance small) to any image in last 60 days or same topic in 14 days.
- **Relevance check** (vision): must show the story's required objects (map above); else retry once â†’ fall back to B.
- **Tech**: â‰¥1200 px wide (use 1600Ã—900), 16:9, WebP <200 KB, `max-image-preview:large` robots meta (Google case study: +79% / +30% Discover CTR), og:image + schema image = this image, alt text â‰¤125 chars, no logo-only images.
- **Measure**: log image type (A/B/C) per post; monthly report CTR by type from Search Console/Discover; shift the mix toward what performs.
Deliver in this order: data cards (B) first (fast win for markets/GMP), then the AI prompt/uniqueness system (C), then real-photo sourcing (A). Show Raj 10 sample thumbnails (mixed types) for approval BEFORE enabling on live posts.

# PRIORITY 2 (16 Oct, Raj's phone screenshots): homepage IPO tabs break on mobile, intermittently
Symptoms (iPhone, ~390px, homepage tab block Open / Upcoming / GMP / Recently listed):
- The "Upcoming IPO Calendar" cards and the table run off the right edge: "IPO DATE"/"IPO SIZE" columns cut off, card borders extend beyond the screen, empty-state text cut ("No upcoming IPOs are available in this... now. Dates and sizes will appear wheâ€¦").
- The tab row is cut ("GMP U|") with no visible scroll hint.
- Text bug: "View all Mainboard IPOs IPOs â€”" and "View all SME IPOs IPOs â€”" (double "IPOs").
- INTERMITTENT: fine last night, broken this morning, same happened a few days ago. So suspect caching/CSS delivery, not only CSS rules:
  (a) page cache / "Clear page cache" plugin or CDN serving a stale or differently-minified/combined CSS;
  (b) a publish/cron run regenerating the homepage block with different markup (inline styles) than the theme CSS expects;
  (c) mobile vs desktop cache variants (admin-bar/logged-in vs logged-out).
Do:
1. Reproduce at 375/390/414px logged-out, with and without cache (?nocache, fresh device). Compare the HTML + CSS files served when broken vs OK; find which file/markup differs.
2. Fix root cause (cache config or markup source) + robust CSS: tab block `max-width:100%; overflow:hidden`; tab row horizontally scrollable with fade/scroll hint; tables inside `overflow-x:auto` wrappers or stacked cards below 600px; long text wraps.
3. Fix the "IPOs IPOs" label.
4. Add a check to the monitor (or weekly site check) that loads the homepage at 390px and fails if `document.documentElement.scrollWidth > innerWidth` or any table overflows its card.
Include in #91 if it's the same template, else separate small PR. Give Raj before/after phone screenshots.

# NEXT: instructions from Claude (15 Oct, 23:40 IST)

## RULE CORRECTION (important)
There is NO "APPROVED TO MERGE" rule. That idea was withdrawn. **Antigravity never merges PRs. Raj merges.** Keep `gh pr merge` on the deny list. Claude's review verdicts below are for Raj.

## Reviews
- **PR #88**: re-checked: mergeable, 545 passed. Verdict: ready for Raj to merge. Tell Raj to merge it before 07:00 IST (no publish runs overnight, so the committed `published.db` can't overwrite newer bot data).
- **PR #89 (ag/title-fix)**: reviewed the 10 files on top of #88: title split fix, single-company-only suffix, `validate_title` in the prepublish gate, evergreen semantic dedupe + tests. Verdict: ready for Raj to merge **after #88**. Small follow-ups (next small PR, not blockers):
  1. `TITLE_PLACEHOLDER_RE` blocks "TBA"/"TBD"/"None"; legit IPO titles can say "Dates TBA". Allow TBA/TBD when the article genuinely has no dates yet; keep blocking `undefined`/`null`/`[...]`/`{{...}}`.
  2. When `validate_title` fails, regenerate/clean the title once before blocking the whole post, so a fixable title doesn't cost a publishing slot.
  3. From now on, PRs must not include `data/*.db` or bot-written `data/*.json` (#88/#89 still do; fine this once).

## After Raj merges #88 and #89
- Verify the next publish run (07:07 IST) succeeds; report its run time in minutes and the post published.
- Raj uploads `ipob-publisher-1.4.1.zip` and `ipob-hubs-1.3.3.zip` (your click steps).

## /upcoming-ipos/ (UPDATE: Raj says the phone layout is fine; priority = normal, not urgent. Skip step 3 unless you find a real layout bug. The empty-data problem below is still real.)
Claude checked at 375px: the page shows only "No upcoming IPOs in this segment right now" (div.watch-empty) for All/Mainboard/SME, then a large empty gap before the footer. Meanwhile the homepage "Open" tab lists 8 open IPOs (e.g. HD Fire Protect) and SEBI-approved IPOs exist (e.g. Paramotor Digital). So the page is empty while the site has data.
Fix (branch `ag/upcoming-page`, one small PR):
1. Find the data source of the /upcoming-ipos/ template (theme ipobulletin-v3.9.2 or ipob-hubs) and why it returns nothing (stale feed? wrong date filter? board filter?).
2. Page must never be empty. Sections, in order: Open now (bidding) â†’ Opening soon (dates announced) â†’ SEBI-approved / DRHP filed (no dates yet) â†’ Recently listed. Same data the homepage uses.
3. Mobile: tables become stacked cards or horizontally scrollable inside their own box (page itself must not scroll sideways); chips tappable (â‰¥40px); remove the empty gap. Test at 360, 390, 768 and desktop; put before/after screenshots in the report.
4. If the fix is in the theme, package a new theme zip/version and give Raj upload steps (don't edit live files). Also check `/ipo/`, `/listed-ipos/`, `/ipo-calendar/` on mobile with the same checks and list any problems.

## Also: duplicate head tags (after Raj deactivates Rank Math)
All in One SEO is the active SEO plugin (serves title, canonical, sitemap). Still duplicated: 2Ã— meta description on home + posts, 2Ã— canonical and 2Ã— og:title on posts. Find the second source (theme or ipob plugins) and remove it so AIOSEO is the only one.

## Evaluate `gemini-4-argon` (low priority, after current batch; no production switch)
Google announced Gemini 4 Argon in the Gemini API. Test only, no change to live publishing:
1. Check the official model page: free-tier availability, rate limits, price per 1M input/output tokens vs the current model.
2. Offline A/B on 5 recent topics (same prompts): quality-gate pass rate, factual errors vs primary sources, originality (similarity to our last 90 days), latency, cost per article.
3. Report a recommendation: (a) keep current, (b) use Argon only for specific steps (e.g. fact-check/analysis), or (c) switch, with the monthly cost estimate. Raj decides.

## Goal set by Raj: "first to publish" on â‰¥1 in 10 stories
When you build the official-filings monitor (SEBI DRHP/approvals, NSE/BSE announcements incl. SME, registrar allotment, exchange subscription data):
- Poll every 5â€“10 min within the sites' fair-use limits; a new filing â†’ short verified "breaking" post (or update of the IPO's living article) within 15 minutes, with the source link.
- Log per post: source timestamp, our publish timestamp, and whether a quick search finds an earlier article elsewhere. Weekly metric in the Monday report: % of posts where we were first (target â‰¥10%), median minutes from filing to our post.
- Priority for being first: SME IPO filings/price bands, DRHP filings, SEBI approvals, allotment-out news (big outlets are often slow on these).

## Length rules for every SEO element (add to the quality gate + fix site-wide)
Targets (display limits; Google truncates by pixels â‰ˆ600px, not hard ranking rules):
- Title tag 50â€“60 chars (keyword first, "| IPO Bulletin" at end only if it fits). Homepage title is ~95 chars now: shorten, e.g. "IPO GMP Today, Upcoming IPOs & Allotment Status | IPO Bulletin". Same for /upcoming-ipos/ (~100 chars).
- Meta description 140â€“160 chars; unique per page; no duplicates (currently 2 per page; fix with the AIOSEO task).
- URL slug: 3â€“6 meaningful words, â‰¤ ~60 chars, no stop-word stuffing, no "â‚¹" (current slugs run to 90â€“120 chars; new posts only, don't change existing URLs).
- H1: one per page, â‰¤ ~70 chars, can differ slightly from the title.
- Image alt text: â‰¤ ~125 chars, describes the image + company.
- og:title â‰¤ ~60â€“70, og:description â‰¤ ~200 (one each).
- Site name "IPO Bulletin" consistent everywhere (schema, og:site_name, footer). Tagline/slogan â‰¤ ~60 chars.
- Article body: no fixed word count; news â‰¥ ~300 words with real facts, explainers/living IPO pages 800â€“1,500. Never pad to hit a length.
- Footer: short (about, key links, disclaimer line); no keyword-stuffed link blocks.
Plain-English rule (Raj): write the words Indian retail investors actually search and understand.
- Use common search terms: "IPO GMP today", "allotment status", "listing date", "price band", "lot size", "subscription status", "listing gain". Avoid jargon/corporate filler in titles ("valuation analysis sector peer benchmarks", "what grey market signals", "strategic", "catalyst", "bolsters", "decoding").
- Short sentences (â‰¤ ~20 words), simple words, active voice; explain any technical term once in brackets (e.g. "QIB (big institutions)").
- Readability target: Flesch reading ease â‰¥ 50 / about Class 8â€“10 level; check it in the prepublish gate (warn, then auto-simplify once).
- Pick title keywords from real search data (Search Console queries + Google autocomplete), not invented phrases.
Deliver: a validator in the prepublish gate (warn/auto-fix titles, descriptions, slug, alt text), plus a site audit listing pages that break these limits and fixes for the homepage + main section pages.

## THEME 4.0 REFRESH: spec. RAJ APPROVED (16 Oct): start the AUDIT (a) and MOCKUPS (b) now, in parallel with priorities 1b/2 (they're read-only/design). Do NOT build or deploy (câ€“e) until Raj approves the mockups and the indexing fixes are live.
Keep all URLs, structure, data blocks. Ship as a new theme version zip, staged rollout.
1. Colour: finance-trust palette: deep navy base, one accent (amber) for highlights only, green/red ONLY for price up/down; WCAG AA contrast â‰¥4.5:1 everywhere; light + dark mode (follows phone setting, toggle kept).
2. Fonts: one modern sans for UI/headlines (e.g. Inter or similar), readable body 17â€“18px, line-height 1.6, max ~70 characters per line; tabular numerals for all prices/tables; self-hosted, `font-display:swap`, â‰¤2 weights per family.
3. Responsiveness: mobile-first; no horizontal page scroll at 360â€“414px; tables â†’ cards or contained scroll; tabs scroll with hint; tap targets â‰¥44px; sticky compact header; bottom quick-nav on phone (Open / Upcoming / GMP / Allotment / Calendar).
4. Speed (Core Web Vitals): LCP <2.5s, INP <200ms, CLS <0.1 on mobile; lazy-load below-fold images; defer non-critical JS (tickers load after content); preload hero image + font; WebP/AVIF; remove unused CSS/JS; cache rules fixed (the intermittent mobile CSS bug).
5. SEO presence: one H1; breadcrumbs; clean heading order; related posts + hub links on every article; author box + editorial/corrections links; "Updated on" date visible; single AIOSEO output (no theme duplicates); `max-image-preview:large`; clean pagination; fast 404 page with search + top links.
6. AI-ready (AI search / answer engines): "Key facts" box at top of each IPO/news post (price band, dates, lot size, issue size, listing date, GMP with timestamp) in plain HTML; short FAQ at the end (real questions); clear source links; correct schema (NewsArticle, FAQPage where genuine, Organization, BreadcrumbList, Dataset for IPO tables); keep llms.txt current; don't block AI crawlers.
7. Article design: key facts box, table of contents on long pages, scannable sections, data tables styled, charts, "What changed" box for living IPO pages, share buttons (WhatsApp/Telegram/X), print-friendly.
8. Trust: clear About/Editorial policy/Corrections/Contact in header/footer, author pages, "Not investment advice" line, SEBI-safe wording, visible last-updated.
9. Money spaces (reserved, not cluttered): newsletter sign-up (Reader Revenue Manager), referral box (disclosed, rel="sponsored"), future ad slots with fixed sizes (no layout shift).
10. Accessibility: alt text, focus states, keyboard nav, reduced-motion respect for tickers, aria labels on tabs.
11. Engagement: IPO watchlist/follow button, allotment checker prominent, PWA install prompt (already have PWA basis), push/WhatsApp alert opt-in later.
12. Brand: consistent logo/favicon set, OG default image, tagline â‰¤60 chars, unified icon set (no emoji icons in tables).
13. Must-fix items Claude observed (include explicitly): "IPOs IPOs" label bug; emoji icons (ðŸ“°ðŸ”¥ðŸ“Š) in tables â†’ SVG icon set; homepage title ~95 chars â†’ â‰¤60; never-empty sections (fallback content, not "No upcoming IPOs" when data exists); tickers/status bar load after main content with reserved height (no layout shift).
14. Comments (Raj asked): add MODERATED comments only on IPO hub pages and evergreen guides (not on breaking news at first). Rules: first comment from any user held for approval; no links allowed; anti-spam (Akismet or similar); auto-hold comments mentioning buy/sell/target/tips/Telegram/WhatsApp groups (SEBI pump-and-dump risk); visible comment policy ("no investment tips, no promotions"); grievance contact linked; comments lazy-loaded below the article (no speed hit); no comment feeds indexed. Alternative/extra: "Was this helpful? ðŸ‘ðŸ‘Ž" + "Ask a question about this IPO" (questions answered in the FAQ section). Show both in the mockups; Raj chooses.
15. Competitor benchmark (include in the audit): compare our home + one IPO page against Chittorgarh (data depth: one page per IPO with dates, price band, lot, subscription by category, GMP history, allotment links, peer comparison), Groww & Zerodha IPO pages (clean app-like cards, one primary action per card, minimal text, big tap targets), IPO Ji app (alerts + allotment checker as the core habit), Moneycontrol (news + data on the same page). Score each on: time-to-key-fact on phone, taps to allotment check, page weight/LCP, clarity of status (Open/Closes today/Upcoming/Listed). Mockups must beat them on: (1) key facts above the fold on phone, (2) status chips with countdown ("Closes in 5h"), (3) one-tap allotment check + "Follow IPO" alerts, (4) GMP + subscription mini-charts, (5) load <2.5s. Also: F-pattern scanning: put the most important words at the start of headings/rows; left-align key numbers.
Deliver: (a) audit report with current scores per item, (b) 3 mockups (home, IPO page, article) light+dark, mobile+desktop, (c) Raj approval, (d) build + test at 360/390/768/1366, (e) rollout with rollback.

## Then continue in this order
1. Section 3b in the previous NEXT: widget removal via REST, two-SEO-plugins audit, GSC fixes per `GSC_DIAGNOSIS_2026-10-15.md` (404 redirects first).
2. ROADMAP Phase 1: ag/ipoguru-source â†’ ag/thumbnail-concrete.
3. New (after those): "Uniqueness & Value Gate": one living article per IPO (update, don't re-post), must-have original element per post (own data table / RHP quote / what-changed box), 90-day similarity check before publish. Plan first in the report, then build.

---
## CLAUDE REVIEW 17 Oct (evening): mockups + thumbnails. Do these before anything else.

NEW STANDING RULE (Raj): every theme or plugin zip is reviewed by Claude BEFORE Raj uploads. Put each zip in `h-a-exchange/antigravity-notes/for-review/` with a 5-line note (what changed, version, files touched, tests). Never send zips straight to Raj.

### A. Theme 3.9.3: still BLOCKED (GA4 second tag, see top). Fix, rebuild zip, put in for-review/.

### B. Theme 4.0 mockups: good direction, 4 fixes
1. Ticker shows USD/INR â‚¹84.14. Real rate is about â‚¹94.9. Mockups must use real current numbers (or clearly "sample" grey text). No made-up market data anywhere.
2. Phone header (390px): nav links crowd/overlap the logo ("Open IPOs / Upcoming / Livâ€¦"). On phone: logo + search + menu button only; section links go in a horizontally scrollable chip row below the header.
3. Article mockup has no comments/feedback block. Add Option A (moderated comments) and Option B ("Was this helpful" + "Ask a question") to the ARTICLE mockup too, side by side, labelled, so Raj can pick.
4. Keep: status countdown chip, 1-tap allotment, Follow IPO alerts, Key Issue Parameters box, What Changed box. No overflow at 390/1366 â€” good.
Re-screenshot at 390 + 1366 and put PNGs in theme4/shots/.

### C. Thumbnails v2: NOT accepted. Redo all 10.
1. Data card (USD/INR) uses â‚¹84.14: wrong/stale. Every number on a card must come from our live data source at render time, with source + time printed small on the card ("NSE, 17 Oct 15:30 IST"). Add a test: card refuses to render if data is older than 24h.
2. Samples 05â€“10 are empty bordered boxes with text, not images. Type A must be a real licensed press/company photo (log the licence + URL). Type C must be a real AI photoreal image from the full art-direction prompt (Indian setting, specific to the story). No placeholders.
3. GMP card says "Expected Gain". Change to neutral "GMP-implied listing price (unofficial)". No buy/sell tone.
4. Deliver: 10 finished 1600Ã—900 WebP + a sheet `thumbs-v2/SAMPLES.md` listing for each: post/story, type, source/licence, prompt (for C), data timestamp (for B). Then STOP for Raj.

---
## RAJ REJECTED THE THEME 4.0 MOCKUPS (17 Oct, late). Redo. This replaces section B above.

Raj's words: too cluttered, dark and gloomy, colours and fonts wrong, looks generic. He wants: interactive charts, stock tickers, a modern theme, modern colours inspired by the top 100 performers. He wants to see 3 styles and pick one.

### Step 1: research (short, put in theme4/v2/RESEARCH.md)
- Look at the top 100 finance / market-news / fintech sites and apps worldwide and in India (e.g. Bloomberg, Reuters, FT, WSJ, CNBC, Yahoo Finance, Moneycontrol, Economic Times Markets, Mint, Groww, Zerodha/Kite, Upstox, INDmoney, Robinhood, Public, Stripe, TradingView, Finshots, Tickertape, Screener).
- Table: site | background | main colour (hex) | accent (hex) | headline font | body font | what they do well. Then 5 lines: the common patterns that make them look premium.
- No copying their logos, names or exact layouts. Learn, don't clone.

### Step 2: 3 homepage styles (theme4/v2/style1.html, style2.html, style3.html)
All three: LIGHT background by default (dark mode only as a toggle), lots of white space, one main brand colour + one accent, max 2 fonts (Google Fonts), SVG icons only, no emojis, no neon, no glow.
1. **Clean financial newspaper:** white, strong serif headlines, calm, trustworthy.
2. **Modern fintech app:** light cards, rounded, friendly, bold numbers.
3. **Smart data dashboard:** numbers first but tidy, compact tables, still airy.

Each style must include:
- Live-looking stock ticker strip (Nifty 50, Sensex, Bank Nifty, USD/INR, gold) using REAL current values with a "as of" time. Thin, calm, not flashing.
- 2 interactive charts (hover tooltips): Nifty intraday line, and "Open IPOs: subscription Ã—" bar chart. Use a small library (Chart.js or lightweight-charts from cdnjs), lazy-loaded so the page stays fast.
- Above the fold on phone: logo, search, menu, ticker, ONE hero story, open-IPO cards. Nothing else. Less is more: max 5 sections on the homepage.
- Brand: hero "Fast, verified IPO news, in plain English".

### Step 3: deliver and STOP
- Screenshots at 390 and 1366 for each style in theme4/v2/shots/.
- 1 line per style in DAILY: why it fits IPO Bulletin.
- Claude reviews first, then Raj picks. Do NOT build the theme until Raj picks.

---
## NEW TOP PRIORITY (Raj, 17 Oct night): RANKING + CONTENT QUALITY FIRST. Theme mockups continue only when idle.
Raj: "we are not ranking on Google". Of the 8-step GSC plan (GSC_DIAGNOSIS_2026-10-15.md) only duplicate merging is done. Finish the rest NOW, one PR each, in this order. Report each in DAILY with PR link.

### SPRINT 1 (this week): stop Google seeing a low-quality site
1. Volume: cut to 6 posts/day max. Better 6 good than 10 thin.
2. Living article + uniqueness gate (plan approved with my 5 changes). Build it now. No second post on the same IPO/event.
3. Thin pages: noindex + remove from sitemap every IPO/stock hub without real data (dates, price band, lot, subscription, GMP, â‰¥2 linked articles). 301 junk hubs. 301 the 4 x 404s. Merge gmp-updateâ†’gmp-updates, listing-updateâ†’listing-day-reviews. /author/raj-verma/ â†’ /about-us/. Dry-run list to Raj first.
4. Old weak posts: list every post under 400 words or with no original element (table/quote/what-changed). For each: improve, merge (301) or noindex. Dry-run list to Raj first. Never delete.
5. Section pages (/ipo/, /upcoming-ipos/, /listed-ipos/, /listing-performance/): real intro, live tables, linked from menu.
6. Head tags: one meta description, one canonical, one og:title per page (AIOSEO only). Check Rank Math has no redirects, then tell Raj to deactivate it.
7. Trust (E-E-A-T): real author page for Raj with bio + photo, Editorial policy, Corrections, Contact, Sources. Author box on every post.

### SPRINT 2: Bing (also feeds Yahoo, DuckDuckGo, Ecosia; Brave has own crawler but follows sitemaps)
8. Give Raj click steps: Bing Webmaster Tools â†’ import from Google Search Console (1 click), submit sitemap. Confirm IndexNow key file live and pinging on publish + update.
9. Report Bing index count weekly.

### CONTENT QUALITY RULES (every new post, enforced by the gate)
- Plain English, Flesch â‰¥50, short sentences, explain every term once ("GMP = unofficial price in the grey market").
- Top of post: 3-line "In short" box: what happened, what it means for you, what's next (with date).
- At least 1 original element: our own data table/chart, RHP quote with page no., or What Changed box.
- Example in rupees: "If you applied for 1 lot (â‚¹14,850)â€¦".
- 600â€“1,200 words for news, 1,500+ for IPO guides. No filler, no repeated paragraphs.
- Images must say the story at a glance: the hero image is the company (real photo, its product/store/plant) or a data card of the key number in the title. Plus one chart inside the post from our data. Vision check: image must match title or it's rejected.

### FLAGSHIP UNIQUE IDEA: "IPO X-Ray" (pilot on 3 current IPOs, then Raj approves)
Nobody in India does this well. Every IPO gets one page that reads the 300â€“500 page RHP for the reader:
- **Promise vs Reality tracker:** what the company said it will do with the money (Objects of the Issue) and its own numbers, then every quarter after listing we check: did revenue/profit/debt match? Green/amber/red. Builds a unique dataset over time.
- **Red-flag scan:** litigation, related-party deals, promoter pledges, OFS share %, debt â€” each with RHP page number.
- **Banker & grey-market track record:** how past IPOs by the same lead manager listed; how accurate GMP was vs actual listing (our own GMP-accuracy database).
- **Plain-English verdict box (no buy/sell advice):** "Strong points / Weak points / Questions to ask".
- Interactive charts, downloadable 1-page PDF summary, schema.org Dataset markup.
Why: original data + citations = links from other sites + Google "helpful content". This is what makes us different.
Deliver: theme4/../xray/pilot_<company>.html for 3 IPOs + 1 line on data sources. STOP for Claude review.

### ORDER
Sprint 1 â†’ IPO X-Ray pilot â†’ Sprint 2 (Bing steps can go to Raj anytime, they're 5 min) â†’ theme mockups v2.

---
# â˜… MASTER PLAN â€” NEXT 10 HOURS (Claude, 17 Oct night). THIS OVERRIDES ALL ORDERS ABOVE.
Note: this file was reverted on Raj's laptop once (my SEO section vanished). Do NOT git checkout/reset claude-notes/. Commit it as-is on your branch if needed.

## Why posts are dull (Claude's findings, fix all)
- Only 2 of 11 skills are wired into the writer (fintech-editorial-writer, neilpatel-seo). ipo-fact-checker, thumbnail-art-director, seo-growth-auditor, traffic-analyst are NOT used by the pipeline.
- Style guide = "Livemint/Reuters" + a long list of DON'Ts â†’ safe, beige, template text ("The rally signals returning confidence among market participants").
- One IPO template for every story: index post "Nifty IT weekly surge" has "Lot Economics" / "Issue & Valuation Snapshot" labels.
- Fact errors: "Q3 results" in October (should be Q2 FY27). Driver named (HCLTech) not in the movers list.
- Off-mission posts (Nicholas Sleep, European equities) dilute IPO authority.
- Old/cheap model fallbacks (2.0/1.5 flash) and no editor pass.
- Images are generic AI art, not the company or the number in the title.

## H0â€“H2: WRITING ENGINE v2 (branch ag/writer-v2)
1. New voice in style_guide: "a sharp friend who works in markets explaining it over chai". Lead = the one number + why it matters, in â‰¤2 sentences. Short sentences. One clear angle per post. Concrete â‚¹ example. "What it means for you" + "What to watch next (date)". Keep SEBI rules (no buy/sell).
2. Story-type templates: IPO (mainboard/SME), Global IPO, Listing day, Market move, Explainer/Guide. No IPO labels on non-IPO posts.
3. Two-pass: write â†’ editor pass (score hook, clarity, specificity, Flesch â‰¥50, banned phrases; rewrite if score <8/10) â†’ ipo-fact-checker pass (dates, quarter labels vs Indian FY calendar, every number traced to source; drivers must appear in data) â†’ publish.
4. Wire all relevant skills into the pipeline (fact-checker, thumbnail-art-director, seo-growth-auditor). Show in DAILY which skill ran on each post.
5. Topic focus: â‰¥70% IPO / primary-market posts. Market posts only when they affect IPOs (e.g., "Nifty IT rally: what it means for the 3 IT IPOs this month"). No investor-philosophy or Europe-only posts.
6. Use the best Gemini writing model within our free/cheap quota; remove 1.5/2.0 fallbacks.
7. Proof: rewrite 3 recent posts (Nifty IT surge, Sathya Agencies, Anchor investors) with writer v2 â†’ h-a-exchange/antigravity-notes/samples-v2/ as HTML before/after. STOP for Claude review. Don't publish v2 until Claude OKs.

## H2â€“H4: IMAGES THAT MATCH THE TITLE (branch ag/thumbs-v2)
- Do the Thumbnail v2 redo (section C above): real company photo (licensed) or data card with the title's key number from live data (source + time on card), or story-specific AI photoreal. Vision check: reject if image doesn't match title.
- One chart inside every post from our data (subscription by category, GMP trend, listing gain vs peers, index move).
- 10 samples â†’ STOP for Claude review.

## H4â€“H7: SEO SPRINT 1 (section "NEW TOP PRIORITY" above; re-add if missing)
Volume 6/day; living article + uniqueness gate; noindex thin hubs + 301 junk/404s; taxonomy merges; head tags (AIOSEO only); author + trust pages; old weak posts list. All destructive steps = dry-run list for Raj first. Never delete.

## H7â€“H8: AUDIO PILOT (branch ag/audio)
- Full-post narration MP3 made once at publish, stored in WP media. Player: play/pause, Â±15s, speed 0.75â€“2.5Ã— (all free), "Listen Â· N min", voice choice (male/female), remembers choice.
- Engine: Google Cloud TTS **Chirp 3 HD** (1M chars/month free, then $30/1M). Fallback WaveNet (4M free/month). Last fallback: browser speech. Cap spend: stop at 1M chars/month unless Raj raises it. Raj creates the key and types it himself.
- Pilot 10 posts English + 3 Hindi. Make 3 voice samples (Chirp 3 HD, WaveNet, Gemini TTS) of the same paragraph â†’ STOP for Raj to listen.
- Daily 2-voice podcast (Gemini TTS multi-speaker, batch) = after pilot approval.
- Add AudioObject schema to posts.

## H8â€“H10: BING + THEME
- Bing: click steps for Raj (import from GSC, submit sitemap); confirm IndexNow pings on publish AND update.
- Theme mockups v2: 3 styles (section "RAJ REJECTEDâ€¦" above). STOP for Claude review.

## DATA / SCORECARD (weekly, h-a-exchange/antigravity-notes/SCORECARD.md)
GSC: indexed pages, not-indexed count, impressions, clicks, avg position, top 20 queries. Bing: indexed, clicks. Per post: words, Flesch, editor score, original element y/n, image match y/n, audio plays. Baseline today: indexed 917, crawled-not-indexed 367, discovered-not-indexed 446.

## REPORT
After each block: 5-line note in DAILY + PR link. Claude checks every 4h. Raj merges.

## âš¡ SPEED-UP (Raj approved): run in 2 LANES at the same time
Lane 1 â€” pipeline (same files, so in order): H0â€“H2 writer v2 â†’ H4â€“H7 SEO Sprint 1. Branches ag/writer-v2, then ag/seo-sprint1 rebased on it.
Lane 2 â€” independent (no shared files with Lane 1): thumbs-v2 â†’ audio pilot â†’ theme mockups v2 â†’ Bing steps.
Rules: separate branches/PRs per block, no edits to run_pipeline.py or content/article_generator.py from Lane 2. Integration points (thumbnail + audio hooks into the pipeline) go in a small final PR after Lane 1 merges. Every STOP point still applies. If quota runs low, finish the current block, then switch to Gemini 3.8 Flash High.


---
# âžœ NEXT AFTER CURRENT LANES: read h-a-exchange/claude-notes/PLAN_18OCT_INTEGRATION.md (Claude, 17 Oct night). Writer v2 is NOT approved for live until v2.1 fixes facts.

---
## â° PUBLISHING WINDOW (Raj, 17 Oct night) â€” overrides the 6/day cap
Raj: at least one post every hour, starting 07:00 and ending 20:00 IST (14 hourly slots).
- publish.yml cron â†’ `37 1-14 * * *` UTC (07:07â€“20:07 IST). Update publish-monitor.yml, cloud/run_job.py and pacing watchdog to the same window. No posts after 20:30 IST.
- Every slot must publish something. Max 8 brand-new articles a day (Google quality). Remaining slots = a real update to an existing IPO living article (new subscription numbers, GMP move, allotment, listing result) with a dated "Update" box + What Changed, re-pinged via IndexNow. If no IPO update is due, the slot uses an IPO explainer/guide from the evergreen bank (must pass the same quality gate).
- Topic quota still applies: â‰¥70% IPO-related across the day.
- Watchdog: if a slot fails, retry once within 20 min; missed slot â†’ log + DAILY note.
- Tests: window boundaries, 14 slots, â‰¤8 new articles, every slot filled. Put this in the SEO Sprint 1 PR (#127) or a small follow-up PR before #127 merges.


---
# âžœ CLAUDE: newest orders are in h-a-exchange/claude-notes/ORDERS_2026-10-17_2130.md â€” read it first. Do not commit claude-notes files.
