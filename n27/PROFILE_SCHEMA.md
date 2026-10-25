# IPO Bulletin Hub Company Profile Schema (N27 §4)

## Specification & Governance Rules

This document specifies the exact JSON structure for the `company_profile` meta field attached to `ipob_ipo` taxonomy terms.

### Integrity & Sourcing Guarantees
1. **Open / Free / Licensed Data Only**: Data originates exclusively from the issuer's filed regulatory offer documents (DRHP, RHP, Prospectus) and exchange circulars (NSE/BSE), or Wikidata CC0 for basic metadata (founding year, headquarters city).
2. **Never Aggregator Scraped**: Sentences or figures must never be scraped from third-party financial portals (Chittorgarh, Moneycontrol, etc.).
3. **No Empty Placeholders / Field Hiding**: If a field or metric is not present in official filings or cannot be verified, it is omitted. Templates must hide missing subsections; no empty headings, dashes, or "0" placeholders are ever output.
4. **Calculated Metrics Labelled**: Computed fields (e.g. Market Cap at Issue Price) must be explicitly labelled with the formula (`post-issue shares × issue price`).
5. **No Recommendations**: The "What this means for you" section must contain strictly factual retail checklist items (minimum application capital, lock-in period, verified filings status), never advice or solicitation.

---

## JSON Schema Definition

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "IPOBulletinCompanyProfile",
  "type": "object",
  "required": [
    "company_name",
    "slug",
    "verified_on",
    "sources_line",
    "what_it_does"
  ],
  "properties": {
    "company_name": {
      "type": "string",
      "description": "Full legal registered company name."
    },
    "slug": {
      "type": "string",
      "description": "Taxonomy term slug matching the hub."
    },
    "verified_on": {
      "type": "string",
      "format": "date",
      "description": "ISO date when facts were checked against filings."
    },
    "official_url": {
      "type": "string",
      "format": "uri",
      "description": "Official company website (from offer document or Wikidata CC0)."
    },
    "sources_line": {
      "type": "string",
      "description": "Attribution line with filing name, exchange, and verification date."
    },
    "what_it_does": {
      "type": "object",
      "required": ["text", "confidence"],
      "properties": {
        "text": {
          "type": "string",
          "description": "2 to 4 factual sentences in our own words explaining core business operations."
        },
        "sector": { "type": "string" },
        "industry": { "type": "string" },
        "products": {
          "type": "array",
          "items": { "type": "string" }
        },
        "markets_served": { "type": "string" },
        "confidence": { "type": "string", "enum": ["verified", "document", "not_verified"] }
      }
    },
    "location": {
      "type": "object",
      "properties": {
        "hq_city": { "type": "string" },
        "hq_state": { "type": "string" },
        "founded_year": { "type": "integer" },
        "offices": { "type": "string" },
        "promoters": {
          "type": "array",
          "items": { "type": "string" }
        },
        "confidence": { "type": "string", "enum": ["verified", "document", "not_verified"] }
      }
    },
    "financials": {
      "type": "object",
      "properties": {
        "period_label": { "type": "string", "description": "e.g. FY24 Restated Financials" },
        "revenue_cr": { "type": "number", "description": "Revenue from operations in ₹ Crores" },
        "pat_cr": { "type": "number", "description": "Profit After Tax in ₹ Crores" },
        "net_worth_cr": { "type": "number", "description": "Net Worth in ₹ Crores" },
        "borrowings_cr": { "type": "number", "description": "Total borrowings in ₹ Crores" },
        "employees": { "type": "integer" },
        "post_issue_shares_cr": { "type": "number", "description": "Post-issue share capital count in Crores" },
        "issue_price": { "type": "number", "description": "Upper band issue price in ₹" },
        "market_cap_cr": { "type": "number", "description": "Computed: post-issue shares × issue price" },
        "confidence": { "type": "string", "enum": ["verified", "document", "not_verified"] }
      }
    },
    "holdings": {
      "type": "object",
      "properties": {
        "promoter_pre_pct": { "type": "number" },
        "promoter_post_pct": { "type": "number" },
        "public_post_pct": { "type": "number" },
        "lock_in_summary": { "type": "string" },
        "confidence": { "type": "string", "enum": ["verified", "document", "not_verified"] }
      }
    },
    "growth_plans": {
      "type": "object",
      "properties": {
        "objects_of_issue": {
          "type": "array",
          "items": { "type": "string" }
        },
        "expansion_plans": { "type": "string" },
        "confidence": { "type": "string", "enum": ["verified", "document", "not_verified"] }
      }
    },
    "peers": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": { "type": "string" },
          "link": { "type": "string" }
        }
      }
    },
    "risks": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Top 3 risk factors in our own words from the offer document."
    },
    "retail_takeaways": {
      "type": "array",
      "items": { "type": "string" },
      "description": "3 plain-English bullets for retail applicants."
    }
  }
}
```
