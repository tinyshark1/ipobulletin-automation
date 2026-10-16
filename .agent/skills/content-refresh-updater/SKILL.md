---
name: content-refresh-updater
description: Updates existing posts when corporate stories evolve (e.g. upcoming to listed, allotment status, listing gains) with an update callout, refreshed title/meta, and hub links.
---

# Content Refresh Updater (`content-refresh-updater`)

Use this skill to identify, evaluate, and perform in-place content refreshes on **IPO Bulletin (`ipobulletin.com`)** posts when an active IPO or corporate story advances to its next lifecycle milestone. Updating established URLs preserves accumulated backlinks, search rankings, and click-through authority while preventing keyword cannibalization.

## Companion Files
- [refresh_decision_matrix.md](refresh_decision_matrix.md) — Operational decision matrix: when to refresh an existing post vs when to publish a new analytical piece.

---

## 1. Core Principles of Content Refreshing

1. **Preserve URL Equity**: When an IPO moves from bidding to allotment or listing, search queries shift from *"Acme Tools IPO date"* to *"Acme Tools IPO allotment status"* or *"Acme Tools listing price"*. Updating the high-ranking URL captures this intent without starting from scratch.
2. **Prominent Update Callout**: Every refreshed post must carry an update banner immediately after the H1 title:
   ```html
   <div class="ipo-update-callout">
     <p><strong>Update (November 10, 2026, 10:15 AM IST):</strong> Acme Tools Ltd made its exchange debut today, listing at ₹435 on the NSE—an 11.5% premium over its issue price of ₹390. Detailed listing metrics, volume analysis, and updated peer multiples have been added below.</p>
   </div>
   ```
3. **Title & Meta Tag Realignment**:
   - Outdated temporal signals in titles (such as *"Opens Tomorrow"*, *"Closes Today"*, or *"Upcoming"*) must be refreshed to reflect current status.
   - Example Old Title: `Acme Tools IPO Opens Today: Price Band ₹371–₹390, GMP & Key Dates`
   - Example New Title: `Acme Tools IPO: Allotment Status Out, Registrar Link & Listing Day Outlook`
4. **Permanent Entity Hub Linkage**:
   - The refresh banner or opening paragraph must provide a direct contextual link to the evergreen entity hub:
     `"For complete historical bidding multiples and restated financials, see the [Acme Tools IPO Hub](https://ipobulletin.com/ipo/acme-tools-ipo/)." `

---

## 2. In-Place Update Lifecycle Stages

| Event | Update Trigger | Content Modifications | Title / Meta Action |
|---|---|---|---|
| **Anchor Book Allotment** | 1 day before issue opens | Add anchor allocation table and institutional participation summary | Refresh title to include anchor participation |
| **Bidding Close** | Day 3 at 17:00 IST | Add final subscription figures (QIB, NII, Retail multiples) | Update title: "Subscribed X.Xx Overall, Day 3 Final Demand" |
| **Basis of Allotment** | Allotment date | Add registrar allotment link, PAN search instructions, and refund timeline | Update title: "Allotment Status Available Now, Registrar Link" |
| **Listing Debut** | Listing day 10:00 IST | Add debut price, percentage gain/discount, trading turnover, and initial P/E | Update title: "Lists at ₹X (Y% Premium/Discount) on Debut" |

---

## 3. SEO & Structural Integrity Safeguards

1. **Never Change the URL Slug**: Modifying post slugs destroys search indexation and creates unnecessary 301 redirects. The slug must remain unchanged.
2. **Preserve Original Reporting**: Do not delete original fundamental analysis, business model descriptions, or risk factors. Place updates at the top in chronological order.
3. **Structured Data Timestamp Refresh**: Update `dateModified` in the JSON-LD `NewsArticle` schema while maintaining original `datePublished`.
4. **Hub Synchronization**: When an article is refreshed, verify that the corresponding `/ipo/<slug>/` hub displays the latest milestone status.

---

## 4. Fictional Examples

### Scenario: Acme Tools Ltd Allotment Announcement
- **Original Post**: Published during subscription window explaining issue structure and financials.
- **Action**: Add top callout announcing Link Intime allotment status portal activation, update subscription table to final multiples, and adjust title.
- **Compliant Result**: Retains fundamental research while immediately satisfying high-volume search demand for allotment results.
