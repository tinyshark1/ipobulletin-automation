---
name: sebi-compliance-guard
description: Enforces Indian financial regulatory compliance (SEBI RA/IA regulations, statutory disclaimers, no investment advice), IT Rules 2026 AI labeling, DPDP Act data privacy, and copyright policies.
---

# SEBI Compliance Guard (`sebi-compliance-guard`)

Use this skill before publishing, during content generation, and in automated audits on **IPO Bulletin (`ipobulletin.com`)** to guarantee absolute adherence to Indian securities regulations, information technology laws, and editorial governance.

## Companion Files
- [`sebi_compliance_checklist.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/skills/sebi-compliance-guard/sebi_compliance_checklist.md) — Pre-publication compliance audit scorecard and inspection protocol.

---

## 1. Five Mandatory Regulatory Pillars

### Pillar 1: SEBI Non-Advisory Mandate (SEBI RA & IA Regulations)
IPO Bulletin operates strictly as an independent financial news, educational, and analytical journal. We are **NOT** a SEBI-registered Investment Adviser (IA) or Research Analyst (RA).
1. **Zero Buy / Sell / Hold Advice**: Never recommend applying, avoiding, buying, selling, or holding any share, IPO, or derivative.
2. **Strictly Prohibited Advice Language**:
   - Banned phrases: `"buy"`, `"sell"`, `"strong buy"`, `"must apply"`, `"avoid this IPO"`, `"target price ₹X"`, `"stop-loss"`, `"multibagger"`, `"guaranteed listing gain"`, `"investment verdict"`, `"our recommendation"`.
   - Permitted analytical equivalents: `"Retail bidding opened today"`, `"QIB portion subscribed 2.4x"`, `"Brokerage notes highlight valuation at 32x P/E"`, `"Grey market premiums indicate informal trading sentiment"`.
3. **Mandatory Statutory Disclaimer**:
   Every post and landing page must conclude with the standard non-advisory disclaimer block:
   ```html
   <div class="ipo-regulatory-disclaimer">
     <p><strong>SEBI Compliance & Statutory Disclaimer:</strong> IPO Bulletin is a financial news and educational research portal. We are not registered with SEBI as a Research Analyst or Investment Adviser under SEBI (Research Analysts) Regulations, 2014 or SEBI (Investment Advisers) Regulations, 2013. The information provided herein is solely for informational and educational purposes and does not constitute financial, investment, or legal advice. Securities investments are subject to market risks; please read all offer documents (DRHP/RHP) and consult a SEBI-registered financial advisor before making investment decisions.</p>
   </div>
   ```

### Pillar 2: IT Amendment Rules 2026 (AI Content Transparency)
Under India's Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules:
1. **Visible Synthetic Media Label**: Every AI-generated featured image or graphic must carry a legible, prominent on-image pill: `"AI-generated illustration"` (applied via `media/branding.py`).
2. **Machine-Readable Metadata**: Every synthetic asset must embed IPTC/XMP `DigitalSourceType = "trainedAlgorithmicMedia"` so search crawlers and AI aggregators recognize generated media.
3. **Primary Source Disclosure**: Articles produced or assisted by automated models must ground facts in primary regulatory filings (SEBI DRHP, RHP, NSE/BSE filings) and explicitly cite the source.

### Pillar 3: DPDP Act 2023 (Digital Personal Data Protection)
1. **Subscriber Anonymity**: Subscriber email addresses and contact information must never appear in public git commits, terminal logs, or client-side JSON responses.
2. **Explicit Consent & Unsubscribe**: Every newsletter or alert must originate from explicit double opt-in consent and provide a one-click unsubscribe URL.
3. **Restricted Admin Endpoints**: `/wp-json/ipob/v1/subscribers` and user administration endpoints must strictly require authenticated application passwords with `manage_options` capability.

### Pillar 4: Copyright, Fair Use & Attribution
1. **Logos & Brand Identity**: Brand logos must only be pulled from official corporate press kits or license-verified Wikimedia Commons assets (`data/logo_sources.json`).
2. **Quote Limits**: Quoting from third-party brokerages or media reports is limited to $\le 2$ sentences, with explicit attribution and no wholesale reproduction.
3. **Primary Data Supremacy**: Exchange numbers (lot size, price band, subscription figures) are public domain regulatory data, but tabular arrangements and proprietary commentary must be original.

### Pillar 5: Grievance Redressal & Editorial Accountability
1. **Editorial & Corrections Policy**: Every page header/footer must provide direct links to [`/editorial-policy/`](https://ipobulletin.com/editorial-policy/), [`/corrections/`](https://ipobulletin.com/corrections/), and [`/contact-us/`](https://ipobulletin.com/contact-us/).
2. **Grievance Officer**: Contact details for editorial disputes and compliance queries must be publicly accessible and monitored weekly.

---

## 2. Pre-Publish Compliance Checklist

| Item | Rule | Status |
|---|---|---|
| **Disclaimer** | Complete statutory disclaimer block present at end of article | Mandatory |
| **No Advice** | Zero buy/sell/hold/verdict/target price keywords | Mandatory |
| **AI Label** | Featured image carries visible AI-generated pill + XMP metadata | Mandatory |
| **Primary Sourcing** | Key IPO parameters match official SEBI RHP/DRHP or exchange data | Mandatory |
| **DPDP Privacy** | No customer/subscriber PII exposed anywhere in the post | Mandatory |
| **Byline** | Corporate byline `"Team IPO Bulletin"`, no unverified individual | Mandatory |

---

## 3. Compliance Examples

### Bad Example (Violation):
> **Headline**: *Swiggy IPO: Must Apply for Guaranteed 40% Listing Gain!*
> **Excerpt**: *Our investment verdict is strong buy. We set a 1-year target price of ₹550.*
> **Why it fails**: Violates SEBI RA regulations (unauthorized buy recommendation, fabricated price target, misleading guaranteed gain claim, missing disclaimer).

### Good Example (Compliant):
> **Headline**: *Swiggy IPO: Price Band ₹371–₹390, Key Dates & GMP Trends*
> **Excerpt**: *Swiggy opens for bidding on November 6. Review confirmed issue size, peer valuation against Zomato, and grey market sentiment.*
> **Disclaimers**: Includes standard non-advisory disclaimer and links to official SEBI DRHP filing.
