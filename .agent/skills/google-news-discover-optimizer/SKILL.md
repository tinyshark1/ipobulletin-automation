---
name: google-news-discover-optimizer
description: Optimizes article headlines, high-resolution imagery, NewsArticle schema, E-E-A-T transparency, and Google Publisher Center settings for Google News and Discover distribution.
---

# Google News & Discover Optimizer (`google-news-discover-optimizer`)

Use this skill to optimize article packaging, visual asset dimensions, editorial metadata, and site trust signals to maximize visibility and distribution across **Google News**, **Google Discover**, and institutional financial feeds on **IPO Bulletin (`ipobulletin.com`)**.

## Companion Files
- [publisher_center_guide.md](publisher_center_guide.md) — Comprehensive Publisher Center onboarding protocol, RSS feed configuration, logo asset specifications, and compliance checklist.

---

## 1. Five Discover & Google News Distribution Pillars

```
[1. 1200px+ Media & Robots] ──> [2. Non-Clickbait Titles] ──> [3. NewsArticle Schema]
                                                                        │
[5. Publisher Center Setup] <──── [4. E-E-A-T Trust Signals] <─────────┘
```

### Pillar 1: High-Resolution Visuals & Robots Directive
Google Discover requires high-resolution imagery to render rich card previews:
1. **Minimum 1200px Width**: Featured article images must be generated at minimum **1200 px** width with a standard **16:9 aspect ratio** (1200×675 px or 1600×900 px).
2. **Mandatory Robots Meta Tag**: Every published post and hub must carry the explicit directive:
   ```html
   <meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
   ```
3. **No Decorative Filler**: Images must visually depict the company's concrete industry sector or operational environment (as enforced by `media/company_profile.py`).

### Pillar 2: High-Engagement, Non-Clickbait Headline Architecture
Google Discover actively demotes clickbait, emotional exaggerations, and curiosity gaps:
1. **Entity-First Headlines**: Begin with the company or subject entity name:
   `[Entity Name] [Topic/Milestone]: [Key Metrics / Numbers] & [Operational Context]`
2. **Prohibited Clickbait Patterns**:
   - Banned: *"You Won't Believe What This Stock Did"*, *"Shocking Listing Gains Ahead"*, *"Investors Are Stunned By This IPO"*, *"Multibagger Alert"*.
   - Compliant: *"Acme Tools IPO: Price Band ₹371–₹390, Dates & Financial Overview"*, *"Acme Tools Lists at 12% Premium: Volume & Valuation Review"*.
3. **Number Grounding**: Include concrete factual figures (issue size, subscription multiple, price band, or revenue growth).

### Pillar 3: Structured `NewsArticle` JSON-LD Schema
Every article must emit valid, complete `NewsArticle` schema:
- `@context`: `https://schema.org`
- `@type`: `NewsArticle`
- `headline`: Matching the H1 title tag.
- `image`: URL array of 16:9, 4:3, and 1:1 image representations.
- `datePublished` & `dateModified`: ISO-8601 timestamps in UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- `author`: `{"@type": "Organization", "name": "Team IPO Bulletin", "url": "https://ipobulletin.com/about-us/"}`.
- `publisher`: `{"@type": "Organization", "name": "IPO Bulletin", "logo": {"@type": "ImageObject", "url": "https://ipobulletin.com/wp-content/themes/ipobulletin/assets/logo.png"}}`.

### Pillar 4: Editorial Transparency & E-E-A-T Signals
Google News evaluators require verified transparency:
1. **Visible Byline & Timestamp**: Every article clearly states author attribution (`Team IPO Bulletin`) and published/modified dates.
2. **Accessible Policy Pages**: Footer navigation must link directly to:
   - About Us (`/about-us/`)
   - Editorial & Fact-Checking Policy (`/editorial-policy/`)
   - Corrections Policy (`/corrections/`)
   - Contact Us & Grievance Redressal (`/contact-us/`)

### Pillar 5: Google Publisher Center Alignment
1. Submit clean section RSS feeds (`https://ipobulletin.com/feed/` or `/category/ipo-news-analysis/feed/`).
2. Provide official high-resolution branding assets (square 512×512 icon and transparent 400×60 header logo).
