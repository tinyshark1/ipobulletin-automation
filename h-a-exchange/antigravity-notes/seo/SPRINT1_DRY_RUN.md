# SEO Sprint 1 Remediation Dry-Run Report
**Generated at**: `2026-10-17 19:50:58 IST`  
**Target Host**: `https://ipobulletin.com`  
**Status**: `DRY RUN ONLY — NO LIVE DELETIONS OR UNAUTHORIZED CHANGES APPLIED`

## Executive Summary
- **IPO Hubs Audited**: 182 total
  - **Healthy Hubs (>= 2 posts)**: 83 (Indexed & in sitemaps)
  - **Thin Hubs (< 2 posts)**: 85 (Proposed: `noindex,follow` & remove from sitemap)
  - **Junk / Conceptual Hubs**: 14 (Proposed: 301 redirect to canonical hub / sections)
- **Stock Hubs Audited**: 126 thin stock hubs (< 2 posts)
- **4x Known GSC 404s**: 4 mapped to 301 redirects
- **Taxonomy Normalization**: 3 routes mapped to canonical endpoints (301)
- **Recent Posts Audited (50)**: 1 flagged as weak (< 400 words or lacking original elements), 49 healthy

---
## 1. 4x GSC 404s -> 301 Redirect Remapping
These 4 specific URLs triggered 404 errors in Google Search Console. They will be 301-redirected via `ipob-hubs`:
| GSC 404 URL | Proposed 301 Target | Rationale |
|---|---|---|
| `/ipo/tata-capital-limited-4/` | `/ipo/tata-capital-ipo/` | Fix broken indexing signal |
| `/ipo/ather-energy-limited-3/` | `/ipo/ather-energy-ipo/` | Fix broken indexing signal |
| `/ipo/ather-energy-limited-4/` | `/ipo/ather-energy-ipo/` | Fix broken indexing signal |
| `/?page_id=3` | `/privacy-policy/` | Fix broken indexing signal |

---
## 2. Taxonomy Merges -> 301 Canonicalization
Prevent keyword cannibalization and multiple indexing paths:
| Legacy / Duplicate Path | Canonical 301 Target | Rationale |
|---|---|---|
| `/gmp-update/` | `/gmp-updates/` | Standardize taxonomy & author profile |
| `/listing-update/` | `/listing-day-reviews/` | Standardize taxonomy & author profile |
| `/author/raj-verma/` | `/about-us/` | Standardize taxonomy & author profile |

---
## 3. Junk & Non-Company Hubs -> 301 Redirects
Total **14** terms identified as conceptual tags, non-companies, or duplicates:
| Hub Term | Slug | Posts Linked | Proposed 301 Target | Reason |
|---|---|---:|---|---|
| AI IPO | `ai-ipo` | 1 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Airtel Money IPO | `airtel-money-ipo` | 0 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Airtel Money London IPO | `airtel-money-london-ipo` | 0 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Anchor Investor Portion IPO | `anchor-investor-portion-ipo` | 1 | `/ipo/` | Non-company / conceptual / duplicate junk term |
| Anthropic IPO | `anthropic-ipo` | 0 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Anthropic's IPO | `anthropic-s-ipo` | 0 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| ASBA Process IPO | `asba-process-ipo` | 1 | `/ipo/` | Non-company / conceptual / duplicate junk term |
| Ashish Kacholia IPO | `ashish-kacholia-ipo` | 1 | `/ipo/` | Non-company / conceptual / duplicate junk term |
| AssetGro Fintech IPO | `assetgro-fintech-ipo` | 1 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Bank of Baroda IPO | `bank-of-baroda-ipo` | 1 | `/ipo/` | Non-company / conceptual / duplicate junk term |
| Fintech IPO | `fintech-ipo` | 1 | `/upcoming-ipos/` | Non-company / conceptual / duplicate junk term |
| Shah Investor's Home IPO | `shah-investor-s-home-ipo` | 4 | `/ipo/` | Non-company / conceptual / duplicate junk term |
| Tata Leadership Transition &amp; Potential IPO | `tata-leadership-transition-potential-ipo` | 1 | `/ipo/tata-capital-ipo/` | Non-company / conceptual / duplicate junk term |
| Tata Sons IPO | `tata-sons-ipo` | 3 | `/ipo/tata-capital-ipo/` | Non-company / conceptual / duplicate junk term |

---
## 4. Thin IPO Hubs (< 2 Posts) -> Noindex & Sitemap Exclusion
Total **85** IPO hubs have fewer than 2 published articles. They dilute site authority when indexed empty.
Proposed action: Apply `noindex, follow` robots tag and filter out of `aioseo_sitemap_terms` until enriched.
| Term ID | Term Name | Slug | Linked Posts | Proposed Action |
|---:|---|---|---:|---|
| 287 | Abakkus Asset Manager IPO | `abakkus-asset-manager-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 361 | Accelevation IPO | `accelevation-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 382 | Acme India IPO | `acme-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 187 | Acme Solar Holdings IPO | `acme-solar-holdings-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 178 | Afcons Infrastructure IPO | `afcons-infrastructure-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 369 | Anarock IPO | `anarock-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 149 | Anchor Offshore IPO | `anchor-offshore-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 317 | Anjali LabTech IPO | `anjali-labtech-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 208 | Arkade Developers IPO | `arkade-developers-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 198 | Asirvad Microfinance IPO | `asirvad-microfinance-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 184 | Ather Energy IPO | `ather-energy-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 306 | Augmont Enterprises IPO | `augmont-enterprises-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 201 | Avanse Financial Services IPO | `avanse-financial-services-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 385 | Bezos IPO | `bezos-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 292 | Claroid Pharmaceuticals IPO | `claroid-pharmaceuticals-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 358 | Coca-Cola India IPO | `coca-cola-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 357 | Cremica IPO | `cremica-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 232 | Curefoods IPO | `curefoods-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 327 | Deon Energy IPO | `deon-energy-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 205 | Diffusion Engineers IPO | `diffusion-engineers-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 246 | ESDS Software Solution IPO | `esds-software-solution-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 35 | EXCLUSIVE IPO | `exclusive-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 155 | Fibe IPO | `fibe-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 250 | Firmus B IPO | `firmus-b-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 387 | Fusion CX IPO | `fusion-cx-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 203 | HDB Financial Services IPO | `hdb-financial-services-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 216 | Hero Fincorp IPO | `hero-fincorp-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 204 | Hexaware Technologies IPO | `hexaware-technologies-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 153 | Hyundai Motor India IPO | `hyundai-motor-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 113 | Infrax Renewable IPO | `infrax-renewable-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 129 | Injecto Polymers IPO | `injecto-polymers-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 348 | Inox Clean Energy IPO | `inox-clean-energy-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 303 | Iris Global Services IPO | `iris-global-services-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 163 | ISSPL IPO | `isspl-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 374 | Itwings Infosystem IPO | `itwings-infosystem-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 331 | Jagatjit Agri Engineering IPO | `jagatjit-agri-engineering-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 316 | Kian-M Export IPO | `kian-m-export-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 209 | Kross IPO | `kross-ipo` | 0 | noindex, follow + remove from XML sitemap |
| 373 | Madhavaa Crafts IPO | `madhavaa-crafts-ipo` | 1 | noindex, follow + remove from XML sitemap |
| 206 | Manba Finance IPO | `manba-finance-ipo` | 0 | noindex, follow + remove from XML sitemap |
| ... | *and 45 more thin hubs* | ... | ... | ... |

---
## 5. Old Weak Posts Audit (Sample of Recent Published Posts)
Criteria: Word count < 400 words OR lacking verified original element (data table, regulatory citation, or what-changed analysis).
| Post ID | Title | Word Count | Original Elements Found | Proposed Action |
|---:|---|---:|---|---|
| #5667 | [How to Apply for an IPO with UPI: Mandate, Bl...](https://ipobulletin.com/ipo-guides/how-to-apply-for-an-ipo-with-upi-mandate-blocking-common-errors/) | 806w | **None** | `improve (add valuation table / what-changed block)` |

---
## 6. Section Pages Health Check
| Section URL | HTTP Status | Table Present | Intro Present | Verdict |
|---|---:|:---:|:---:|:---:|
| `/ipo/` | 200 | No | Yes | **Needs Review** |
| `/upcoming-ipos/` | 200 | Yes | Yes | **OK** |
| `/listed-ipos/` | 200 | Yes | Yes | **OK** |
| `/listing-performance/` | 200 | Yes | Yes | **OK** |

---
## 7. Recommended Next Steps for Raj & Claude Review
1. **Approve 301 Redirects**: Review the GSC 404 and Junk Hub tables above; all entries are safely handled in `ipob-hubs` redirects hook.
2. **Approve Thin Hub Noindex**: Confirm automatic `noindex,follow` guard for hubs under 2 articles to protect crawl budget.
3. **Approve Weak Post Upgrades**: Confirm upgrading posts under 400w with the new Writing Engine v2 chai-friend templates rather than deleting them.
4. **Pacing Watchdog**: Commit `DAILY_POST_CAP = 6` to finalize volume cut.