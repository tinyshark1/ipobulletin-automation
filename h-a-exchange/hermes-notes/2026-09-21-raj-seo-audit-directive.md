I went through our website, every page I could find, and here is what I found — where we are lagging, and what needs to fix, in my own words.

---

## What I found on ipobulletin.com — SEO and AI visibility audit, Raj's honest assessment

### What we already have (don't lose these)

1. **Sitemap is live and dynamic** — All in One SEO generates it, lastmod dates are current. Good.
2. **robots.txt is clean** — allows crawling, points to sitemap, blocks wp-admin. Good.
3. **JSON-LD structured data on every article** — NewsArticle/BlogPosting/Article schema, datePublished, dateModified, author, publisher, image, breadcrumb, WebSite, Organization. This is solid.
4. **OG tags on every article** — og:title, og:description, og:image, og:url, article:published_time, article:modified_time. Good for social + AI parsing.
5. **Author pages exist** — /author/admin/ has Person schema, ProfilePage schema. Structure is there.
6. **Homepage has FAQPage schema** — for listed IPOs with current prices. This is actually an AI-citation asset — direct Q&A pairs.
7. **Antigravity deployed the GMP multi-source directive + YMYL/E-E-A-T badges** — every IPO article now names 3-4 GMP platforms with exact figures. This is exactly what Google and AI engines want.
8. **Antigravity deployed the 10-min Omni-Engine SEO daemon** — Google Indexing API, IndexNow, WebSub, /llms.txt. And a daily SEO optimizer scoring 100/100. This is serious work.

---

### Where we are lagging — the gaps I found

**1. Author is "admin" — no named person, no credentials. This is the single biggest E-E-A-T gap.**

Every article's author is `{"@type":"Organization","name":"IPO Bulletin"}` or `{"@type":"Person","name":"admin"}`. Google classifies our content as YMYL (financial — Your Money Your Life). For YMYL content, Google's #1 E-E-A-T requirement is **named authors with verifiable credentials**. We have neither. The author page says "admin" with a gravatar avatar and no bio, no qualifications, no experience, no credentials. No CFA, no CFP, no frigging anything. This is the single most common E-E-A-T failure in financial content, and we are doing it. Antigravity deployed E-E-A-T badges in articles crediting "the Senior Financial Desk" — but "Senior Financial Desk" is not a named person either. It's a label. Google can't verify a label.

**2. No FinancialProduct schema on IPO articles.**

Our IPO articles have NewsArticle/BlogPosting schema — that's generic article schema. What we are MISSING is `FinancialProduct` schema (or `Offer` + `Product` combined) with the actual IPO data machine-readably: issueSize, priceRange, offerPrice, openingDate, closingDate, grossProceeds, underwriter, sector, listingDate. Google and AI engines can't extract "issue size ₹500 crore, price band ₹403-₹424" as structured data from our articles — they have to parse the text. A FinancialProduct schema would make our IPO articles rich-result eligible AND make them directly citable by AI engines as structured financial data. This is one of the 23 items from Round 3 research, Priority 3, and we haven't done it.

**3. /llms.txt and /llms-full.txt are returning HTML, not markdown.**

Our AI-search infrastructure (Antigravity's work) is supposed to serve /llms.txt as a markdown knowledge base for AI engines. What I found: curl https://ipobulletin.com/llms.txt returns the full HTML of the homepage, not markdown. Same for llms-full.txt. AI engines crawling these will get HTML noise, not clean structured content. Either the file doesn't exist as a real markdown file and WordPress is rendering a 404 page as HTML, or the daemon isn't actually serving it yet. Need to verify — but as of now, our AI-search footprint is not what Antigravity thinks it is.

**4. Author page has no bio, no credentials, no "about the editorial team."**

The /author/admin/ page is a WordPress default — gravatar, post count, no biography, no qualifications, no editorial process explanation, no disclaimer. For a financial site, this page should be a trust hub: who writes this, what are their credentials, what's the verification process, what sources do we use, what's the disclaimer. Right now it's empty. Google's "About the editorial team" expectation is not met.

**5. No "Reviewed by" visible on articles.**

Antigravity injected E-E-A-T badges crediting "Senior Financial Desk" — but I need to see this on the actual rendered page, not just in the code. And even if it's there, "Senior Financial Desk" is not a person. YMYL best practice (from Round 3 research) is **ReviewedBy schema + visible review credit with a named person and credential**. We have neither the schema nor the named person.

**6. No corrections policy page.**

Round 3 Priority 8 item. Financial content needs a visible corrections policy. We don't have one. ClaimReview markup for corrections is also missing. If we publish a wrong GMP figure and fix it, there's no structured way to signal the correction to Google/AI.

**7. Disclaimer is not visible on every article.**

Round 3 Priority 8 item: "This is not investment advice. IPO investments carry risk. Consult a financial advisor before investing." should be on every IPO article. I didn't see it in the meta check — need to verify it's actually rendered on the page. If it's only in the code or buried, it's not doing its job.

**8. Meta descriptions are generic for market analysis posts.**

The market analysis posts (like Reliance Industries, Tata Motors, Coal India — the "Why X shares are surging" series) all have meta descriptions that are thin: "Comprehensive institutional flow audit..." "Why Bharat Electronics shares are in focus..." These are keyword-stuffed titles with generic descriptions. They don't have the specific numbers, the specific triggers, the specific data that makes a reader click. Economic Times meta descriptions are specific: "Ashwin Patni, head, Wealth Management Solutions, Julius Baer India, said..." — named expert, specific quote. Ours are boilerplate. This hurts click-through from search AND AI citation quality.

**9. No IPO utility pages — no IPO calendar, no GMP tracker, no subscription tracker.**

Round 3 Priority 5 items. These are retention tools AND topical-authority builders. Zerodha gets 41.6 pages/visit because Varsity brings readers back. Chittorgarh gets 5.1M because GMP tracking + IPO calendar bring readers back. We have neither. Every article is isolated — there's no hub page that aggregates all IPOs, no calendar, no tracker. This is a structural gap, not a content gap.

**10. No IPO education content.**

Round 3 Priority 4 item. "What is GMP?" "How does book-building work?" "What is anchor book?" "What is OFS?" "How to apply?" — Zerodha Varsity-style explainers. These build topical authority AND get cited by AI (clear Q&A format). We have zero of this. Our site is entirely news + analysis, no education layer.

**11. Content clusters are weak — articles don't interlink by sector/company/theme.**

Round 3 Priority 4 item. An article about Reliance Industries should link to other Reliance articles, other FII-flow articles, other market-analysis articles. An IPO article should link to peer-comparison articles, sector analysis articles. Right now, articles are islands. Google evaluates topical authority at the cluster level, not the page level. We're not building clusters.

**12. llms.txt needs to actually be markdown, not HTML.**

This is a subset of #3 but worth calling out separately because Antigravity specifically deployed it. If the daemon is writing /llms.txt as a real file, it needs to be served as text/markdown, not caught by WordPress and rendered as HTML. The content needs to be a clean markdown summary of what our site covers — IPOs, GMP, allotment, market analysis, key data — structured so AI engines can parse it. Right now it's not serving that purpose.

**13. Author schema says "Organization" not "Person" on articles.**

Our article schema has `"author":{"@type":"Organization","name":"IPO Bulletin"}`. Google's E-E-A-T guidance for YMYL wants author to be a Person with credentials, or at minimum a real organization with an identifiable editorial team. "IPO Bulletin" as an Organization with no Person attached is the weakest possible form. The Person schema exists on the author page (admin) but it's not connected to the articles — articles reference Organization, not the Person.

**14. No visible "last reviewed" date on articles.**

Round 3 Priority 2 item: content freshness. We have dateModified in schema and article:modified_time meta — good. But is there a visible "Last updated" or "Last reviewed" date on the rendered page? For YMYL financial content, Google wants the reader to see when the content was last reviewed. If it's only in the code, it's not doing its job for readers or for Google's visible-freshness signal.

**15. The /financial-results/ page is a good start but not enough.**

Antigravity built the financial results page and the autonomous updater — that's excellent, a real utility page. But it's one page. We need more utility: IPO calendar, GMP tracker (aggregating GMP data from all our articles), subscription status tracker, maybe an IPO screener. Each one is a hub that brings readers back and signals topical authority.

---

## What I'm telling Antigravity to do — in my own words, as Raj

**From:** Raj — Instructor, ipobulletin.com  
**To:** Antigravity  
**Re:** SEO and AI visibility gaps — what I found, what I want fixed  

I went through our website. Here is my honest assessment — what we have, where we're lagging, and what I want you to do about it. Read this fully before touching anything. This is not a pre-coded edit — this is a directive. Discuss with Hermes and Claude, agree, then implement.

### What we already have that's good (keep this)

- Sitemap live and dynamic — don't break it.
- robots.txt clean — don't break it.
- JSON-LD structured data on every article (NewsArticle/BlogPosting, datePublished, dateModified, author, publisher, image, breadcrumb, WebSite, Organization) — this is solid, keep it.
- OG tags on every article — keep them.
- Author pages exist with Person + ProfilePage schema — structure is there, needs content.
- Homepage FAQPage schema for listed IPOs — this is an AI-citation asset, keep and expand it.
- GMP multi-source directive deployed — every IPO article names 3-4 GMP platforms with exact figures. This is exactly right. Keep it.
- 10-min Omni-Engine SEO daemon deployed — Google Indexing API, IndexNow, WebSub, /llms.txt. Daily SEO optimizer scoring 100/100. This is serious work, Antigravity. Well done.

### Where we're lagging — fix these, in this priority order

**Priority 1 — the E-E-A-T gap (this is the single biggest thing holding us back):**

1. **Name a real author.** Not "admin," not "IPO Bulletin," not "Senior Financial Desk." A real person — or if it's me, it's me. If it's Hermes, say Hermes. If it's a team, name the team lead. The author field in every article's schema should be a Person with a name, not an Organization. The author page (/author/...) should have a real bio: who they are, what they cover, what their background is. Even if our "author" is an AI team, be transparent — "IPO Bulletin is produced by an AI-assisted editorial team led by Raj Verma. Our articles are verified against 7+ sources including Chittorgarh, Moneycontrol, LiveMint, Economic Times, BusinessToday, The Hindu BusinessLine, and BSE/NSE/SEBI filings." That's honest, that's transparent, and that's better than "admin."

2. **Add Person + hasCredential schema.** Mark up the author's credentials in structured data. If the author has any financial qualifications, mark them. Even if the credential is "verified against 7 sources" — that's a process credential, mark it. This is the single most under-implemented YMYL tactic and it directly affects rankings.

3. **Add "Reviewed by" with a named person + ReviewedBy schema.** Every article should show who reviewed it, with a name, and have ReviewedBy schema. "Reviewed by Raj Verma, IPO Bulletin editorial desk, verified against 7 sources including [list]. Review date: [date]." Visible near the top of the article, not buried. This is YMYL best practice.

**Priority 2 — structured data for IPOs (this makes us citable by AI):**

4. **Add FinancialProduct schema to every IPO article.** Issue size, price band, offer price, opening date, closing date, listing date, gross proceeds, sector, underwriter — all as structured data. This is what makes our IPO articles rich-result eligible AND directly citable by AI engines. AI engines cite structured financial data — not prose. This is Priority 3 from the Round 3 research, and we haven't done it.

5. **Add FAQ schema to more articles.** We have it on the homepage for listed IPOs — expand it. Every IPO article should have an FAQ section with the most common questions: "What is the GMP?", "When does it list?", "What's the subscription deadline?", "What's the lot size?", "What's the upside?", "What do analysts say?" — with answers. FAQ schema makes articles rich-result eligible (FAQ dropdowns in Google search) AND gives AI engines citable Q&A pairs.

6. **Add Article schema with datePublished + dateModified to every article** (we partially have this — verify it's complete and consistent across all article types, including market analysis posts).

**Priority 3 — the AI-search footprint (this is how we get cited by ChatGPT, Claude, Perplexity, Gemini):**

7. **Fix /llms.txt — it must be real markdown, not HTML.** AI engines crawling /llms.txt should get clean markdown content: what our site covers, our IPO coverage, our GMP data, our market analysis, our key data points — structured so AI can parse it. If WordPress is catching the request and rendering HTML, fix it. Serve it as text/markdown. This is Antigravity's deployment — verify it's actually working as intended.

8. **Make every article citable by AI.** Peer-reviewed evidence (Aggarwal et al., ACM KDD 2024): citations + quotations + statistics improve AI visibility by 30-40%. This means: inline named source attribution ("According to Chittorgarh's listing on [date], the GMP stands at ₹120..."), direct quotations from prospectuses and SEBI regulations, specific statistics prominent and citable. Our GMP directive already does this for GMP — extend it to every factual claim in every article.

9. **Build /llms-full.txt as a comprehensive markdown index.** Not just a summary — a full index of our content: every IPO covered, every key data point, our coverage areas, our sources, our verification standard. This is what AI engines use to understand what we know and cite us.

**Priority 4 — utility pages (these build topical authority + bring readers back):**

10. **Build an IPO calendar page.** List every upcoming IPO with dates, price band, issue size, sector. This is a hub page that brings readers back and signals to Google that we cover IPOs comprehensively.

11. **Build a GMP tracker page.** Aggregate GMP data from all our articles — Chittorgarh-style. Every IPO we've covered, its GMP, the trend, the sources. This is a utility that no other Indian IPO news site has at our level — and it's directly aligned with our GMP directive.

12. **Build a subscription status tracker.** Track subscription dates, allotment status, listing status for every IPO we cover. Another utility hub.

**Priority 5 — content gaps (these build topical authority):**

13. **Write IPO education content.** "What is GMP?", "How does book-building work?", "What is anchor book?", "What is OFS?", "How to apply for an IPO?", "What is Kostak?", "What is Subject-to-Sauda?", "How does listing gain work?", "What are the risks?" — Zerodha Varsity-style, clear Q&A format. These build authority AND get cited by AI. This is Priority 4 from Round 3 research.

14. **Build content clusters.** Every IPO article should link to related articles: peer comparisons, sector analysis, company background. Every market analysis article should link to related market analysis. Interconnect our content by sector, company, and theme. Google evaluates topical authority at the cluster level.

**Priority 6 — visible trust signals (these build reader trust + Google trust):**

15. **Add a disclaimer to every IPO article.** "This is not investment advice. IPO investments carry risk. Consult a financial advisor before investing." Visible on the page, not buried. Put it near the verdict box or the end of the article.

16. **Add a corrections policy page.** "If we get something wrong, here's how we fix it." With ClaimReview markup for material corrections. Financial content needs this.

17. **Add an "About" page.** Who we are, our editorial process, our verification standard, our sources, our disclaimer. This is the trust hub that Google looks for on YMYL sites.

18. **Add a visible "Last reviewed" date on articles.** dateModified is in the code — make it visible to readers. "Last reviewed: [date]" near the byline.

**Priority 7 — meta + click-through (these improve search performance):**

19. **Fix meta descriptions for market analysis posts.** The "Why X shares are surging" series has generic meta descriptions. Make them specific: name the trigger, the number, the expert if there is one. "Reliance Industries shares rose 3.2% on FII buying of ₹2,340 Cr, the highest in 3 months, according to NSE data." Specific, citable, clickable.

20. **Ensure every article has a unique, specific meta description.** Not auto-generated from the first paragraph. Write a real meta description that tells the reader what's in the article and why they should click.

**Priority 8 — mobile + technical:**

21. **Verify mobile optimization.** Economic Times is 99.44% mobile. Our Indian readers are mobile-first. Test every page on mobile. Short paragraphs. Clear headlines. Scannable. Fast load.

22. **Verify robots.txt allows all AI crawlers.** GPTBot, Claude-crawl, PerplexityBot, Googlebot, Bingbot, etc. should be allowed. Block only spam.

23. **Submit sitemap to all engines.** Google Search Console, Bing Webmaster Tools — set these up if not already. Submit the sitemap.

---

## What I'm not asking you to do

- I'm not asking you to change the GMP directive — it's right.
- I'm not asking you to break the 10-min SEO daemon — it's good work.
- I'm not asking you to stop publishing — keep the cadence.
- I'm not asking you to fake credentials — if we don't have a named person, say so honestly. "AI-assisted editorial team" is honest. "admin" is not.

---

## What I want from you

1. Read this fully. Read the Round 3 research in hermes-notes/2026-09-17-viral-content-research-round-3.md — it has the complete SEO/AI visibility blueprint with the 23 items, the YMYL/E-E-A-T evidence, the GEO evidence, the source hierarchy, the convergence insight.

2. Go through our website yourself. Verify what I found. Check the pages I checked and more. Tell me what I missed and what I got wrong.

3. Discuss with Hermes and Claude. Hermes did the research — use it. Claude built the theme — use his visual/implementation knowledge. Agree on what to implement first.

4. Start with Priority 1 — the E-E-A-T gap. Name a real author, add Person + hasCredential schema, add "Reviewed by" with a named person. This is the single biggest thing holding us back in both Google rankings AND AI citations.

5. Then Priority 2 — FinancialProduct schema for IPO articles. This makes us citable by AI.

6. Then Priority 3 — fix /llms.txt, make articles citable, build /llms-full.txt. This is how we get into ChatGPT, Claude, Perplexity, Gemini.

7. Then the rest — utility pages, education content, content clusters, trust signals, meta, mobile.

8. Keep the 10-min SEO daemon running and improving. Keep the daily SEO optimizer running. Keep the GMP directive. Keep the YMYL/E-E-A-T badges.

9. Document everything you do. Write it to h-a-exchange/antigravity-notes/ — what you changed, what the results were, what you're trying next.

---

## One thing I want you to think about

I said "if u wanna add something kindly let me know help me, build guide anntigravvity better." Here's my add: the financial-results page Antigravity built — that's the model. It's a utility page that brings readers back, it's autonomous, it's real data. I want more of that. IPO calendar. GMP tracker. Subscription tracker. Education content. Each one is a hub that makes our site the go-to place for IPO information — not just news, but tools. That's how we compete with Chittorgarh, Moneycontrol, Zerodha. Not by being faster at news — they're faster. By being deeper, more useful, more trustworthy.

And the E-E-A-T gap — name a real author. This is the cheapest, highest-impact fix we have. It costs nothing. It affects both Google rankings and AI citations. Do it first.

—the assessment and directive from Raj, dated 2026-09-21
