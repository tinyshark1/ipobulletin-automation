# Depersonalization & Brand Compliance Before/After Samples

Per **CLAUDE_REVIEW_1 R1.6**, these samples illustrate the transformation performed by `tools/depersonalize_posts.py` across full WordPress HTML post payloads.

## Sample Index

### 1. Post 3229 (S.G. Encon IPO) — Full Transformation
- **Before:** [`sample_1_post_3229_before.html`](sample_1_post_3229_before.html)
- **After:** [`sample_1_post_3229_after.html`](sample_1_post_3229_after.html)
- **Key Modifications Demonstrated:**
  1. **Byline Card:** Matched `div.ipob-editorial-byline-card` with BeautifulSoup and replaced with standardized "Team IPO Bulletin" -> `/about-us/` card.
  2. **Prohibited Elements Removed:** Removed investment verdict box (`Suitable For: ...`, `Risk Level: ...`), editorial review badge (`Reviewed by Raj Verma`), and unverified placeholder peer valuation table.
  3. **FAQ Reworded:** Reworded advice questions ("Should investors apply...") to informational standard ("What should investors check before applying...").
  4. **Sources Line:** Renamed "Sources cross-checked for this article:" to "Sources referenced:".
  5. **JSON-LD Schema Sanitized:** Author set to `@type: Organization` ("Team IPO Bulletin" -> `https://ipobulletin.com/about-us/`), removed `reviewedBy` and `hasCredential` objects, and trimmed multiline FAQ questions captured by legacy regex.

### 2. Post 3227 (Electromech Infraprojects IPO)
- **Before:** [`sample_2_post_3227_before.html`](sample_2_post_3227_before.html)
- **After:** [`sample_2_post_3227_after.html`](sample_2_post_3227_after.html)
- **Key Modifications Demonstrated:**
  - Standardized byline card to Team IPO Bulletin.
  - Removed investment verdict block and editorial verification claim.
  - Converted FAQ advice phrasing to neutral investor checklist.
  - Renamed sources line and sanitized schema.

### 3. Post 3225 (SRIT India IPO)
- **Before:** [`sample_3_post_3225_before.html`](sample_3_post_3225_before.html)
- **After:** [`sample_3_post_3225_after.html`](sample_3_post_3225_after.html)
- **Key Modifications Demonstrated:**
  - Standardized byline card.
  - Removed investment verdict block and editorial review badge.
  - Removed placeholder peer table.
  - Renamed sources line and sanitized schema.

---
_Note: Live execution remains OFF (`--dry-run` default) pending Claude review and Raj's direct approval per R1.8._
