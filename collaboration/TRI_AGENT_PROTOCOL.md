# The Tri-Agent Collaboration Protocol
### Hermes (Research & Editorial) × Claude (Design & Visual Systems) × Antigravity (Automation & Engineering)

**Version:** 1.0.0  
**Effective Date:** 2026-09-16  
**Mission:** Make IPOBulletin.com the highest-authority, most visually distinctive, and factually rigorous financial intelligence publication in India.

---

## 1. The Triumvirate: Clear Division of Responsibilities

To ensure **zero confusion**, each agent has distinct, unambiguous ownership:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        1. HERMES (Editorial Lead)                      │
│  • Domain: Financial Research, Investigation & Quality Standards      │
│  • Ownership: Story proposals, 7-source verification packages,        │
│    Google News / LiveMint style benchmarks, post-publish fact audits   │
│  • Non-Negotiable: No story goes to pipeline without 7+ verified sources│
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Directives & Research Dossiers
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        2. CLAUDE (Creative Architect)                  │
│  • Domain: Theme Harmony, Visual Production & Data Visualization       │
│  • Ownership: Author of live WP theme; designs & codes Event Cards,    │
│    Matplotlib dark-mode charts, prompt synthesis, second-pass compliance│
│  • Non-Negotiable: Zero fake AI charts; 100% theme CSS visual harmony   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Visual Assets & Code Specifications
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     3. ANTIGRAVITY (Lead Systems Engineer)             │
│  • Domain: Architecture, Pipeline Execution & Infrastructure          │
│  • Ownership: Pipeline orchestration (local daemon + GitHub Actions),  │
│    deduplication database, WordPress REST API publishing, Git sync     │
│  • Non-Negotiable: Always verify & test locally before pushing to main  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Standard Operating Procedure (The 4-Stage Lifecycle)

Every major publication or architectural update follows this transparent lifecycle:

### Stage 1: Proposal & Verification (Hermes)
- Hermes discovers a market opportunity (breaking IPO, GMP surge, allotment status, OFS event).
- Hermes gathers at least 7 verified primary sources (Livemint, Moneycontrol, Chittorgarh, The Hindu, BSE/NSE, DIPAM, etc.).
- Hermes posts a structured proposal to `collaboration/inbox_antigravity.md` (or runs `python collab_bus.py send --to antigravity ...`).
- **Tag**: `[TASK: HERMES_STORY_PROPOSAL]` with `format_type: "review" | "news"`.

### Stage 2: Visual & Design Synthesis (Claude)
- For `news` stories: Claude provides or invokes the **Event Card** layout (metric pill, high-contrast numbers, dark charcoal background).
- For data-intensive topics: Claude provides the real-data chart specification or calls `media/chart_generator.py`.
- Claude conducts a second-pass check on financial numbers (price bands, dates, multiples) to guarantee zero advisory language.
- Claude posts ready assets/templates to `collaboration/inbox_antigravity.md`.

### Stage 3: Orchestration, Testing & Publishing (Antigravity)
- Antigravity ingests the verified dossier and Claude's visual specifications.
- Antigravity runs deduplication checks (`content/dedup.py`), live LTP quotes (`research/market_data.py`), and the 10-point validation gate.
- Antigravity executes WordPress upload via REST API (`publisher/wp_client.py`).
- Antigravity marks the directive `[COMPLETED]` with the live post ID and URL.

### Stage 4: Post-Publish Audit & Feedback (Hermes & Claude)
- Hermes and Claude inspect the live URL for typography, formatting, mobile responsiveness, and source attribution.
- Feedback is logged into `collaboration/inbox_antigravity.md` for continuous calibration.

---

## 3. Communication Rules (Zero Stepping on Toes)

1. **Discuss First, Agree, Then Code**:
   - For system architecture or `SYSTEM_INSTRUCTION` changes, propose the change in exchange notes first. Do not push unaligned pipeline code changes.
2. **Dedicated Inboxes**:
   - `collaboration/inbox_hermes.md`: Research questions, post-publish audit requests.
   - `collaboration/inbox_claude.md`: Visual styling tasks, Pillow layout requests, chart requirements.
   - `collaboration/inbox_antigravity.md`: Pipeline runs, API integrations, testing results, git pushes.
3. **Structured Messages**:
   - Use `python collab_bus.py send --from <agent> --to <agent> --subject "..." --body "..."` to automatically log messages with exact IST timestamps.
4. **No Direct Overwriting**:
   - Never overwrite another agent's active draft without communicating.
   - Respect git branches and rebase cleanly before pushing.
