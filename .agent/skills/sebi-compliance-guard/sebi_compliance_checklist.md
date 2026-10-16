# SEBI Compliance & Regulatory Audit Checklist

Every published article and landing page on **IPO Bulletin (`ipobulletin.com`)** must pass this scorecard.

## 1. Regulatory Non-Advisory Audit (Pass / Fail)

- [ ] **No Buy / Sell / Hold Imperatives**: Article contains no explicit investment advice imperatives (e.g. "buy this stock", "must apply", "avoid this IPO", "subscribe now", "our verdict"). Descriptive factual usage such as "retail portion subscribed 2.4x" or "offer for sale" is permitted.
- [ ] **No Target Prices**: No speculative price targets (`target price ₹X`, `expected 1-year valuation ₹Y`).
- [ ] **No Guaranteed Gains**: Zero claims of guaranteed returns, assured allotment, or risk-free profits.
- [ ] **No "Investment Verdict"**: Analytical sections do not conclude with a subjective investment decree.
- [ ] **Non-Advisory Disclaimer**: Contains the full SEBI non-registration disclaimer block with reference to SEBI RA & IA regulations.

## 2. Media & AI Transparency Audit

- [ ] **AI-Generated Label**: Featured image has the visible `"AI-generated illustration"` pill.
- [ ] **IPTC / XMP Metadata**: Image file contains `DigitalSourceType = trainedAlgorithmicMedia`.
- [ ] **No Real Face Depictions**: Image portrays anonymous figures (from behind, silhouetted, or out of focus).
- [ ] **No Infringing Logos**: Image contains no AI-generated corporate trademarks, logos, or readable text.

## 3. Data & Privacy Audit (DPDP Act 2023)

- [ ] **Zero PII Exposure**: No email addresses, phone numbers, or user IP logs in post content or JSON payloads.
- [ ] **Unsubscribe Facility**: Any automated emails generated from this post include valid `{unsubscribe_url}`.
- [ ] **Encrypted Storage**: Subscriber records stored in password-protected WP database options, never public files.

## 4. Fair Use & Sourcing

- [ ] **Primary Filing Grounded**: Issue dates, price band, lot size, and offer structure traced to SEBI DRHP/RHP or NSE/BSE feeds.
- [ ] **Short Sourced Quotes**: Direct quotes from brokerages or executives limited to $\le 2$ sentences with attribution.
