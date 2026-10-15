# MASTER BRIEF FOR ANTIGRAVITY: IPO Bulletin, 14 Oct 2026

From: Raj (owner), written with Claude (manager / reviewer).
This one message replaces every earlier message. Appendix A (handoff of 10 Oct) and Appendix B (skills and roles) are at the bottom and are part of this brief.

---

## 0. Who does what

- **Raj (owner):** approves, merges PRs, types every secret, pays bills.
- **Claude (manager):** gives instructions and reviews your work. Claude does not build.
- **Antigravity (you, builder):** does all the building, testing and reporting.
- The old Claude Code cloud session is **stood down**. Never send it work.

### Working rules (strict)

1. **Pull requests only.** Branch per task, open a PR, Raj merges. No direct pushes to `main` (this happened last time with commit e1da60e; don't repeat it). No self-merge, no force-push.
2. **Run the full test suite** (about 534 tests: `python -m pytest -q`) before every PR. Paste the real pass/fail count in the PR. "16/16" of a subset is not acceptable.
3. **Models:** use Claude models for code changes. Gemini Flash only for safe read-only work (reading, summaries, drafts). If Claude quota is out, stop code work and do read-only tasks.
4. **Daily report:** `h-a-exchange/antigravity-notes/DAILY_<YYYY-MM-DD>.md`. Include: what you did, PR links, test counts, posts published that day, anything broken, what's next.
5. **Questions:** `h-a-exchange/antigravity-notes/QUESTIONS.md`, then wait for Raj.
6. **Claims need proof.** Every "done" needs a URL, PR, command output or screenshot. Do not claim SEO outcomes that Google decides (for example sitelinks).
7. **GitHub minutes are scarce** (see section 2). Don't trigger workflow runs for testing. Run tests locally. No `image-regen` on wide look-back windows.
8. Save both appendices into the repo first: `h-a-exchange/claude-notes/2026-10-10_HANDOFF_TO_ANTIGRAVITY.md` and `h-a-exchange/claude-notes/2026-10-10_SKILLS_AND_ROLES.md` (in a PR).

### DO NOT TOUCH (strict, full list)

- **`main` branch:** no direct pushes, no self-merging, no force-pushes, no history rewrite.
- **Secrets, keys, tokens:** don't read, print, change, rotate or delete any GitHub secret, WordPress password or app password, Gemini / AI Studio key, GitHub token, IONOS or Google Cloud credential. Raj types all secrets himself; you give him click-by-click steps.
- **Publishing safety switches:** don't turn off or weaken the listed-company register gate, date grounding, `FRESH_HOURS` (36), `SAME_COMPANY_HOURS` (48), the quality gate, the daily audit (`listed-register.yml`), the WordPress watchdog/observer, or the keep-list (`data/audit_keep.json`: 2471, 754, 447). Never use `force=true` or `FORCE_TOPIC`. Never raise `DAILY_POST_CAP` above 15 (target is 10).
- **Content:** never permanently delete posts, media, pages or subscribers. Retire only with draft + 301 through `tools/retire_posts.py`, dry run first. Don't edit published articles by hand, except to correct a verified fact (note the source).
- **WordPress admin:** no plugin installs, updates or deactivations (Raj uploads plugins). No user/role/password changes. No theme file edits on the live site. No AIOSEO global setting changes without Raj's approval.
- **Subscribers and email:** don't change subscriber records, don't send test emails to the real list, don't change the news@ mailbox, SMTP, or DNS (SPF, DKIM, DMARC).
- **Hosting, domain, billing:** don't change IONOS, DNS, domain, SSL, Google Cloud, AI Studio billing, Google Ads or GitHub billing. Never add payment details.
- **Search Console:** never use Removals. Don't change property settings, owners or users. Don't block crawlers in robots.txt.
- **Costs:** `image-regen.yml` only with explicit post IDs or look-back 1. Stay within `SCENE_MONTHLY_BUDGET_USD`.
- **Analytics:** exactly one GA4 tag (`GT-T5JNTPMZ`, via Site Kit). Never add a second.
- **Other agents:** don't edit Claude's scheduled tasks.
- **When unsure:** stop, write it in `QUESTIONS.md`, wait.

---

## 1. STOP: GA4 theme change (do first)

- Theme v3.7.4 adds a second GA4 tag in `inc/analytics.php`. It is **not live** and **must not ship**. Two tags double-count every visit.
- Discard v3.7.4 / `inc/analytics.php`. Site Kit's single tag stays.
- Confirm in your report: theme v3.7.4 is not uploaded anywhere, and the branch/file is deleted or reverted.

---

## 2. URGENT: GitHub Actions cost cuts (+ test fixes)

**Situation.** Free plan, 2,000 minutes a month, used up in about 13 days (about 150 min/day, ~4,600/month). Since 13 Oct 21:28 IST no posts have published, because GitHub blocks every run. Raj is adding a payment method with a spending budget. Goal: **fit inside 2,000 free minutes a month**, without losing any publishing slot inside the window.

One PR, titled "ci: cut Actions minutes". Steps:

1. **Measure first.** List every workflow with runs in the last 14 days, average minutes per run, runs per day and total minutes. Put the table in the PR.
2. **Publish hourly in the window only.** `publish.yml` cron: minute 7 every hour, 01:37–16:37 UTC is 07:07–22:07 IST. Use `cron: '37 1-16 * * *'` (IST :07). Remove the :07/:37 twice-hourly schedule. Night runs off.
3. **Fix the scheduled-run bug.** Scheduled L1 runs weren't publishing; only the observer's re-dispatches published. Find out why (event-name / `is_manual` / pace logic) and fix so the scheduled run itself publishes.
4. **Observer re-dispatch once per hour at about :35 IST-equivalent**, and only if that hour's slot has no post. No double dispatch.
5. **pip cache** (`actions/setup-python` with `cache: 'pip'`) in every Python workflow.
6. **CI only on pull requests**, with `paths-ignore: ['h-a-exchange/**', '**/*.md', 'docs/**', 'skills/**', '.agent/**']`. No CI on push to main.
7. **Lower other schedules:** welcome, alerts, bounces, winback, seo-audit, monitor. Suggest the lowest safe frequency for each (daily or a few times a day). Put old vs new in the PR.
8. **`timeout-minutes`** on every job (publish about 15, others 5–10) and **`concurrency`** groups with `cancel-in-progress` where safe (never cancel an in-progress publish mid-post).
9. **Keep** the daily audit `listed-register.yml` (00:50 UTC) unchanged.
10. **Estimate** new minutes per month in the PR. Target under 1,800.

**Test fixes (same PR or a small separate one):**
- Windows encoding: every `read_text()` / `open()` for text gets `encoding='utf-8'`.
- 3 pace tests fail under `workflow_dispatch` because `GITHUB_EVENT_NAME` makes `is_manual` true. In those 3 tests only, monkeypatch `GITHUB_EVENT_NAME` and `FORCE_PUBLISH`. Don't change production logic to make tests pass.

**Later option (proposal only, don't build yet):** move the publisher to Cloud Run free tier (L3 code already merged, see `cloud/README.md`).

---

## 3. Fixes from Claude's review of your 14 Oct handover

1. **Schema duplicates.** Homepage has 3× Organization and 3× WebSite JSON-LD (AIOSEO + theme/plugin + footer widget `ipob-brand-authority-schema`). Target: exactly one of each, from AIOSEO. Remove the footer widget's copy (give Raj steps if it's a WP widget) and the plugin/theme copy via PR. Remove `SearchAction` (Google retired the sitelinks search box in 2024). Sitelinks cannot be forced; stop claiming them.
2. **`DAILY_POST_CAP=10` isn't applied.** 11–13 Oct had 15 posts a day. Find where the cap is read, make 10 actually apply, add a test.
3. **Keyword edits on 22 live posts.** List the 22 posts with before/after (title, meta, body changes). Don't touch more. Raj will decide which to revert; revert only those he approves.
4. **Sources.** Primary sources first: NSE, BSE, SEBI, RHP/DRHP, company filings and exchange announcements. Chittorgarh and IPOWatch are not primary citations; use them only as leads.
5. **Evergreen repeats.** The SEBI T+3 explainer repeated again (#5510). Add a 14-day dedupe window for evergreen topics, with a test.
6. **Recovery mode bypassed the gates.** Fusion CX was published twice (#5049 on 9 Oct, #5164 on 10 Oct). Recovery/re-dispatch runs must go through every gate (same-company 48h, freshness, register, quality). Fix + test. For #5164 → #5049: propose merge (retire #5164 with 301 to #5049 via `retire_posts.py`, dry run) and wait for Raj's "approve".
7. **L1 outcome reporting.** At the end of each publish run, L1 posts its outcome (published / skipped + reason / failed) to the WordPress endpoint so L2 knows.
8. **Why L2 produced nothing on 14 Oct.** L2 only re-dispatches GitHub (blocked), and its evergreen fallback needs the Gemini key saved in IPO Publisher settings. Confirm, then give Raj steps to paste the key himself.
9. **IndexNow.** Confirm `https://ipobulletin.com/8b214e….txt` (full key name) returns 200 with the key. If old key `49e59f…` is unused, propose removing it.

---

## 4. Remove Pollinations from the code

- Gemini is the only image provider. Remove Pollinations provider code, config, env vars and references.
- If `SCENE_PROVIDER_MODE` (or any repo variable) needs a new value, tell Raj the exact value and where to set it. Don't set it yourself.
- Update tests and docs. Run full suite.
- After merge, regenerate **one** thumbnail (explicit post ID) to prove it works.
- Raj deletes the fork repo `tinyshark1/pollinations` himself.

---

## 5. Thumbnail concrete-scene patch

Thumbnails must show what the company actually sells/does and tell the story. Abstract descriptions ("provides digital solutions") produce vague images.

In `media/company_profile.py` add:

```python
ABSTRACT = re.compile(r"\b(provides?|providing|services?|solutions?|various|digital|platforms?|ecosystem|offerings?|facilitates?|enables?|applications?)\b")

def is_concrete(text: str) -> bool:
    return bool(text) and not ABSTRACT.search(text.lower())
```

- Use `is_concrete()` in `parse()` (reject abstract product scenes, ask for a physical, visible product/place) and in the cache check (an abstract cached profile is re-generated).
- Market stories (indices, SEBI, general market) get a topic label instead of a company label.
- Add tests. Then regenerate 5143 (Jio) and 4781 (Black Opal) with explicit IDs. Post before/after links in the report.

---

## 6. SEO (P0-A) and views drop (P0-B)

Full detail is in Appendix A. Summary:

**P0-A SEO**
- Audit the 64 noindex pages: which should be indexed, which stay noindex. Report; AIOSEO global changes need Raj's OK.
- Sitemaps clean (no 301s, noindex or drafts listed).
- Internal links: every post links to its company/IPO hub and 2–3 related posts.
- Duplicate pairs (retire first → 301 to second, only after Raj replies "approve duplicates"): 3225→3080, 2782→2668, 1986→1258, 1269→1266, 1197→1032, 1193→1043, 1128→974, 870→439, 732→435, 617→451, 595→418, 3440→3494. Dry run first.
- Core Web Vitals: measure (PageSpeed Insights), propose fixes.
- Trust pages: About, Editorial policy, Corrections policy, Contact, author pages. Make sure they exist and are linked.

**P0-B Views drop**
- GA4 and Search Console: last 7 days vs previous 7, by page and query. Find what dropped.
- Retired posts that had traffic: check their 301 targets are the closest relevant page, fix bad ones.

---

## 7. Reliability (P1) and data (P2)

**P1**
- Gemini free-tier quota: how close are we each day; what fails when it runs out; propose safe limits.
- Guide Raj through L3 Cloud Run setup (`cloud/README.md`), click by click. He types all secrets.
- WordPress cron: give Raj steps to add an IONOS cron or cron-job.org job hitting `https://ipobulletin.com/wp-cron.php?doing_wp_cron` every 5 minutes.

**P2**
- GMP tab: document its data source and freshness.
- `IPOB_API_KEY`: steps for Raj to set it.
- Index "1D" change must be vs previous close; verify and fix.
- Re-check these posts against primary sources and correct if wrong (note the source): DEE "188% surge", Zetwerk price band, ITC "5% rally".

**Section 3b (also needed)** – details in Appendix A: backups, Bing Webmaster Tools, Google News / Publisher Center, social profiles in `sameAs`, subscriber growth, email deliverability check, analytics exports, Claude's scheduled tasks failing when Claude's quota runs out (L1/L2/L3 must cover without Claude).

---

## 8. Skills S1–S22

Build in `.agent/skills/<name>/SKILL.md` with a copy in `skills/<name>/`. Full specs in Appendix B. Order: ⚡ ones first (S11 sebi-compliance-guard, S12 gmp-data-curator, S14 ipo-hub-builder, S15 content-refresh-updater), then S1–S10, then the rest. One PR per 2–3 skills. CI ignores `skills/**` and `.agent/**` so they cost no minutes.

---

## 9. Raj's manual tasks (remind him, give click-by-click help)

1. GitHub: add payment method and a budget (spending cap).
2. Delete the `tinyshark1/pollinations` repo (Settings → Danger Zone).
3. Paste the Gemini key into IPO Publisher settings.
4. WordPress cron every 5 minutes (IONOS or cron-job.org).
5. Google Cloud L3 setup (`cloud/README.md`).
6. Set `IPOB_API_KEY` and the IPO Guru key.
7. Delete old classic GitHub tokens: "IPO Bulletin WP Trigger", "Antigravity IDE – public access".
8. iPhone Shortcut: POST with an `Authorization: Bearer` header.
9. AI Studio "My First Project" issues notice: check it.
10. Reply "approve duplicates" when ready.
11. Social profiles (for `sameAs`).

---

## 10. Order of work and first report

1. GA4 stop (section 1)
2. Actions cost cuts + test fixes (section 2), the most urgent PR
3. Review fixes (section 3)
4. Pollinations removal (section 4)
5. Thumbnail patch (section 5)
6. SEO + views (section 6)
7. Reliability and data (section 7)
8. Skills (section 8)

**First report (today):** the minutes-per-workflow table, the cost-cut PR link with full test count, confirmation that GA4 v3.7.4 is discarded, and the list of the 22 keyword-edited posts.

---

# APPENDIX A: Handoff of 10 Oct (full)

# Handoff to Antigravity: IPO Bulletin, 10 Oct 2026

From Claude (Cowork), on behalf of the owner, RB (Raj). Claude's usage runs out for about 3 days, so Antigravity owns all work until Claude returns. Read this file top to bottom before changing anything.

Put this file in the repo at `h-a-exchange/claude-notes/2026-10-10_HANDOFF_TO_ANTIGRAVITY.md`.

---

## 0. Rules (non-negotiable)

1. **Work through pull requests only.** Never push directly to `main`. Each change gets its own branch and PR, the full test suite must pass in CI (`pytest`, about 534 tests), and the owner merges. Commit under your own author name ("Antigravity").
2. **Delete nothing.** Wrong posts go to draft with a 301 redirect, using `tools/retire_posts.py`, dry run first. The keep-list is in `data/audit_keep.json` (2471, 754, 447).
3. **Accuracy beats volume.** Never publish an IPO as "upcoming" if the company is already listed: keep the listed-company register gate. Every IPO date in an article must appear in the source dossier or exchange feed. Never invent figures, quotes or companies.
4. **No secrets in code, logs, URLs or notes.** The owner types all keys himself. Never print subscriber emails.
5. **Brand:** "Team IPO Bulletin". No personal author names.
6. **Test each change on the live site before starting the next one.** Note what you verified in the PR description.
7. The old Claude Code cloud session is **stood down**. Don't send it work.

## 0b. DO NOT TOUCH (strict)

- **`main` branch:** no direct pushes, no self-merging, no force-pushes, no rewriting history. The owner merges.
- **Secrets, keys and tokens:** don't read, print, change, rotate or delete any GitHub secret, WordPress password or app password, Gemini or AI Studio key, GitHub token, or IONOS or Google Cloud credential.
- **Publishing safety switches:**
  - Don't turn off or weaken the listed-company register gate, date grounding, `FRESH_HOURS` (36), `SAME_COMPANY_HOURS` (48), the quality gate, the daily audit (`listed-register.yml`), the WordPress watchdog or observer, or the keep-list.
  - Never use `force=true` or `FORCE_TOPIC`.
  - Never raise `DAILY_POST_CAP` above 15. The plan says lower it to 10.
- **Content:** don't permanently delete posts, media, pages or subscribers. Use draft plus 301 only, and only through `tools/retire_posts.py` with a dry run first.
  - Don't edit published articles by hand, except to correct a fact you have verified, and note the source.
- **WordPress admin:**
  - No plugin installs, updates or deactivations. The owner uploads plugins.
  - No user, role or password changes.
  - No theme file edits.
  - No AIOSEO global setting changes without owner approval.
- **Subscribers and email:**
  - Don't change subscriber records.
  - Don't send test emails to the real list.
  - Don't change the news@ mailbox, SMTP settings, or DNS records (SPF, DKIM, DMARC).
- **Hosting, domain and billing:** don't change IONOS hosting, DNS, the domain, SSL, Google Cloud, AI Studio billing, or Google Ads. Never add payment details.
- **Search Console:**
  - Never use the **Removals** tool.
  - Don't change property settings, owners or users.
  - Don't edit robots.txt to block crawlers.
- **Costs:** don't run `image-regen.yml` on wide look-back windows. Use explicit post IDs or look-back 1. Stay within `SCENE_MONTHLY_BUDGET_USD`.
- **Other agents:** don't send work to the old Claude Code cloud session, and don't edit Claude's scheduled tasks.
- **When unsure:** stop, write the question in `h-a-exchange/antigravity-notes/QUESTIONS.md`, and wait for the owner.

---

## 1. Current state (verified 10 Oct, about 12:15 IST)

| Area | State |
|---|---|
| Publishing (L1) | `publish.yml`, cron at :07 and :37, 15 posts a day between 07:00 and 23:00 IST. About 14 posts went live on 9 Oct. 10 Oct so far: 07:20, 08:20, 09:52, 10:33, 11:28. |
| PRs merged 8–9 Oct | #51 audit precision; #55 drafts no longer use a slot, plus the watchdog-topic guard; #61 stall fix (stale stories dropped early, covered fallback topics skipped, no writing after the cap); #62 keep-list, NSE upcoming feed, menu fix; #64 L2 WordPress observer; #66 thumbnails (company profile, label, vision check); #67 L3 Cloud Run backstop. |
| WordPress plugins live | ipob-publisher **1.4.0** (observer L2 is on and has already re-dispatched L1 at 10:31 and 11:27). ipob-site-fixes **1.8.7** (Open IPOs empty state). ipob-hubs 1.3.0, ipob-mail 1.9.0, connect 1.1.2, speed 1.0.0. |
| L3 Google Cloud | Code is merged, but **not deployed**. The owner still has to follow `cloud/README.md`. |
| Clean-up done | 27 wrong listed-company posts and 23 Antigravity drafts were retired with 301s. 31 unverifiable stories were retired to `/ipo/`. #4706 (fake "Watchdog" post) was retired. The daily audit on 10 Oct found 0 issues. |
| Thumbnails | 14 company posts were regenerated with a product scene and a label, e.g. "BLUE ORIGIN · IPO". |
| Claude backstop | Scheduled task, hourly at :50 from 07:50 to 22:50 IST. It depends on Claude's usage, so treat it as unreliable for the next 3 days. |

---

## 2. Priority work list

Do these in order. Each task has a definition of done.

### P0-A: SEO. Google barely shows us, even for "ipo bulletin"

**Search Console facts** (owner's Google account, property `sc-domain:ipobulletin.com`; data starts mid-September):

- 3 months: **36 clicks, 3.38K impressions, CTR 1.1%, average position 9.8**.
- Page indexing (4 Oct): **1.27K indexed, 480 not indexed**:
  - 401 "Discovered – currently not indexed"
  - 64 "Excluded by noindex"
  - 6 redirects
  - 4 alternate canonical
  - 2 duplicate where Google chose a different canonical
  - 2 crawled but not indexed
  - 1 404
- **No manual actions.** robots.txt is fine.
- The homepage has its title, description, canonical, and WebSite/Organization schema. However, the WebSite/Organization schema is output **twice** (two JSON-LD blocks: AIOSEO plus a theme or plugin), and the H1 doesn't contain the brand name.

**Likely causes:**

1. A new domain with very few backlinks or brand signals.
2. High-volume AI-written posts, including about 60 wrong or unverifiable posts that were live for days. Google's "scaled content" and "helpful content" systems then crawl the site less: hence 401 "Discovered – currently not indexed".
3. Many near-duplicate titles and topics, such as several posts each on GMP explainers and SEBI T+3.
4. No clear brand entity, and the brand search "ipo bulletin" is weak.

**Tasks:**

1. **Brand query fix.**
   - Homepage H1 → "IPO Bulletin: IPO news, GMP, subscription and allotment updates". Do it in the theme, or in ipob-site-fixes if the theme editor stays disabled.
   - Output exactly **one** WebSite and one Organization schema. Keep AIOSEO's and remove the duplicate.
   - The Organization schema needs `name`, `url`, `logo` (a 512×512 square PNG), `sameAs` (the owner's real social profiles only — ask the owner, don't invent any), and `contactPoint` (grievance@).
   - Add WebSite `alternateName: ["IPOBulletin","ipobulletin.com"]`.
   - Done when the homepage passes the Rich Results Test and has a single Organization block.
2. **Fix the 64 noindex pages.**
   - Export the list from Search Console (Indexing → Pages → "Excluded by noindex" → Export).
   - For each page, decide whether noindex is intended (tags, author pages, search, thin archives) or a mistake (real posts or hub pages).
   - Remove noindex from real content: check the AIOSEO post settings and the ipob-hubs templates.
   - Done when no published post or hub page has noindex.
3. **Reduce "Discovered – currently not indexed".**
   - Lower the daily volume: set the `DAILY_POST_CAP` repo variable from 15 to **10** for the next 4 weeks. The owner had approved 10 on 2 Oct.
   - Raise quality per post: at least 800 words of original analysis, a primary-source link (nseindia.com, bseindia.com or sebi.gov.in) whenever an IPO is mentioned, a link to the IPO hub page, and no filler FAQ.
   - Internal linking: every new post links to 2–3 related older posts and the relevant `/ipo/<slug>/` or `/stock/<symbol>/` hub. Add hub links to the 20 most-visited posts.
   - Sitemaps: make sure retired and drafted URLs are **not** in `sitemap.xml` or the post, IPO, stock or index sitemaps, and that every sitemap URL returns 200 with a self-referencing canonical.
   - Done when an `seo-audit.yml` run shows 0 non-200 URLs in the sitemaps.
4. **Merge the duplicates** (needs owner approval: ask him to reply "approve duplicates").
   - Run the keep→redirect plan for the 11 duplicate-title pairs from the 8 Oct list: 3225/3080, 2782/2668, 1986/1258, 1269/1266, 1197/1032, 1193/1043, 1128/974, 870/439, 732/435, 617/451, 595/418.
   - Also merge the Tata pair 3440 → 3494.
   - Keep the version with more impressions (Search Console → Pages).
   - Use the existing ipob-hubs merge tool, dry run first.
5. **Topic de-duplication.** Before generating, check that the site doesn't already have a post on the same topic or entity from the last 14 days for evergreen topics, or 48 hours for news (`SAME_COMPANY_HOURS`). Extend `covered_recently()` to evergreen topics with a 14-day window.
6. **Request indexing.**
   - After the fixes, submit the sitemap again in Search Console (Sitemaps → resubmit `sitemap.xml`).
   - The owner can request indexing for up to about 10 key URLs a day: homepage, `/upcoming-ipos/`, `/gmp-updates/`, `/ipo-calendar/`, and the top hubs.
   - IndexNow is already in ipob-site-fixes. Confirm it fires when posts are published.
7. **Core Web Vitals.**
   - Check Search Console → Core Web Vitals and PageSpeed Insights for the homepage and a post, on mobile.
   - The homepage HTML is about 104 KB. Defer non-critical JS (tabs, tickers), lazy-load images below the fold, and serve WebP thumbnails.
   - Done when mobile LCP is under 2.5 s.
8. **E-E-A-T trust pages.** About, editorial policy, corrections policy, contact, and grievance officer must all be linked in the footer: they already exist, so verify. Add a short "How we report" box on posts: sources used, an "AI-assisted, reviewed by Team IPO Bulletin" note, and the last-updated time.

### P0-B: Views dropped sharply. Investigate and fix

The owner reports that views dropped drastically. Investigate before changing anything:

1. In **GA4 / Site Kit**, compare the last 7 days with the previous 7, by channel (Organic Search, Direct, Social, Referral), by landing page and by device. Write the numbers into the PR or a notes file.
2. In **Search Console → Performance**, compare 7 days against the previous 7 days by page. Find the pages that lost the most clicks and impressions.
3. **Check what we did ourselves.**
   - About 60 posts were moved to draft with 301s on 9 Oct, and #4706 was drafted.
   - If any retired page had real traffic, its 301 target must be the most relevant page (the stock or IPO hub), not the generic `/ipo/`. Fix the targets in the redirect map. For example, 892 HDB Financial should go to `/stock/hdbfin/` if that hub exists.
   - Publishing stalls on 8 Oct (6 slots lost) and 9 Oct (07:09–11:17) mean fewer fresh posts.
   - Check that the 301s return 301, not 404.
4. **Check for tracking breakage.** Analytics must load exactly one gtag (Site Kit). Check that ipob-site-fixes 1.8.6/1.8.7 didn't break a script: open the homepage console and look for errors.
5. Check that the **email alerts and Morning Brief** still send (WP Mail SMTP log), because email drives return visits.
6. Then act:
   - Restore any wrongly retired page that has traffic.
   - Improve the titles and meta descriptions of the top 20 pages by impressions that have a CTR under 1%.
   - Keep the publishing cadence steady.

### P1: Publishing reliability (owner priority: never miss a slot)

1. **L1 must report its outcome to WordPress.** The IPO Publisher page shows "no L1 outcome yet". Make `run_pipeline.py` POST `{slot, layer:"L1", outcome, reason}` to `/wp-json/ipob-publisher/v1/outcome` at the end of every run, using the WordPress app password. Verify the per-layer table fills in.
2. **Check whether the free-tier Gemini quota is the limit.**
   - The article key `GEMINI_API_KEY` and the WordPress L2 key are both on the **free tier** (IPOB project in AI Studio).
   - Search the publish logs for 429 errors or "quota".
   - If you find them, tell the owner to click **"Set up billing"** on the IPOB project. Also keep the backup-model fallback.
3. **L3 Cloud Run deploy.** Guide the owner through `cloud/README.md`, step by step and in plain language. He isn't technical, so give him click-by-click instructions with screenshots or descriptions. Don't deploy with his credentials yourself.
4. **WP cron.** The owner is adding a cron job (IONOS cron, or cron-job.org every 5 minutes on `https://ipobulletin.com/wp-cron.php?doing_wp_cron`). After that, confirm the L2 observer acts on time, at about :25 after a missed slot.
5. **Test failure on manual dispatch.** `tests/test_publisher_reliability.py` fails 3 pace tests when `addons-check` is run by `workflow_dispatch`, because `GITHUB_EVENT_NAME=workflow_dispatch` turns `is_manual` on. Fix the tests by monkeypatching the env vars, so CI results don't depend on how the run was started.

### P1: Thumbnails must show the company and tell the story

The design is merged (#66): company profile, then product scene plus story cue, then a PIL label "COMPANY · STORY", then a vision check. Remaining issue: some profiles are abstract, e.g. Jio became "digital communication services and various internet-based applications" and drew a glowing orb.

**Apply this change** in `media/company_profile.py`:

- Make the `what_it_does` instruction ask for a **concrete, photographable scene** of the main physical product, equipment or workplace. Examples:
  - telecom: "a tall mobile tower with antennas above a busy city at dusk"
  - consulting: "consultants presenting charts to a client team around a meeting table"
  - event management: "a crew setting up a concert stage with lights and speakers"
- Forbid abstract words: services, solutions, digital, platform, various, ecosystem, offerings.
- Add this check:

  ```python
  ABSTRACT = re.compile(r"\b(provides?|providing|services?|solutions?|various|digital|platforms?|ecosystem|"
                        r"offerings?|facilitates?|enables?|applications?)\b")
  def is_concrete(phrase): return bool(phrase) and not ABSTRACT.search(phrase.lower())
  ```

- In `parse()`, set confidence to "low" when the phrase isn't concrete.
- In `profile()`, only use a cached entry if it passes `is_concrete`.

Then:

- Add tests covering a Jio-style abstract phrase rejected, and a tower phrase accepted.
- After merge, run `image-regen.yml` (execute, generic-scenes, lookback 1) for **5143** (Jio) and **4781** (Black Opal), and review the images.
- **Market-wide stories** (Nifty, US markets, gold, euro) must use a topic scene with a label like "NIFTY · MARKET OUTLOOK" or "GOLD · PRICES", not a generic phone or office scene.
- **Rule for all thumbnails:** a first-time viewer must understand who the post is about and what happened just by looking. Spot-check 5 new thumbnails every day.

### P2: Data on the homepage

1. The **IPO GMP updates** tab is empty: "GMP updates will appear here once a source is configured". The owner needs to paste a free IPO Guru key under Settings → IPO Bulletin API. Remind him, or wire the api.ipobulletin.com GMP endpoint (`/api/v1/gmp`, which works without a key at 100 requests a day) as the source.
2. **`IPOB_API_KEY`** secret is missing. The owner gets it from api.ipobulletin.com/docs → POST `/api/v1/users/register`, then adds it to GitHub secrets.
3. "Recently listed" cards: the 1D value for SME stocks at −5.00% is the real 5% circuit limit, so leave it. Make "1D" compare with the previous close, not the issue price (item 19 of the 8 Oct work order is still open).

### P2: Content quality guardrails

- Keep the listed-company register gate, date grounding, the 36-hour freshness limit and the 48-hour same-company rule.
- After each publish, spot-check one post against a real source. Recent posts checked on 9 Oct were real: Airtel Money London IPO, Zetwerk SEBI approval, Accelevation US IPO, Tata Sons standoff, Fusion CX IPO. Unverified claims: DEE Development "188% surge", Zetwerk "price band", ITC block deal "5% rally". **Re-check these 3** and correct or retire them if wrong.
- No fabricated "system" topics: the watchdog guard is in #55.

---

## 3. Owner's manual tasks (Antigravity: remind him, give click-by-click help)

1. **Gemini key in IPO Publisher.** Confirm it's pasted under IPO Publisher → Gemini API key → Save. Without it, L2 can't write a fallback post.
2. **Cron job:** IONOS Hosting → Cronjobs → Create, or cron-job.org, every 5 minutes, on `https://ipobulletin.com/wp-cron.php?doing_wp_cron`.
3. **Google Cloud L3:** follow `cloud/README.md`.
4. **`IPOB_API_KEY`** secret and the **IPO Guru** key.
5. **Delete old GitHub classic tokens:** "IPO Bulletin WP Trigger" and "Antigravity IDE – public access". The new fine-grained `ipob-publisher` token works.
6. **iPhone Shortcut:** POST to `https://ipobulletin.com/wp-json/ipob-publisher/v1/trigger` with header `Authorization: Bearer <phone key>`, and no `?key=` in the URL.
7. **AI Studio:** "My First Project" (the paid project; the image key `…XWZQ` lives there) shows "issues needing attention". Check whether it's billing. If billing fails, thumbnails fail. Don't delete any of the 3 keys: `…XWZQ` is for images, `…1UEA` for articles, `…APjg` for WordPress L2.
8. Reply **"approve duplicates"** for the duplicate-post merges in P0-A task 4.
9. Confirm the news@ email recovery phone change. Optionally, put the BSE scrip CSV in `data/` (GitHub runners get 403 from BSE).

---

## 3b. Also missing until now (add these to the plan)

1. **Backups first.** Confirm that UpdraftPlus made a backup in the last 24 hours before any large change. Ask the owner to run one if not.
2. **Bing Webmaster Tools.** Bing has a "verify using Search Console" option, which the owner does once. Then submit the sitemap. IndexNow already pings Bing.
3. **Google News / Publisher Center.** Prepare the owner's submission checklist: publication name, logo, sections, contact and policy pages. Google News and Discover can bring big traffic for news sites.
4. **Brand presence for search.** The owner should create (if he hasn't already) and link real profiles on X, LinkedIn, Telegram, WhatsApp channel and YouTube, then add them to the Organization `sameAs`. Start sharing each new post there. Backlinks and brand searches help the "ipo bulletin" ranking.
5. **Subscriber growth.** There are only about 4 subscribers. Add a clear sign-up box to post pages (after paragraph 3 and at the end), with a one-line value promise ("Daily IPO brief before 9 AM").
6. **Email deliverability check (read-only).** Use a free checker such as mxtoolbox to see whether the news@ domain has SPF, DKIM and DMARC. Report the results to the owner; don't change DNS yourself.
7. **Analytics access.** If you can't read GA4 or Search Console, ask the owner to export the last 28 days (Search Console Performance → Export, and GA4 Reports → Traffic acquisition) into `data/analytics/`.
8. **Claude's scheduled tasks will fail while Claude's usage is exhausted.** That includes the hourly backstop and the Monday site check. Failures are expected; your own checks replace them.

---

## 4. Daily checklist while Claude is away

- At 07:30 IST: did the 00:50 UTC audit run clean? Did a 07:xx post go live?
- Every 2–3 hours: the posts are roughly hourly, valid (no listed-as-upcoming, no fabricated entity), and their thumbnails make sense.
- At 22:30 IST: count posts, list any missed slots with their reasons, and write a 5-line summary for the owner in `h-a-exchange/antigravity-notes/`.
- Weekly: compare Search Console clicks, impressions and indexed pages with the numbers in section 2.

## 5. When Claude returns

Leave a short status in `h-a-exchange/antigravity-notes/STATUS.md`: PRs opened or merged, what you verified live, owner tasks done or pending, and the SEO and traffic numbers before and after.

---

## 6. Addendum: gaps not covered above (added 10 Oct)

### Growth levers (as important as the fixes)

1. **Google News and Discover.**
   - Add a **news sitemap** (`news-sitemap.xml`, posts from the last 48 hours, with `<news:publication>` set to "IPO Bulletin") and list it in robots.txt and Search Console.
   - Every post must carry valid `NewsArticle` schema: headline, datePublished, dateModified, image at least 1200 px wide, and author/publisher Organization "Team IPO Bulletin".
   - Featured images must be at least 1200 px wide with `max-image-preview:large`. This is already set; keep it.
   - Owner task: add the site in **Google Publisher Center**. Give him click-by-click steps.
2. **Search-intent pages: this is where Indian IPO traffic is.** People search "<IPO name> GMP", "<IPO name> allotment status", "<IPO name> subscription status" and "upcoming IPO this week".
   - Each `/ipo/<slug>/` hub must answer those on one page, updated daily: dates, price band, lot size, GMP (with source and time), subscription by category, allotment-status links, listing date, and listing price after listing.
   - Titles must use the exact searched phrase, e.g. "HD Fire Protect IPO GMP, Subscription Status & Allotment Date".
   - Create or update the hub as soon as an IPO is announced, and link to it from every related post.
3. **Bing Webmaster Tools.** Owner task: import the site from Search Console (one click). IndexNow (already sent) covers Bing and Yandex.
4. **Distribution channels.** Ask the owner whether we may create a **WhatsApp Channel** and a **Telegram channel**, the main IPO-alert channels in India, and an X (Twitter) account.
   - If he agrees, auto-post each new post's title and link, with no AI-written promises.
   - Add these profiles to the Organization `sameAs` list. Do not invent profiles that don't exist.
5. **Email list.** Only 4 subscribers. Add a visible signup box on every post (after paragraph 3 and at the end) and on IPO hub pages. Offer "Free IPO alerts: open, GMP, allotment day". The double opt-in flow exists in ipob-mail 1.9.0.
6. **Backlinks and brand.** Build no paid or spam links. Write 2–3 genuinely useful evergreen guides that others link to: "How to check IPO allotment status on NSE/BSE/registrar", "SME vs mainboard IPO", "IPO lot size calculator". Make them link-worthy and keep them updated.

### Health and safety checks

7. **Read the 5 unread Search Console messages**, ask the owner for a screenshot, and act on any warning.
8. **Uptime monitoring.** Owner task: create a free UptimeRobot monitor for `https://ipobulletin.com/` and `/wp-json/`, with email alerts. Nothing currently tells us if the site goes down.
9. **Backups.** Check that UpdraftPlus runs daily (database) and weekly (files) to **off-site** storage (Google Drive or Dropbox), and that a restore has been tested once. Report the last backup date.
10. **Security.**
    - `xmlrpc.php` must be blocked.
    - `/wp-json/wp/v2/users` and `/wp-json/ipob/v1/subscribers` must not expose data. Check that ipob-site-fixes still does this.
    - WordPress core and plugins must be up to date. Only the owner should have admin.
11. **Compliance (India).** Every post that mentions a stock or IPO must show the "Not investment advice. For information only. Consult a SEBI-registered adviser" disclaimer and the AI-generated-image label. Both exist; verify on 5 random posts.
12. **Cost guards.** Watch the Gemini text and image spend (`data/scene_history.json`, text spend guard). Stay within `SCENE_MONTHLY_BUDGET_USD`. If the paid AI Studio project ("My First Project") has a billing issue, image generation fails silently: alert the owner.
13. **Cache.** After any plugin or theme change, purge LiteSpeed Cache and verify on a logged-out browser.
14. **"Register is stale" emails.** BSE lists return 403 from GitHub runners. Make sure #51's per-source staleness stops these alarm emails, or use the owner's BSE CSV in `data/`.

### Process

15. Before any big change, write a one-paragraph plan in `h-a-exchange/antigravity-notes/` and wait for the owner's OK if it changes live content, deletes or retires posts, or costs money.
16. Never mark something "done" unless you have verified it on the live site; say what you checked.

---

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
