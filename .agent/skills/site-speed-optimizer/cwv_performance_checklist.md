# Core Web Vitals & Site Speed Audit Checklist

Operational checklist and performance tuning scorecard for **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. Core Web Vitals Scorecard (Pass / Fail)

- [ ] **LCP $\le 2.5\text{ s}$**: Largest Contentful Paint under 2.5s on simulated 4G mobile connection.
- [ ] **INP $\le 200\text{ ms}$**: Total blocking time minimized; no long tasks $>50\text{ ms}$ on main thread.
- [ ] **CLS $\le 0.10$**: Layout shift score strictly below 0.10 across initial load and scrolling.
- [ ] **TTFB $\le 800\text{ ms}$**: Cache hit response time under 800ms from nearest edge node.

---

## 2. Image & Media Optimization

- [ ] **WebP Format**: Featured images and logos served in WebP format.
- [ ] **Explicit Dimensions**: All `<img>` elements contain explicit `width` and `height` attributes matching render aspect ratio (16:9).
- [ ] **Above-the-Fold Hero**: Featured post image has `fetchpriority="high"` and lacks `loading="lazy"`.
- [ ] **Below-the-Fold Media**: Feed thumbnails carry native `loading="lazy"` and `decoding="async"`.
- [ ] **Total Media Weight**: Homepage total image transfer payload $\le 1.0\text{ MB}$.

---

## 3. LiteSpeed Cache (LSCache) Settings Verification

- [ ] **Public Cache**: Enabled (`TTL: 86400s` for standard pages).
- [ ] **CSS Minify & Combine**: Active; combined CSS file loaded asynchronously.
- [ ] **JS Minify & Defer**: Active; non-essential scripts deferred until DOM interactive.
- [ ] **HTML Minification**: Enabled (strips unnecessary whitespace and HTML comments).
- [ ] **Guest Mode**: Enabled for anonymous visitors and search engine crawlers.

---

## 4. Resource & Network Hygiene

- [ ] **HTTP/2 or HTTP/3**: Active over TLS 1.3.
- [ ] **Gzip / Brotli Compression**: Active for all HTML, CSS, and JS responses (`content-encoding: br` or `gzip`).
- [ ] **DNS Prefetch / Preconnect**: Active preconnections for essential external resources (`fonts.gstatic.com`, `cdn.jsdelivr.net`).
- [ ] **Zero 404 Assets**: No missing CSS, JS, favicon, or image requests generating console 404 errors.
