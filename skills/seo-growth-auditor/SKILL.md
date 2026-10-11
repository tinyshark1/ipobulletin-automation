---
name: seo-growth-auditor
description: Performs weekly and on-demand Search Console, XML sitemap, JSON-LD schema, H1/title/meta, internal-linking, and Core Web Vitals (CWV) audits for IPO Bulletin (`ipobulletin.com`).
---

# SEO Growth Auditor (`seo-growth-auditor`)

Use this skill when auditing or improving Google Search Console coverage, XML sitemaps, structured data (`NewsArticle`, `WebSite`, `Organization`, `BreadcrumbList`, `FAQPage`), title/meta tags, internal linking, and Core Web Vitals on **IPO Bulletin (`https://ipobulletin.com`)**.

## Companion Files
- [`seo_audit_checklist.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/seo-growth-auditor/seo_audit_checklist.md) — Weekly SEO & CWV audit scorecard.

---

## 1. Six-Pillar SEO Audit Protocol

### Pillar 1: XML Sitemaps & Indexation Hygiene (`wp-plugin/ipob-hubs/includes/seo.php`)
- **Rule**: Every URL in `sitemap_index.xml` and child sitemaps (`post-sitemap.xml`, `page-sitemap.xml`, `category-sitemap.xml`, `ipob_ipo-sitemap.xml`, `ipob_stock-sitemap.xml`) MUST return `HTTP 200` and carry `index, follow`.
- **Exclusions (`aioseo_sitemap_terms`, `aioseo_sitemap_posts`)**:
  - Exclude thin hub terms (`ipob_ipo`, `ipob_stock`) that have `< 2` posts and no confirmed API dates (`!ipob_hubs_term_indexable()`).
  - Exclude redirected legacy category `gmp-update` (301 to `/gmp-updates/`).
  - Exclude the 4 301-redirected page slugs (`financial-results`, `global-indices`, `cryptocurrencies`, `listing-performance`).
- **Strictly Prohibited**: Never use Google Search Console's Removals tool and never block crawlers in `robots.txt`.

### Pillar 2: Homepage & Pillar Page H1, Title & Meta Rules
- **Homepage (`/`)**:
  - Exactly ONE `<h1>` tag containing target keywords: `IPO Bulletin: Live Indian IPO News, Grey Market Premium (GMP), Subscription & Allotment Status` (enforced by `ipob_hubs_clean_front_page_output()` in `wp-plugin/ipob-hubs/includes/seo.php`).
  - Title tag `50–65` characters; meta description `130–160` characters.
- **Article Pages**:
  - Title `50–65` characters with company name + primary catalyst/number (`content/article_generator.py`).
  - Excerpt / meta description `130–160` characters stating the lead number and key date.

### Pillar 3: Structured Data (JSON-LD Schema Deduplication)
- **Homepage**: Keep AIOSEO's `@graph` (`WebSite` + `Organization` + `WebPage`) and strip the duplicate theme `WebSite`/`Organization` block and empty front-page `BreadcrumbList` (`wp-plugin/ipob-hubs/includes/seo.php`).
- **Articles**: Single valid `NewsArticle` schema (`tools/clean_empty_rows.py::fix_jsonld_html`) + `FAQPage` schema when an FAQ block is present.

### Pillar 4: Contextual Internal Linking
- **Generator + Post-Processor (`content/article_generator.py`)**:
  - Every generated article must include **2–3 contextual internal links** (`get_internal_link_candidates`, `inject_contextual_internal_links`) pointing to `/open-ipos/`, `/upcoming-ipos/`, `/gmp-updates/`, `/listed-ipos/`, `/check-allotment/`, `/indian-indices/`, or recent related articles.
- **Entity Hub Auto-Linker (`wp-plugin/ipob-hubs/includes/linking.php`)**:
  - Automatically links the first mention of known `ipob_ipo` and `ipob_stock` terms to `/ipo/<slug>/` or `/stock/<slug>/`.

### Pillar 5: Core Web Vitals (LCP, CLS, INP)
- **Hero Image LCP**: Single-post featured image carries `fetchpriority="high"` and `decoding="async"` (`ipob_hubs_optimize_image_attributes` in `wp-plugin/ipob-hubs/includes/seo.php`).
- **Below-Fold Images**: Carry `loading="lazy"` and explicit `width="1200" height="675"` dimensions to prevent CLS.

### Pillar 6: Publishing Velocity & Topic De-duplication
- **Daily Cap**: `DAILY_POST_CAP = 10` high-value, primary-sourced articles/day (`.github/workflows/publish.yml`).
- **48-Hour Same-Company & Macro Cluster Dedup**: `content/dedup.py` blocks same-entity and same-macro-cluster (`crude_oil`, `gold_silver`, `us_fed_cpi`, `rupee_dollar`, `fii_dii_flows`) repeats within 48 hours.
