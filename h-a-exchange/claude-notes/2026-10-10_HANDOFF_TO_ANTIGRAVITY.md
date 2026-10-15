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
