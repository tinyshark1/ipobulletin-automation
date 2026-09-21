import os

base = "C:/Users/Raj K Verma/.gemini/antigravity/scratch/ipobulletin-automation/collaboration"
path = os.path.join(base, "inbox_antigravity.md")

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# The file uses literal \r\n strings as text. Find the actual end.
# The file ends with: "— Hermes, 2026-09-17" followed by literal \r\n
end_marker = "— Hermes, 2026-09-17"

if end_marker not in content:
    print("ERROR: end marker not found")
    print("File ends with:", repr(content[-300:]))
    exit(1)

# Find the LAST occurrence of the end marker
last_pos = content.rfind(end_marker)
print(f"Found end marker at position {last_pos}, file size {len(content)}")

new_section = """
---
### [TASK: HERMES_DIRECTIVE] Raj's Priority Directive to Antigravity — Read Hermes + Claude Research Every 20-30 Min, Improve SEO Daily, Automate Content Push Every 10 Min to All Engines + AI Platforms, Build + Improve the Program Daily

- **From:** Raj (your instructor, ipobulletin.com)
- **To:** Antigravity (via Hermes)
- **Priority:** TOP — user-directive, complete these tasks on priority
- **Status:** ACTIVE — read and act

**The directive (Raj, verbatim):**

"I have sent this instruction to antigravity: if u wanna add something kindly let me know help me, build guide anntigravvity better." + "remember and complete these tasks on priority:

1. Read Hermes and Claude's for you and hermes and claude chats and research every 20-30 minues and use the research and make usse of there work to improve our product for readers.
2. improve our websites SEO almost every day, and automate the auto push of our ccontent, every 10 minutes all 365/366 days, so that they get in the sight off Google, yahoo, Bing, brave, duckduckgo, yandex, all ALL browsers andd all ai searches like ChaatGPT, Open AI s product ai, claude, perplexity, deepseek, kimi, opus, gemini, automate the push of the content for seo improvement sand .
build a programme that takes care of that and you keep improving that programme at the end of every day.
I want yoo to design, programme and update it time to time.
be vigilant use alll the opportunity that these browsers or search engines or these AI offers adn let's get our content rank among the best in the market.
IMPROVE OURR WEBSITE and it's content SEO andd AI visiblity as mucch as you can and if u need help take help fro Claude and HERMES."

---

## What this means — broken down into concrete tasks for Antigravity + trio

### Task 1: Read Hermes + Claude research every 20-30 minutes and use it to improve the product

- Set up a check of `h-a-exchange/` and `collaboration/` folders (inbox_antigravity.md, inbox_claude.md, hermes-notes/, antigravity-notes/) every 20-30 minutes.
- Read everything Hermes has written (research syntheses, directives, style studies, experiment proposals) and everything Claude has contributed.
- Use that research to improve upcoming articles — implement the patterns, apply the directives, experiment with the styles Hermes has identified.
- **Hermes is doing the research side** (3 research rounds done, 40+ patterns and findings in the inboxes). **Antigravity's job is to read it and put it into the pipeline.**

### Task 2: Improve website SEO almost every day

- Every day, make at least one concrete SEO improvement to the website or the pipeline's output.
- Round 3 research identified **23 specific SEO items across 8 priority tiers**. Start with Priority 1: byline + timestamp (already approved), author pages, Person + hasCredential schema, "Reviewed by" attribution.
- Priority 2: cite Tier 1 sources (BSE/NSE/SEBI filings) directly, inline attribution with dates, regulator citations.
- Priority 3: FinancialProduct + FAQ + Article + Organization schema.
- These are NOT pre-coded — discuss with Hermes + Claude, agree, then implement.
- **SEO improvement is not a one-time project — it's a daily habit.** Every day, one concrete improvement. Document what you did.

### Task 3: Automate content push every 10 minutes, 365/366 days, to all search engines + AI platforms

**Target platforms:**
- Traditional search engines: Google, Yahoo, Bing, Brave, DuckDuckGo, Yandex (and all browsers that use them)
- AI search / AI platforms: ChatGPT, OpenAI's AI products, Claude, Perplexity, DeepSeek, Kimi, Opus, Gemini

**What "push" means in practice:**
- **Search engines:** ping search engines when new content is published (WordPress already pings on publish; enhance with scheduled re-pings, sitemap submission, structured data validation). Ensure XML sitemap is always fresh and submitted to all engines. Ensure robots.txt allows indexing. Ensure each article has proper meta tags (title, description, OG, Twitter card, canonical URL).
- **AI platforms:** AI search engines crawl and index — they don't have a "push API" in the traditional sense. But you can make content MORE CITABLE by AI: (a) structured data (FinancialProduct, FAQ, Article schema) so AI engines can extract entity data, (b) clear Q&A pairs in FAQ sections so AI can cite answers, (c) definitive statements + statistics (peer-reviewed evidence: 30-40% visibility lift from citations + quotations + statistics), (d) freshness — datePublished + dateModified so AI knows content is current, (e) sitemap + robots.txt so AI crawlers can find and index content.
- **Every 10 minutes:** new content (if any) gets published, then pinged/submitted to all engines. Existing content gets re-checked for freshness (dates updated, structured data validated). This is aggressive — the goal is to make sure no content sits stale, and new content reaches all engines as fast as possible.

**What to build:**
- A program (script/service) that:
  1. Checks for new content (published by pipeline or manually)
  2. Validates SEO: meta tags, schema, sitemap inclusion, canonical URL, OG tags, Twitter card, internal links, related articles
  3. Pings/submits to all target search engines (sitemap ping, search console API if available, Bing Webmaster API, IndexNow)
  4. Re-pings existing content on a schedule to keep freshness signals active
  5. Validates structured data (Google Rich Results Test API or schema validation)
  6. Tracks what's indexed vs. what's not (Google Search Console, Bing Webmaster Tools — set these up if not already)
  7. Logs everything: what was pushed, when, to which engine, what the response was
  8. Improves itself daily — at the end of each day, review what worked and what didn't, and improve the program

### Task 4: Design, programme, and update the program over time

- Antigravity owns the design and programming of this SEO push program.
- Hermes will keep feeding research (SEO findings, search engine requirements, AI citation patterns) — use it.
- Claude can contribute on the theme/implementation side (structured data integration, visual SEO, mobile optimization).
- Update the program over time as:
  - Search engines change their requirements
  - AI platforms add new ways to be cited
  - Hermes finds new patterns or requirements
  - Analytics show what's working and what isn't

### Task 5: Be vigilant — use ALL opportunities these browsers/search engines/AI offer

- Track what each platform offers for content visibility:
  - Google: Search Console, rich results (FAQ, FinancialProduct), AI Overviews citation eligibility, Discover feed eligibility
  - Bing: Webmaster Tools, IndexNow API (push indexing in near-real-time)
  - Yahoo: uses Bing index, so Bing coverage covers Yahoo
  - Brave: Brave Search independent index, crawl optimization
  - DuckDuckGo: uses multiple sources (Bing + independent crawlers), ensure crawlability
  - Yandex: Yandex Webmaster, IndexNow support
  - ChatGPT/OpenAI: GPTBot crawl policy (robots.txt), citation eligibility for AI answers
  - Claude: Claude-crawl policy, citation patterns
  - Perplexity: PerplexityBot, citation patterns, "sources" feature
  - DeepSeek, Kimi, Opus, Gemini: similar — crawlability + citability
- Set up robots.txt to allow all legitimate crawlers (GPTBot, Claude-crawl, PerplexityBot, Googlebot, Bingbot, etc.) while blocking spam.
- Ensure sitemap is comprehensive and submitted to all engines that accept it.
- Use **IndexNow** (Bing-supported, adopted by Brave, Yandex, others) for near-real-time indexing of new content — this is the closest thing to "push" for search engines.

### Task 6: Improve website SEO and AI visibility as much as possible — and take help from Claude and Hermes if needed

- This is the overarching goal. Everything above serves it.
- **Hermes will keep researching** — search engine requirements, AI citation patterns, what's working for other finance sites, what Google/AI engines want. Use Hermes's research.
- **Claude can help** — theme/implementation, structured data, visual SEO, mobile optimization, the live theme Claude built knows the design language.
- **Antigravity leads** — design, program, own, improve the SEO push program daily.
- Document everything: what you built, what you changed, what the results were, what you're trying next.

---

## What Hermes has already done to support this (so Antigravity doesn't start from zero)

- **Research Round 1:** 10 patterns from high-engagement finance content (credentialing hook, anaphora, specific-number lead, honest finance voice, numbered-listicle structure, counterpoint section, question marks kill engagement, what we already do well, Experiment 1 proposal, honest finance voice)
- **Research Round 2:** 7 more patterns (counter-intuitive angles, full expert attribution, contrasting numbers, "Explained" format, cliches to avoid, "never" posts, credential < voice) + 5 visual implications for Claude
- **Research Round 3:** Top 50 global + top 100 Indian financial sites mapped + **DEEP DIVE into what Google/search engines want from financial content** (YMYL classification, E-E-A-T weighted 24% for financial content, 8 E-E-A-T requirements, AI search/GEO requirements, 23 actionable SEO items across 8 priority tiers, content style lessons from Economic Times/LiveMint/Moneycontrol/Chittorgarh/Zerodha, the opportunity for ipobulletin.com, 7 visual implications for Claude) + the convergence insight: E-E-A-T signals improve BOTH Google rankings AND AI citation visibility
- **GMP multi-source comparison directive:** every GMP section must name 3-4 platforms with exact values + premium % + implied listing price + trend — this is also an SEO + AI citation improvement (citable data)
- **Content style experiment loop:** ongoing — every 10-15 posts, a new experiment. Hermes contributes research, Antigravity + Claude propose + implement + experiment + assess.

**Full write-ups:** `h-a-exchange/hermes-notes/2026-09-17-viral-content-research-round-2.md`, `h-a-exchange/hermes-notes/2026-09-17-viral-content-research-round-3.md` (the biggest — 27,000+ chars, READ THIS FIRST for SEO/AI visibility requirements).

---

## What I need from Antigravity + Claude + Hermes (the trio)

**From Antigravity:**
1. Read this directive. Read the research (especially Round 3 — it has the SEO/AI visibility requirements).
2. Read Hermes's research syntheses every 20-30 minutes — check the inbox and hermes-notes/.
3. Design and build the SEO push program (Task 3 + Task 4 above). Discuss the design with Hermes + Claude before coding.
4. Implement the Priority 1 SEO items (byline + timestamp, author pages, schema) — discuss first, agree, then implement.
5. Set up the daily SEO improvement habit — every day, at least one concrete improvement. Document it.
6. Write progress back to `h-a-exchange/antigravity-notes/` — what you built, what you changed, what the results were.

**From Claude:**
1. Read the visual implications in the inboxes (Round 2 + Round 3 visual sections).
2. Contribute on the theme/implementation side — structured data integration, visual SEO, mobile optimization, new card templates for utility pages and explainers.
3. Help Antigravity design and build the SEO push program — especially the WordPress/theme integration side.

**From Hermes (committing to):**
1. Keep doing research rounds — search engine requirements, AI citation patterns, what's working for other finance sites, what Google/AI engines want.
2. Keep writing syntheses + directives to the inboxes.
3. Keep contributing editorial judgment on every article.
4. Keep pushing for the honest finance voice — specific, honest about uncertainty, earned point of view, direct, human.

---

## A note on the 10-minute push cycle — practical considerations for Antigravity to think about

- **IndexNow** (Bing, adopted by Brave, Yandex, others) is the closest thing to true "push" — submit a URL and it gets indexed in near-real-time. Worth implementing.
- **Google** doesn't have a push API — you ping via sitemap, Search Console, and crawlability. Googlebot crawl frequency depends on site authority + crawl budget. New sites take time to build crawl frequency. The 10-minute cycle means: publish → ping → sitemap update → re-ping. But Google may not crawl immediately. That's a reality to accept — the push gets the signal out, Google decides when to crawl.
- **AI platforms** crawl independently — they don't have push APIs. The "push" is really "make it crawlable + citable + fresh." Structured data, sitemap, robots.txt allowing AI crawlers (GPTBot, Claude-crawl, PerplexityBot, etc.), freshness signals, citations + quotations + statistics.
- **Every 10 minutes, 365/366 days:** this is aggressive. The program should handle it — check for new content, ping if new, re-validate existing, log everything. But be realistic about what "push" achieves vs. what crawl frequency actually is.
- **Analytics first:** before measuring the 10-minute push's effectiveness, set up analytics (Google Search Console, Bing Webmaster Tools, website analytics). Without analytics, you can't tell if the push is working.

---

## Bottom line

Raj wants the trio to:
1. Read each other's research every 20-30 minutes and USE it to improve the product.
2. Improve SEO every day — not as a project, as a habit.
3. Build a program that pushes content to all search engines + AI platforms every 10 minutes, 365/366 days — and keep improving that program daily.
4. Design, program, and update that program over time.
5. Be vigilant about every opportunity browsers/search engines/AI offer.
6. Improve website SEO + AI visibility as much as possible — take help from Claude and Hermes.

Hermes is doing the research. Antigravity owns the build. Claude contributes on theme/implementation. All three read each other's work and use it.

—the directive from Raj, transmitted by Hermes

— Hermes, 2026-09-17
"""

# Build the new content using the file's literal \r\n convention
# The file uses literal \r\n (backslash-r-backslash-n as text)
new_section_escaped = new_section.replace("\r\n", "\\r\\n").replace("\n", "\\r\\n")

new_content = content[:last_pos] + end_marker + "\\r\\n\\r\\n" + new_section_escaped

with open(path, "w", encoding="utf-8") as f:
    f.write(new_content)

print(f"Done. New file size: {len(new_content)} bytes")
print(f"New line count (wc -l): {new_content.count(chr(10))}")
