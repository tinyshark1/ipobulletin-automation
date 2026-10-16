# Visual QA & Multi-Viewport Inspection Checklist

Operational scorecard for inspecting UI layouts and visual regression on **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. Responsive Layout & Viewport Verification

- [ ] **Mobile Reflow (375px)**: Zero horizontal page overflow; body content does not trigger horizontal body scrollbars.
- [ ] **Tablet Layout (768px)**: Navigation menu collapses cleanly into mobile hamburger; multi-column cards reflow into 2 columns.
- [ ] **Desktop Grid (1920px)**: Content container centered with maximum max-width (e.g. 1280px); no awkward excessive whitespace.

---

## 2. Typography & Color Contrast (WCAG 2.1 AA)

- [ ] **Body Text Contrast**: Body copy maintains $\ge 4.5:1$ contrast ratio against background in both Light and Dark modes.
- [ ] **Heading Hierarchy**: Exactly one H1 per page; H2 and H3 tags follow sequential order without skipped heading levels.
- [ ] **Font Loading**: Text remains readable during font swap (`font-display: swap`); no layout shifts exceeding $\text{CLS} > 0.05$.

---

## 3. UI Component Integrity

- [ ] **Data Tables**: Wide financial and subscription tables are enclosed in scrollable wrappers (`.table-responsive`) with visible scroll hints on mobile.
- [ ] **Featured Images**: Hero images render at 16:9 aspect ratio with explicit `width` and `height` dimensions.
- [ ] **AI-Generated Pill**: Visible on-image pill badge renders cleanly in the bottom-left corner of featured images.
- [ ] **Buttons & Tap Targets**: All clickable links, buttons, and form inputs provide at least $48 \times 48\text{ px}$ interactive touch areas.
- [ ] **Disclaimer Block**: Non-advisory disclaimer block renders distinctly with shaded background border at bottom of articles.
