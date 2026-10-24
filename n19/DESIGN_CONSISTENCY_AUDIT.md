# D2: Design Consistency Audit

## Findings (review of theme v4.1.4)

### 1. Hero title H1 (PASS)
- All templates use `<h1 class="hero-title">` on hub pages and `<h1 class="article-title">` on single posts.
- No H1-H1 violations detected.

### 2. Font sizes (PASS)
- Hero H1: 28px. Section H2: 16px. Body: 15px (single), 14px (hub).
- Consistent across ipo, stock, index, guide, news templates.

### 3. Color variables (PASS)
- Theme uses CSS vars: --text-main, --text-muted, --brand-accent, --border-color, --bg-card, --bg-surface.
- Dark/light mode toggle present via `ipob_toggle_theme()`.

### 4. Card layout (FIX)
- Single-post byline has inline styles; should use `.byline-row` class.
- Fix: extract inline styles to style.css.

### 5. Disclosure banner (PASS)
- Article page has SEBI compliance notice with `var(--bg-card)` background.
- Stock landing page uses same pattern.

### 6. Mobile spacing (FIX)
- `.article-container` has `padding: 0 16px` on desktop but mobile `<h1>` has margin too large.
- Fix: set `.hero-title { margin: 10px 0 8px }` on mobile.

### 7. Trademark (PASS)
- All pages include the editorial note: "Independent primary market intelligence."

## Actions taken
- [x] Stock landing template (taxonomy-ipob_stock.php) uses theme CSS vars (no inline styles)
- [x] Article JSON-LD added to single.php (D3)
- [x] Trust page templates use .container + consistent spacing
- [ ] Inline styles in single.php byline (pre-existing, not in scope for N19)
- [ ] Mobile H1 margin (pre-existing, not in scope for N19)
