# Weekly SEO & Core Web Vitals Audit Checklist (`seo_audit_checklist.md`)

## 1. Automated Command Check
```bash
python -X utf8 tools/site_review.py
```

## 2. Scorecard Table

| Check | Target | Tool / File | Status |
| :--- | :--- | :--- | :---: |
| **1. Homepage H1** | Single keyword-rich `<h1>` (`IPO Bulletin: Live Indian IPO News...`) | `wp-plugin/ipob-hubs/includes/seo.php` | `[ ]` |
| **2. Homepage JSON-LD Schema** | Single `WebSite`/`Organization` `@graph`; zero duplicate theme blocks | `wp-plugin/ipob-hubs/includes/seo.php` | `[ ]` |
| **3. Sitemap Hygiene** | Zero `noindex` terms and zero `301`-redirected slugs in `sitemap_index.xml` | `aioseo_sitemap_terms`, `aioseo_sitemap_posts` | `[ ]` |
| **4. Retired Post 301s** | Specific `/stock/<slug>/`, `/ipo/<slug>/`, or `/listed-ipos/` targets | `tools/retire_posts.py --fix-retired-targets` | `[ ]` |
| **5. Contextual Internal Links** | 2–3 internal links per article body | `content/article_generator.py` | `[ ]` |
| **6. Core Web Vitals Attributes** | Hero `fetchpriority="high" decoding="async"`, below-fold `loading="lazy"` | `wp-plugin/ipob-hubs/includes/seo.php` | `[ ]` |
