# Evergreen Educational Guide Structure & Template

Editorial framework and standardized layout for publishing evergreen guides under `/ipo-guides/` on **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. Article Structure Blueprint

```markdown
# [Comprehensive Guide Title]: [Clear Subtitle Highlighting Value]

*By Team IPO Bulletin | Last Reviewed & Updated: [Month Day, Year]*

> **Executive Summary**: A concise 2–3 sentence overview defining the topic, who it applies to, and the primary takeaway for Indian retail stock investors.

---

## 1. Introduction & Regulatory Context
- Plain-English explanation of why this concept matters.
- Grounding in SEBI regulations or exchange mechanisms.

## 2. Core Concepts & Definitions
- Key terminology defined simply without financial jargon.
- Formula box or calculation rules where applicable.

## 3. Step-by-Step Practical Walkthrough
1. **Step 1: [Action]**: Detailed procedural explanation.
2. **Step 2: [Action]**: Screenshots or bulleted instructions.
3. **Step 3: [Action]**: Common errors and how to avoid them.

## 4. Worked Example: [Fictional Entity Model]
- Walkthrough using a fictional company (e.g. Acme Tools Ltd, Issue Price ₹390, Lot Size 38).
- Tabular breakdown of costs, timelines, or potential outcomes.

## 5. Frequently Asked Questions (FAQs)
- 4 to 6 real-world questions commonly searched by investors.
- Direct, unambiguous 2–3 sentence answers.

---

<div class="ipo-regulatory-disclaimer">
  <p><strong>Educational Disclaimer:</strong> This guide is published strictly for informational and educational purposes and does not constitute financial, investment, or legal advice. Securities investments are subject to market risks; please consult a qualified financial advisor before making bidding decisions.</p>
</div>
```

---

## 2. Pre-Publication Checklist for Guides

- [ ] **Word Count**: Article body contains between 1,200 and 1,800 substantive words.
- [ ] **Fictional Entities**: All worked examples feature fictional entities ("Acme Tools Ltd").
- [ ] **No Advice Language**: No imperatives (`buy`, `sell`, `must apply`, `verdict`).
- [ ] **JSON-LD Schema**: Valid `HowTo` or `FAQPage` schema embedded in `<script type="application/ld+json">`.
- [ ] **Internal Cross-Links**: Guide includes contextual links to at least 2 relevant IPO hubs (`/ipo/<slug>/`) and the main `/upcoming-ipos/` calendar.
- [ ] **Mobile Formatting**: Tables are wrapped in responsive horizontal scrolling containers (`.table-responsive`).
