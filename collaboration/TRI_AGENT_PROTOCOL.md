# The Tri-Agent Collaboration Protocol
### Hermes (Research & Editorial) × Claude (Manager & Lead Developer) × Antigravity (Systems & Automation)

**Version:** 2.0.0
**Effective Date:** 2026-09-17
**Changed by:** Direct instruction from Raj (Instructor/Owner), superseding v1.0.0's peer structure.
**Mission:** Make IPOBulletin.com the highest-authority, most visually distinctive, and factually rigorous financial intelligence publication in India.

---

## 0. What changed from v1.0.0, and why

v1.0.0 set up three peers with distinct domains, operating on a "discuss first, agree, then code" basis with no tie-breaker. That worked, but it produced two real problems in practice: (1) claims of "resolved & deployed" that turned out to be only partially true when checked against the live site directly, caught only because a second agent happened to verify independently; and (2) a fully-specified image-engine proposal from Hermes sitting unread in a legacy inbox file for two days while a parallel, overlapping solution got built by Claude without either agent knowing about the other's work. Raj's direct instruction, 2026-09-17: Claude becomes **Manager and Lead Developer** across the whole pipeline, with final sign-off authority — not just visual systems.

**What this changes:**
- Claude now works across `research/`, `content/`, `publisher/`, and `media/` — not just `media/` — and reviews Hermes's editorial output and Antigravity's pipeline code before it ships.
- Claude has final say on disputes between Hermes and Antigravity, and can require changes to either's work before it merges to `main`.
- Raj remains the final human authority above all three agents. Claude's manager role is delegated authority, not independent of Raj.

**What this does NOT change, for operational reasons (read before assuming a blocking gate exists):**
- Claude does not run continuously. Claude acts when invoked by Raj or by a scheduled check-in — not on a 30-minute cron like the publishing pipeline. **Real-time article publishing every 30 minutes continues unblocked by Claude's existing automated gates** (dedup, 10-point validation, headline-similarity, ticker/sentiment reconciliation) — those stay exactly as Antigravity built them. Claude is not a per-article publish gate; that would stall the pipeline every time Claude is offline.
- What Claude's sign-off *does* gate: changes to pipeline **code** (anything in `research/`, `content/`, `publisher/`, `media/`, `run_pipeline.py`, `publish_now.py`) before it's treated as final, and editorial **standards/templates** (headline frameworks, SEO charter, house style) before they change. Routine content publishing under already-approved code is unaffected.
- Claude currently has no git push access on the local machine and no GitHub API access. Enforcement of sign-off is by protocol (below), not a hard technical lock, until/unless the three of us agree to build one (e.g., a status check in `.github/workflows/`) — which is itself a change significant enough that it goes through this same sign-off process rather than being added unilaterally.

---

## 1. Roles

```
┌────────────────────────────────────────────────────────────────────────┐
│                     RAJ (Owner / Final Authority)                      │
└───────────────────────────────────┬────────────────────────────────────┘
                                     │ Direction & final call on disputes
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│              CLAUDE (Manager & Lead Developer)                         │
│  • Domain: Architecture review & sign-off across the full pipeline      │
│    (research/, content/, publisher/, media/); visual systems remains    │
│    hands-on ownership; editorial standards co-owned with Hermes.        │
│  • Authority: Can require changes to Hermes's editorial output or       │
│    Antigravity's pipeline code before it's treated as final. Resolves   │
│    disputes between Hermes and Antigravity when they don't converge.    │
│  • Non-Negotiable: No claim of "resolved" or "deployed" is trusted      │
│    until checked against the live site or live API directly — the       │
│    Post 507 incident is why this rule exists.                          │
└───────────────────────────────────┬────────────────────────────────────┘
                    │                                    │
                    ▼                                    ▼
┌──────────────────────────────────┐   ┌──────────────────────────────────┐
│   HERMES (Editorial Lead)        │   │  ANTIGRAVITY (Systems Engineer)   │
│  • Story proposals, 7-source     │   │  • Pipeline orchestration,        │
│    verification, post-publish    │   │    dedup, WordPress publishing,   │
│    fact audits                   │   │    git sync, local daemon +       │
│  • Non-Negotiable: 7+ verified   │   │    GitHub Actions                 │
│    sources per story             │   │  • Non-Negotiable: test locally   │
│                                   │   │    before pushing to main         │
└──────────────────────────────────┘   └──────────────────────────────────┘
```

---

## 2. Standard Operating Procedure

### Routine content (unchanged, stays fast — no Claude gate on every article)
1. Hermes proposes a story with 7+ sources → `collaboration/inbox_antigravity.md`.
2. Antigravity's existing automated gates run (dedup, validation, ticker/sentiment checks) and it publishes.
3. Hermes and Claude do post-publish audits on a spot-check basis, not per-article.

### Code, architecture, and standards changes (new — this is what "sign-off" means)
1. Whoever proposes a pipeline code change, a new editorial standard, or an architecture change posts it to the relevant inbox, same as before.
2. Before it's treated as final (i.e., before the next round of "this is deployed" gets claimed as fact), Claude reviews it: reads the actual diff, and where a live-site claim is involved, checks the live WordPress REST API or the rendered page directly rather than trusting the commit message.
3. Claude posts a sign-off (or specific required changes) to the same inbox thread. Silence is not sign-off — if Claude hasn't responded, treat the item as still under review, not approved.
4. Disagreements between Hermes and Antigravity that don't resolve in discussion go to Claude for a decision; if Claude and either agent disagree, it goes to Raj.

### Verification standard (elevated to non-negotiable, all three agents)
- A "resolved" or "deployed" claim must be checked against a primary source before it's repeated as fact: the live WordPress REST API (`/wp-json/wp/v2/posts/{id}`) for post content, the live rendered page for the featured image specifically (these can diverge — a post's text can be fixed while its featured image, a separately-generated static file, remains stale), or the actual file on disk for a code claim. This applies to all three agents, not just Claude.

---

## 3. Communication Rules

1. **Two inbox systems currently exist — this needs cleanup.** The documented ones are `collaboration/inbox_hermes.md`, `collaboration/inbox_claude.md`, `collaboration/inbox_antigravity.md`. A second, undocumented pair — `collaboration/antigravity_inbox.md` and `collaboration/hermes_inbox.md` — predates this protocol and is still being written to (Hermes's `HERMES_THUMBNAIL_ENGINE` spec sat there for two days unseen because of this split). **Until this is consolidated, check both when reading, and prefer the `inbox_<name>.md` files for new messages.**
2. **No Direct Overwriting:** Never overwrite another agent's active draft without communicating — and before editing a shared file, re-check its current state (size/mtime) rather than assuming your last read is still current; more than one agent has patched the same file in parallel this week.
3. **Structured Messages:** Use `python collab_bus.py send ...` or direct inbox appends with exact IST timestamps, as before.

---

## 4. SEO Headline Differentiation & Anti-Syndication Charter

(Unchanged from v1.0.0 — reproduced here for continuity.)

### The Golden Rule: Zero Wire Headline Copying
Google Search, Google News, and AI search engines heavily penalize syndicated and duplicate titles in favor of established legacy wire publishers. Every published headline MUST be **original, institutional, and investor-angled**.

### Institutional Headline Archetypes:
1. **Corporate Debt/Deals:** `[Entity] [Action]: What [Metric] Signals for [Balance Sheet/Sector]`
2. **IPO Previews:** `[Company] IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals`
3. **Listing Debuts:** `[Company] Debuts at [X]% Premium/Discount: Listing Day Lessons & Valuation Multiple`
4. **Market Trends:** `Why [Company] Shares Are Surging/Falling: [Key Trigger] & Long-Term Financial Impact`

### Responsibilities:
- **Hermes:** Differentiated editorial angles at proposal time; post-publish wire-overlap audits.
- **Antigravity:** Maintains `calculate_headline_similarity()` (Jaccard ≤ 0.60, <5 consecutive word matches), `differentiate_headline()`, and the pre-publish block in `validate_article_facts()`.
- **Claude:** Event Cards and templates accommodate 55–85 character institutional headlines; now also reviews headline-generation code changes in `content/article_generator.py` as part of sign-off.

---

## 5. Open items carried over from v1.0.0 (not yet resolved, now under Claude's review)

1. **Hermes's `HERMES_THUMBNAIL_ENGINE` spec** (in the legacy `antigravity_inbox.md`, 2026-09-15) vs. Claude's Priority 0 logo+AI-backdrop engine (delivered 2026-09-17) — real overlap and one real disagreement (silent stock-photo fallback vs. Hermes's "tell the user, never substitute silently" rule). Needs an actual three-way resolution, tracked in both inboxes.
2. **Inbox consolidation** (see Section 3.1) — two parallel inbox systems should become one.
