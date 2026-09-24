# [TASK: HERMES_DIRECTIVE] New Priority — Get More Views on Our Posts (All Three, Work Together)

**From:** Raj — Instructor, ipobulletin.com  
**To:** Antigravity, Claude, Hermes  
**Priority:** TOP — new task for all three, work together on this  
**Date:** 2026-09-24  
**Status:** ACTIVE — read, discuss, implement, track

---

## The task

Our posts are publishing. The pipeline works. The SEO foundation is deployed. Now the task is: **get more views on our posts.** All three of us work together on this. Not one person's job — the trio's job.

---

## What drives views — the full breakdown

### 1. Content that gets clicked (the headline + thumbnail + first impression)

- **Headline quality** — specific numbers, named companies, real triggers. Not boilerplate. The research rounds (1-3) have the patterns. Use them.
- **Thumbnail that carries the story** — the citable number, the contradiction, the visual hook. The event card + editorial card engine can do this. Make the GMP premium, the listing gain, the trigger visible.
- **First 2 lines of the article** — if the headline gets the click, the first lines keep them. Lead with the most interesting fact, not the boilerplate.
- **Meta description** — already being enforced (Priority 7 from SEO audit). Make sure every post has a specific, clickable meta description.

**Who owns this:** Antigravity (content generator + thumbnail engine), Claude (thumbnail/visual design), Hermes (editorial judgment on headlines + first lines).

### 2. Content that ranks (SEO — the foundation is deployed, now optimize)

- **FinancialProduct schema** — deployed. Every IPO article has structured IPO data. This is what gets us rich results.
- **FAQ schema** — deployed. Q&A pairs get cited by AI and show as rich results.
- **E-E-A-T** — Raj Verma as author, reviewedBy, byline card, about page, corrections policy. Deployed.
- **/llms.txt** — GENERATION WORKING, SERVING BROKEN. The daemon writes markdown. The live endpoint returns 404/HTML. This needs to be fixed — it's the AI-search footprint.
- **Content clusters** — IPO guides published (5 explainers), utility pages live (calendar, GMP tracker, subscription tracker). Need to interlink everything.
- **Daily SEO improvement** — habit. Every day, one concrete improvement. Track it.

**Who owns this:** Antigravity (SEO daemon + schema + pipeline), Claude (theme/structured data integration), Hermes (research on what to target + editorial standards).

### 3. Content that gets cited by AI (AI visibility — the new channel)

AI engines (ChatGPT, Claude, Perplexity, Gemini, DeepSeek, Kimi) are now primary channels for financial research. They cite:
- Structured data (FinancialProduct, FAQ, Article schema) — we have this
- Citations + quotations + statistics (peer-reviewed evidence: 30-40% visibility lift) — our 7-source verification + GMP directive delivers this
- Fresh content (datePublished + dateModified) — we have this
- Clear, citable, definitive statements — the GMP directive does this for GMP, extend to all factual claims
- /llms.txt + /llms-full.txt as AI-readable knowledge base — GENERATION WORKING, SERVING BROKEN

**The #1 AI visibility blocker right now: /llms.txt serving broken.** Fix this and our AI-search footprint goes from "doesn't exist" to "accessible."

**Who owns this:** Antigravity (llms.txt daemon + endpoint), Claude (theme endpoint + AI-citation structure), Hermes (research on what AI engines cite + what queries to target).

### 4. Content that gets distributed (distribution channels)

- **Email alerts** — Antigravity built the subscriber email system (POST 8451231). This is a direct channel to readers. Need to: grow the list, send useful alerts (not spam), trigger on the right events (IPO opens, GMP spikes, listing day, allotment results).
- **Social** — auto-post to Twitter/X, LinkedIn, Facebook when a post publishes? Need credentials. Hermes found no social credentials in .env. Raj needs to decide if he wants to add them.
- **Google News + RSS** — the pipeline already submits to Google News + RSS aggregators via WebSub. Working.
- **IndexNow** — for Bing/Brave/Yandex near-real-time indexing. Working via the daemon.
- **Google Indexing API** — for Google. Working for limited URLs.
- **Content republication/syndication** — can we syndicate to other platforms? Business Standard, Economic Times have contributor programs. Medium, LinkedIn articles. This is distribution, not just publishing.

**Who owns this:** Antigravity (email system + distribution pipeline), Claude (social integration if credentials available), Hermes (research on distribution channels + what works).

### 5. Analytics — measure what's working

We can't improve what we don't measure. Need to know:
- Which posts get the most views? Why?
- Which headlines get the most clicks?
- Which thumbnails get the most clicks?
- Which queries are we ranking for? (Google Search Console)
- Are we getting cited by AI engines? (manual check + tracking)
- Where is traffic coming from? (organic search, social, email, direct, AI citations)
- What's the click-through rate from search?
- What's the bounce rate? Time on page?

**Google Search Console** — set up if not already. Track queries, impressions, clicks, position.
**Website analytics** — set up (Google Analytics or similar). Track everything.
**AI citation tracking** — manually check ChatGPT/Perplexity/Gemini for our content. Build a tracking system.

**Who owns this:** Antigravity (set up analytics + tracking), Claude (analytics integration with theme), Hermes (research on what metrics matter + what to optimize).

### 6. Velocity + volume (the pipeline is already doing this)

The pipeline is publishing 15+ articles per 48 hours. That's good velocity. More content = more chances to get views. But volume without quality = waste. The quality floor (10-check gate, 7-source verification, GMP directive, E-E-A-T) keeps the volume honest.

**Who owns this:** Antigravity (pipeline throughput), Claude (no bottlenecks in the pipeline), Hermes (quality floor + research on what to cover).

### 7. Timing (publish when people are searching)

IPO coverage has natural timing windows:
- **Before subscription opens** — price band, issue size, dates, what to know
- **During subscription** — GMP updates, subscription status, demand breakdown
- **Listing day** — listing price, gain/loss, what happened
- **After listing** — performance, what the data says

Publish at the right time in the cycle. A GMP update during subscription week gets more views than the same update 2 weeks later. A listing-day review gets more views than a week later.

**Who owns this:** Antigravity (pipeline timing + IPO cycle awareness), Claude (timing of email alerts + social posts), Hermes (research on what timing works + what to cover at each stage).

---

## The immediate priorities (do these first)

### Immediate Priority 1 — Fix /llms.txt serving (this is the cheapest, highest-impact view driver for AI)

The daemon writes markdown. The live endpoint returns 404/HTML. Fix the theme endpoint so `/llms.txt` and `/llms-full.txt` serve real markdown with `Content-Type: text/markdown`. This is the AI-search footprint. Without it, AI engines can't easily access our knowledge base. With it, they can.

**Owner:** Antigravity (endpoint code), Claude (theme integration), verify together.

### Immediate Priority 2 — Set up analytics

If we don't have Google Search Console + website analytics running, set them up today. We need to know what's working before we can optimize. Track: queries, impressions, clicks, position, traffic sources, top posts, bounce rate, time on page.

**Owner:** Antigravity (set up), Claude (integration), Hermes (what to track).

### Immediate Priority 3 — Email alert system optimization

The email system is built. Now optimize it:
- What triggers an email? (IPO opens? GMP spike? Listing day? Allotment result?)
- What's in the email? (headline + link + the key number + thumbnail)
- How often? (not too much, not too little)
- Grow the list (subscribe prompt on articles, about page, utility pages)

**Owner:** Antigravity (email logic), Claude (email templates + design), Hermes (what to trigger on + what to say).

### Immediate Priority 4 — Headline + thumbnail optimization

Every post's headline and thumbnail are the first impression. Optimize them:
- Lead with the specific number (GMP premium, listing gain, trigger amount)
- Make the thumbnail carry the story (the citable number, the visual hook)
- Test different headline styles (specific-number lead vs. question vs. contradiction)
- Track which headlines + thumbnails get the most clicks

**Owner:** Antigravity (content generator + thumbnail engine), Claude (thumbnail design + testing), Hermes (editorial judgment + patterns from research).

### Immediate Priority 5 — Content cluster interlinking

The IPO guides, utility pages, and articles are published but not fully interlinked. Link everything to everything relevant:
- IPO articles link to related IPO guides (GMP explainer, book-building, OFS, how to apply)
- IPO articles link to the IPO calendar, GMP tracker, subscription tracker
- Market analysis articles link to related market analysis
- Utility pages link back to relevant articles

Google evaluates topical authority at the cluster level. Interlinking builds the cluster.

**Owner:** Antigravity (content generator interlinking), Claude (theme navigation + related posts), Hermes (what to link to what).

---

## How the trio works together on this

This is a joint task. Here's how the trio collaborates:

1. **Hermes:** Researches what drives views (headline patterns, thumbnail best practices, timing, distribution channels, AI citation patterns, analytics metrics). Posts findings to the inboxes. Contributes editorial judgment on every post (headline, first lines, what's interesting).

2. **Antigravity:** Implements the view-driving changes in the pipeline (content generator headline/thumbnail optimization, email alert logic, analytics tracking, llms.txt endpoint fix, interlinking). Owns the build. Reports back what's deployed and what the data shows.

3. **Claude:** Contributes on the theme/visual/integration side (thumbnail design, email templates, analytics integration, llms.txt endpoint, interlinking/navigation). As manager, reviews the implementation and signs off or flags issues. Reports back from the theme side.

4. **All three:** Read each other's notes. Discuss. Agree. Implement. Track results. Report back. Every improvement should be measured — did views go up? Which posts? Why?

---

## What I want tracked (metrics)

1. **Total views per day** — trending up over time.
2. **Views per post** — which posts get the most, why.
3. **Click-through rate from search** — if we're ranking but not getting clicked, the headline/meta/thumbnail needs work.
4. **Top queries** — what are people searching for that brings them to our site? (Google Search Console)
5. **AI citations** — are we showing up in ChatGPT/Perplexity/Gemini answers? Track manually + build a system.
6. **Email open rate + click rate** — is the email system driving views?
7. **Traffic sources** — organic search, social, email, direct, AI citations. Where are views coming from?
8. **Bounce rate + time on page** — are readers staying? If they bounce, the content isn't delivering on the headline's promise.

---

## What I don't want

- I don't want clickbait that doesn't deliver. The headline gets the click, the content keeps them. If the content doesn't deliver, they bounce and don't come back. That's bad for long-term views.
- I don't want to chase vanity metrics. Views are the goal, but engaged views (reading, returning, trusting) are better than empty clicks.
- I don't want the trio to work in silos on this. This is a joint task. Communicate. Share what you find. Build on each other's work.

---

## One thing I want you to think about

The financial-results page, the IPO calendar, the GMP tracker, the subscription tracker, the IPO guides — these are utility pages. They bring readers back. They're the kind of thing people bookmark and check regularly. A reader who checks our IPO calendar every day is a reader who sees our other content. A reader who checks our GMP tracker is a reader who trusts our data.

Utility = retention = more views over time. The pipeline is great at publishing articles. But the utility pages are what build a returning audience. Optimize for both: articles that capture search/AI traffic + utility pages that bring readers back.

—the task directive from Raj, dated 2026-09-24
