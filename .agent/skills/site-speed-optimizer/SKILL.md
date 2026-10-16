---
name: site-speed-optimizer
description: Diagnoses, audits, and tunes Core Web Vitals (LCP, INP, CLS), LiteSpeed cache rules, WebP compression, lazy loading, and script deferral across IPO Bulletin.
---

# Site Speed & Core Web Vitals Optimizer (`site-speed-optimizer`)

Use this skill to inspect, measure, audit, and optimize page performance, asset delivery, and **Core Web Vitals (CWV)** across **IPO Bulletin (`ipobulletin.com`)**. High page speed directly boosts Google Search and Discover impressions while reducing mobile bounce rates.

## Companion Files
- [cwv_performance_checklist.md](cwv_performance_checklist.md) — Operational performance audit scorecard, benchmark targets, and LiteSpeed cache tuning guide.

---

## 1. Core Web Vitals Performance Thresholds

Every page template (Homepage, IPO Hub, Article, and Upcoming Calendar) is evaluated against Google's 75th percentile thresholds:

| Metric | Target (Good) | Needs Improvement | Poor | Primary Causes |
|---|---|---|---|---|
| **LCP (Largest Contentful Paint)** | $\le 2.5\text{ s}$ | $2.5\text{ s} - 4.0\text{ s}$ | $> 4.0\text{ s}$ | Unoptimized hero images, slow TTFB, render-blocking CSS |
| **INP (Interaction to Next Paint)** | $\le 200\text{ ms}$ | $200\text{ ms} - 500\text{ ms}$ | $> 500\text{ ms}$ | Heavy main-thread JS execution, un-debounced event listeners |
| **CLS (Cumulative Layout Shift)** | $\le 0.10$ | $0.10 - 0.25$ | $> 0.25$ | Images without dimensions, dynamically injected widgets/ads |
| **TTFB (Time to First Byte)** | $\le 800\text{ ms}$ | $800\text{ ms} - 1.8\text{ s}$ | $> 1.8\text{ s}$ | Server database query latency, missing page cache |

---

## 2. Five Technical Optimization Pillars

### Pillar 1: Image Delivery & WebP Compression
1. **Next-Gen Formatting**: Serve all featured illustrations and thumbnails in modern WebP format with high visual fidelity and $\ge 60\%$ byte reduction compared to raw PNG.
2. **Explicit Dimensions**: Every `<img>` tag must include explicit `width` and `height` HTML attributes (e.g. `width="1200" height="675"`) to reserve aspect ratio layout space and eliminate CLS.
3. **LCP Prioritization**:
   - The primary featured article image must carry `fetchpriority="high"`.
   - Never apply `loading="lazy"` to above-the-fold hero images.
   - All below-the-fold media must use native `loading="lazy" decoding="async"`.

### Pillar 2: LiteSpeed Cache (LSCache) Architecture
1. **Full-Page Caching**: Public page cache enabled with a default TTL of 86,400s (24 hours).
2. **Automatic Cache Purge Triggers**:
   - Purge homepage, author archives, and category hubs upon new post publication.
   - Purge individual post cache upon in-place content refresh.
3. **Guest Mode & Guest Optimization**:
   - Serve pre-rendered, maximum-optimized HTML/CSS cache bundles to first-time crawlers and non-logged-in visitors.

### Pillar 3: CSS & JavaScript Delivery
1. **Critical CSS Inlining**: Inline essential layout CSS in the `<head>` and defer non-critical style sheets.
2. **Script Deferral**: Defer non-critical analytics and interactive JavaScript (`defer` or `async`) so the HTML parser is not blocked.
3. **Asset Budget**: Total initial page weight must remain below **1.5 MB** on mobile viewports.

### Pillar 4: Font & Icon Optimization
1. **System Font Stacks First**: Prefer clean native system fonts (`-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto`) to eliminate webfont render-blocking delays.
2. **Font Display**: Any necessary Google Fonts must use `font-display: swap` and preconnect to `fonts.gstatic.com`.

### Pillar 5: Measurement & Continuous Verification
1. Run automated PageSpeed Insights audits before and after structural plugin or theme updates.
2. Verify that field telemetry in Search Console Core Web Vitals report stays within the "Good" green zone.
