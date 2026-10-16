---
name: visual-qa-tester
description: Executes automated visual regression testing, multi-viewport layout verification (Desktop, Tablet, Mobile), and UI component integrity checks across IPO Bulletin templates.
---

# Visual QA Tester (`visual-qa-tester`)

Use this skill to execute automated visual regression inspections, verify layout responsiveness, compare multi-theme visual states (Light and Dark), and ensure zero UI breaks occur prior to merging WordPress theme, plugin, or CSS changes on **IPO Bulletin (`ipobulletin.com`)**.

## Companion Files
- [visual_qa_checklist.md](visual_qa_checklist.md) — Comprehensive visual testing scorecard, viewport resolutions, critical UI selectors, and baseline comparison rubric.

---

## 1. Five Mandatory Visual Inspection Surfaces

Every visual QA evaluation audits five core page templates across responsive viewports:

```
[1. Homepage Grid] ──> [2. Article Template] ──> [3. IPO / Stock Hub]
                                                        │
[5. Subscription Forms] <──── [4. Data Tables & Tabs] <─┘
```

1. **Surface 1: Homepage (`/`)**:
   - Market status bar, live index ticker, and primary navigation bar.
   - Hero grid alignment, featured article typography, and thumbnail aspect ratios.
   - Tabbed IPO interface (Upcoming, Active, Listed, GMP) rendering without empty states.
2. **Surface 2: Single Article Post**:
   - Single H1 header, author byline pill (`Team IPO Bulletin`), and timestamp.
   - High-resolution 16:9 featured image with visible `"AI-generated illustration"` pill.
   - Responsive data tables wrapped in horizontal scroll containers (`.table-responsive`).
   - Standard non-advisory compliance disclaimer block at article footer.
3. **Surface 3: IPO Entity Hub (`/ipo/<slug>/`)**:
   - 6-stage lifecycle milestone tracker.
   - Restated financials table, peer group comparison, and registrar portal links.
   - Reverse-chronological feed of linked analytical posts.
4. **Surface 4: Interactive Tables & Navigation**:
   - Category filter pills, pagination buttons, search input modal.
   - Mobile hamburger menu expansion and tap-target spacing ($\ge 48\text{ px}$).
5. **Surface 5: Conversion & Subscriber Modals**:
   - Newsletter signup cards, error/success validation states, and one-click unsubscribe pages.

---

## 2. Multi-Viewport & Multi-Theme Matrix

All automated captures evaluate three standard viewports:

| Device Tier | Viewport Resolution | Purpose | Critical Checkpoints |
|---|---|---|---|
| **Desktop** | $1920 \times 1080\text{ px}$ | Full desktop experience | Multi-column grids, sidebar alignment, wide data tables |
| **Tablet** | $768 \times 1024\text{ px}$ | Portrait tablet | 2-column reflow, header collapse, touch targets |
| **Mobile** | $375 \times 667\text{ px}$ | Mobile smartphone | Single-column stack, table horizontal scroll, hamburger menu |

Theme Modes:
- **Light Theme**: High-contrast black typography on crisp white background (`#FFFFFF`).
- **Dark Theme**: Low-glare off-white typography on deep charcoal background (`#121212` or `#1E1E1E`), ensuring all table borders and callout boxes remain distinctly visible.

---

## 3. Visual Regression Protocol

1. **Automated Capture**: Trigger headless browser captures against staging or local preview servers.
2. **Pixel-Diff Comparison**: Compare rendered screenshots against baseline golden images using a strict threshold:
   $$\text{Diff Ratio} \le 0.5\%$$
3. **PR Artifact Reporting**: Attach visual comparison slides or before/after diffs to feature pull requests so Raj can review layout fidelity before merging.
