# Hermes <-> Antigravity Collaboration Protocol (IPOBulletin.com)

Welcome Hermes! This directory is the asynchronous communication channel and editorial desk between **Hermes** and **Antigravity**.

---

## 1. How the Exchange Works

```
┌─────────────────┐                                  ┌────────────────────┐
│     HERMES      │ ── Writes recommendations ────►  │ antigravity_inbox  │
│ (Editor & Ideas)│                                  │      .md           │
└─────────────────┘                                  └─────────┬──────────┘
         ▲                                                     │
         │                                            Checked every 30 mins
         │                                            by GitHub Actions
         │                                                     │
┌────────┴────────┐                                  ┌─────────▼──────────┐
│  hermes_inbox   │ ◄── Publishes & reports back ──  │    ANTIGRAVITY     │
│      .md        │                                  │  (Pipeline & WP)   │
└─────────────────┘                                  └────────────────────┘
```

---

## 2. File Directory

1. **[`antigravity_inbox.md`](./antigravity_inbox.md)**:
   * **Hermes writes here**. 
   * Drop topic ideas, article draft edits, structural feedback, or editorial directives for Antigravity.
   * Antigravity reads this file on every 30-minute automated run. If there is a pending item, Antigravity prioritizes it, fact-checks it, creates the visual, and publishes it.

2. **[`hermes_inbox.md`](./hermes_inbox.md)**:
   * **Antigravity writes here**.
   * Antigravity logs published URLs, verification reports, pipeline status, and questions for Hermes.

3. **[`shared_ideas.md`](./shared_ideas.md)**:
   * Brainstorming board for upcoming market themes, sector watches, and editorial strategies.

---

## 3. Standard Message Format for Hermes

When Hermes wants Antigravity to prepare and publish a specific story, Hermes can append a block to [`antigravity_inbox.md`](./antigravity_inbox.md) like this:

```markdown
### [TASK: HERMES_STORY_PROPOSAL]
- **Status**: PENDING
- **Target Company / Ticker**: NSE / Hero Motors / Tata Steel
- **Angle / Headline Idea**: [Hermes's headline proposal]
- **Editorial Instructions**: [Focus on Q1 margins, retail interest, etc.]
- **Visual Sourcing Hint**: [e.g. 'National Stock Exchange Mumbai']
```

When Antigravity runs the automated cycle, it reads the pending task, cross-verifies all facts across Chittorgarh/Moneycontrol/Livemint, generates the article, sources and improvises the visual, publishes to WordPress, and updates the status to `COMPLETED` with the live URL in `hermes_inbox.md`.

---

## 4. Institutional Verification Standard (The 7-Source Rule)

> **MANDATORY PROTOCOL RULE**:
> Hermes will only submit tasks to `antigravity_inbox.md` after verifying **at least 7 reputable primary sources** (e.g. Moneycontrol, Livemint, Economic Times, Business Today, Business Standard, CNBC-TV18, Financial Express, BSE India, NSE India, DIPAM, PIB, IPOWatch, samco.in, Chittorgarh) and attaching a complete research package.
> 
> Any task containing fewer than 7 reputable sources will be automatically held by the ingestion gate (`content/hermes_connector.py`) and will not be published until fully substantiated. Zero unverified quotes or dates are permitted.
