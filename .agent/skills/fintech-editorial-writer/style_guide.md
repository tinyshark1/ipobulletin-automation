# IPO Bulletin Editorial Style Guide (`style_guide.md`)

**Publication**: IPO Bulletin (`https://ipobulletin.com`)  
**Byline Identity**: `Team IPO Bulletin` (`https://ipobulletin.com/about-us/`)  
**Target Length**: **800–1,200 words** per article  
**Jurisdiction & Currency**: India (`en-IN`), Indian Rupee (`₹`), IST (`UTC+5:30`)

---

## 1. Editorial Voice & Plain-English Principles (Writing Engine v2)
1. **The Voice**: "A sharp friend who works in markets explaining it over chai." Calm, direct, jargon-free, authoritative yet completely conversational.
2. **The Lead**: Must state the one key number + why it matters, in **<= 2 sentences**.
3. **The "In Short" Box**: Every post starts with a 3-line executive takeaway:
   - *What happened* (Exact core number in 1 clear sentence).
   - *What it means for you* (Concrete ₹ impact or valuation context).
   - *What's next* (Upcoming date and milestone to check).
4. **Concrete Rupee Examples**: Always include real-world math (e.g. 1 lot ₹14,850, portfolio impact in ₹).
5. **Story-Type Templates**: Use the right template for the story (IPO vs Market Move vs Explainer Guide). Never insert "Lot Economics" or "Issue Snapshot" tables into market index moves or educational explainers!
6. **Calendar & Quarter Accuracy**: In India, earnings announced in October are **Q2 FY27** results, NOT Q3.
7. **Zero Banned Filler & Zero Hype**:
   - Never use banned corporate boilerplate: *"signals returning confidence among market participants"*, *"navigating choppy waters"*, *"strategic catalyst"*, *"bolsters"*, *"decoding"*.
   - Never open or close sections with filler transitions (*"In the fast-paced world of Indian equities"*, *"Delving deeper"*, *"It is worth noting"*, *"In conclusion"*).
   - Never use sensational adjectives (*"blockbuster"*, *"skyrocketing"*, *"mouth-watering"*, *"multibagger"*). Let the verified numbers speak for themselves.

---

## 2. Headline Engineering Rules
1. **Format**: `[Primary Entity Name]: [Concrete Factual Hook & Key Metric]` (separated by a colon `:` or em-dash `—`).
2. **Length**: **55 to 85 characters** so headlines do not truncate in Google Search or Google Discover.
3. **Zero Wire Duplication**: Never copy or lightly paraphrase headlines from RSS feeds (*Moneycontrol*, *Economic Times*, *Livemint*, *Reuters*).
4. **No Encoded Symbols or Unstable Prices in URL Slugs**:
   - Titles may use `₹` and `&` (rendered via single-escaped HTML), but URL slugs must be clean ASCII (`rs-` or word-only, no `%e2%82%b9` rupee encoding, no double `&amp;`).
5. **Seven Approved Headline Frameworks (Rotate for Variety)**:
   - *Valuation & Peers*: `[Company] IPO: Valuation Analysis, Sector Peer Benchmarks & P/E Context`
   - *Price Band & Structure*: `[Company] IPO: Price Band, Issue Size & Key Offer Details`
   - *Business Model & Anchor Book*: `Inside the [Company] IPO: Revenue Mix, Order Book & Key Risks`
   - *Listing Day Review (within 7 days of listing)*: `[Company] Lists at [X]% Premium: Debut Trade & Post-Listing Metrics`
   - *Subscription Update*: `[Company] IPO Subscribed [X]x: QIB, HNI & Retail Demand Breakdown`
   - *Corporate Action / Results*: `[Company] Q2 Results: Revenue Rises [X]%, Margin & Balance Sheet Review`
   - *Sector / Market Move*: `Why [Company] Shares Moved [X]%: Order Book & Financial Drivers`

---

## 3. Numbers, Currency & Date Formatting
1. **Indian Numbering System**:
   - Use **`₹ Crore`** and **`₹ Lakh`** for Indian rupee amounts (e.g., `₹1,250 Crore`, `₹14,850`).
   - Include USD (`$`) only when covering global tech/markets or when quoting an international filing alongside the rupee equivalent.
   - Always format numbers with Indian comma separators (`₹1,45,000` or `₹2.05 Lakh`).
2. **Strict Grounding (Never Guess)**:
   - Every number in prose and tables must match the verified ground-truth dossier or exchange feed.
   - If a field (such as GMP, P/E, or allotment ratio) is not yet available, **omit that table row** (`content/empty_rows.py`). Never print `"N/A"`, `"TBA"`, `"—"`, or `"Pending"` in a data table.
   - In narrative text, if GMP is not yet active, state plainly: *"GMP data is not yet available from tracked sources."*
3. **Datelines & Calendar Precision**:
   - Open the lead paragraph with a capitalized dateline and exact calendar date:
     `<p style="text-align: left;"><strong>MUMBAI, OCTOBER 10, 2026</strong> — ...</p>`
   - Never use unanchored relative words (*"yesterday"*, *"recently"*, *"last week"*, *"soon"*). Always write the exact calendar date (`"On October 9, 2026..."`).
   - Never state unverified future IPO milestone dates. If an IPO is at the DRHP stage and bidding dates are not announced, state that bidding dates will be declared after RHP filing with the Registrar of Companies (RoC).

---

## 4. Typography, Tables & Dark Mode HTML Rules
1. **Text Alignment**:
   - All headings (`<h2>`, `<h3>`) and paragraphs (`<p>`, `<li>`) must be left-aligned (`text-align: left;`). Never use `text-align: justify;`.
2. **Table Alignment**:
   - Label/text columns: `text-align: left;`
   - Numeric columns (prices, `₹` amounts, percentages, multiples, lot sizes): `text-align: right; font-variant-numeric: tabular-nums;`
3. **Dark Mode Compatibility**:
   - Never hardcode dark text colors (`#000`, `#333`, `#0f172a`, `#1e293b`) on `<p>`, `<li>`, `<h2>`, `<h3>`, or `<td>`.
   - Use `color: inherit;` on table cells and callout body text, and `border: 1px solid rgba(148, 163, 184, 0.22);` on table borders.

---

## 5. Primary Sources, Internal Links & SEBI Compliance
1. **Primary Source Requirement**:
   - Every IPO or filing article must include a clickable link to the official exchange or regulator page (`nseindia.com`, `bseindia.com`, `sebi.gov.in`, `rbi.org.in`, `sec.gov`, or `londonstockexchange.com`).
2. **Internal Hub Links**:
   - Link the company's first mention to its IPO Hub (`/ipo/<slug>/`) or Stock Hub (`/stock/<symbol>/`) and relevant index hubs (`/index/nifty-50/`).
3. **SEBI Finfluencer & Research Analyst Compliance**:
   - Zero recommendations: Never tell readers whether to apply, subscribe, buy, sell, hold, or avoid.
   - Zero suitability labels: Never output `"Suitable For: Long-term investors"` or `"Risk Level: Medium"`.
   - When quoting a SEBI-registered brokerage's research note, attribute it strictly as third-party news (*"In a research note dated October 9, 2026, Motilal Oswal stated..."*) without endorsing it.
   - Always include the neutral **"What to check before applying"** checklist box and the **SEBI Compliance & Statutory Disclaimer** box.
   - Close with `"Sources referenced: [only the actual sources used in the article]"`.
