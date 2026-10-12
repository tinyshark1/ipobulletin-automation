# Neil Patel SEO & AI Visibility — Element-by-Element Editorial Guide (`elements_guide.md`)

Every IPO Bulletin article must incorporate the following **8 Elements** to maximize organic rankings on Google Search, card visibility on Google Discover, and direct citations inside Google AI Overviews, Perplexity, ChatGPT Search, and Gemini.

---

## Element 1: Executive Key Takeaways Box (`<div class="ipo-key-takeaways">`)
**Why it works (NP Digital Dwell-Time & GEO Research)**: Readers and AI summarization engines scan the top 20% of a page first. A structured 3-bullet "Key Takeaways" box immediately below the opening dateline paragraph increases reader time-on-page and gives LLMs pre-packaged bullet points to cite.

**HTML Pattern (place immediately after the opening `<p class="ipo-direct-answer">` paragraph)**:
```html
<div class="ipo-key-takeaways" style="margin: 18px 0 24px 0; padding: 16px 20px; background: rgba(56, 189, 248, 0.07); border-left: 4px solid #0284c7; border-radius: 6px; border: 1px solid rgba(56, 189, 248, 0.22); border-left-width: 4px; text-align: left;">
  <p style="margin: 0 0 8px 0; font-size: 0.86rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #38bdf8; text-align: left;">Key Takeaways at a Glance</p>
  <ul style="margin: 0; padding-left: 18px; font-size: 0.92rem; color: inherit; line-height: 1.6; text-align: left;">
    <li><strong>Issue &amp; Valuation Snapshot:</strong> [Exact issue size in ₹ Crore, price band ₹X–₹Y, or core corporate action metric].</li>
    <li><strong>Timeline &amp; Lot Economics:</strong> [Confirmed open/close/listing dates and minimum 1-lot retail outlay in ₹].</li>
    <li><strong>Filing &amp; Market Context:</strong> [Primary regulator/exchange filing source and verified subscription or grey market tracking status].</li>
  </ul>
</div>
```

---

## Element 2: GEO Atomic Direct-Answer Lead (`<p class="ipo-direct-answer">`)
**Why it works (Generative Engine Optimization)**: AI Overviews and Perplexity extract self-contained 40–75 word passages that answer *Who, What, When, How Much, and Where* in a single block without pronoun ambiguity.

**Rules**:
1. Always add `class="ipo-direct-answer"` to the first `<p>` paragraph.
2. Begin with the capitalized dateline (`<strong>MUMBAI / NEW DELHI, [MONTH DD, YYYY]</strong> —`).
3. Within 40–75 words, state the full company name, board (`Mainboard` / `NSE Emerge` / `BSE SME`), exact ₹ Crore size or price band, confirmed calendar dates, and the primary filing authority (`SEBI`, `NSE`, or `BSE`).

---

## Element 3: High-Citation Data & Comparison Tables (`<table>` + `Dataset` Schema)
**Why it works (NP Digital AI Search Citation Study)**: Original Data Tables (82% AI citation rate) and Comparison Matrices (76% AI citation rate) are the #1 and #2 most-cited content formats in AI search.

**Rules**:
1. Include at least **2 structured HTML `<table>` blocks** per article:
   - **Table 1**: Confirmed Schedule & Key Dates Timeline (`Milestone` | `Confirmed Date`).
   - **Table 2**: Key Issue Details & Retail/sNII Lot Economics (`Parameter` | `Verified Detail`).
   - **Table 3 (when verified peer data exists in dossier)**: Sector Peer Valuation Comparison (`Company / Peer` | `P/E Ratio` | `Market Cap / Issue Size` | `Key Note`).
2. Never include placeholder rows (`N/A`, `TBA`, `Pending`). Omit any row whose figure is unconfirmed.
3. Left-align text labels (`text-align: left;`) and right-align numeric values (`text-align: right; font-variant-numeric: tabular-nums;`).

---

## Element 4: AEO Conversational Question Subheadings (6–10 Words)
**Why it works (Answer Engine Optimization)**: Google AI Overviews and Featured Snippets trigger heavily on 6–10 word conversational questions.

**Rules**:
1. Frame the `<h3>` items under `<h2>Frequently Asked Questions</h2>` (and at least one analytical section subheading where natural) as natural 6–10 word investor questions containing the company name.
2. Immediately follow every `<h3>` question with a **direct 2-to-3 sentence factual answer paragraph (`<p>`)** where the first sentence directly states the number, date, or rule before elaborating.

---

## Element 5: Machine-Validated Authority & Primary Source Citations
**Why it works (E-E-A-T & LLM Verification)**: Search engines and LLMs cross-check financial articles against primary regulatory domains and corroborated market trackers.

**Rules**:
1. Include at least one direct `<a href="...">` link to an official regulator or exchange domain (`nseindia.com`, `bseindia.com`, `sebi.gov.in`, `rbi.org.in`) in the body prose.
2. Attribute specific metrics to their named source inline (e.g., *"According to the Red Herring Prospectus (RHP) filed with SEBI..."*, *"Exchange bidding data on NSE India shows..."*, *"Primary market trackers Chittorgarh and IPOWatch report..."*).
3. List only genuinely used sources in the final `Sources referenced:` footer line.

---

## Element 6: Inline Plain-English Financial Definitions
**Why it works (Zero-Click & Voice Search Capture)**: Defining capital-market acronyms inline on first mention captures long-tail definitional queries and improves readability for retail investors.

**Rules**:
- Whenever using a primary-market term for the first time (`Offer for Sale (OFS)`, `Fresh Issue`, `Qualified Institutional Buyers (QIB)`, `Small Non-Institutional Investors (sNII)`, `Anchor Investor`, `Red Herring Prospectus (RHP)`, `ASBA`, `T+3 listing timeline`, `Return on Net Worth (RoNW)`), include a brief parenthetical or appositive plain-English explanation of what it means for the investor.

---

## Element 7: Topic Cluster Pillar-Spoke Internal Link Matrix
**Why it works (Search Everywhere & Topical Authority)**: Internal links from daily news spokes to evergreen Pillar Hubs pass PageRank and tell Google which pages on `ipobulletin.com` are canonical category hubs.

**Rules**:
- Weave 2 to 3 contextual internal links into the analytical paragraphs pointing to IPO Bulletin's live Pillar Hubs (`/ipo-calendar/`, `/open-ipos/`, `/upcoming-ipos/`, `/gmp-updates/`, `/check-allotment/`, `/listed-ipos/`, `/indian-indices/`) using descriptive, keyword-rich anchor text (never generic *"click here"* or *"read more"*).

---

## Element 8: High-CTR Entity-First Headlines, High-Volume Keyword Modifiers & Meta Excerpts
**Why it works (Ubersuggest Search Intent & Google Discover CTR)**: Abstract editorial phrases (*"Market Entry"*, *"Strategic Shifts"*, *"Market Opportunity"*) have zero search volume. Retail and institutional investors search for concrete primary-market and equity modifiers.

**Mandatory High-Ranking Keyword Clusters by Topic Type**:
1. **Mainboard & SME IPO Articles (Open / Upcoming / Price Band)**:
   - **Title Keywords**: `[Company Name] IPO`, `Price Band`, `Issue Dates`, `Lot Size`, `GMP Today` (or `GMP`), `Subscription`, `RHP Analysis`.
   - **Formula**: `[Company] IPO: Price Band ₹[X]–₹[Y], Issue Dates, Lot Size, GMP & RHP Details`
2. **SEBI DRHP / RHP Approval & Pipeline Articles**:
   - **Title Keywords**: `[Company Name] IPO`, `SEBI DRHP / RHP`, `₹[X] Cr Issue Size`, `Dates`, `Financials`.
   - **Formula**: `[Company] IPO: SEBI [DRHP/RHP] Approval, ₹[X] Cr Issue Size, Dates & Financials`
3. **IPO Allotment & Listing Debut Articles**:
   - **Title Keywords**: `[Company Name] IPO Listing / Allotment`, `NSE/BSE Listing Price`, `Listing Gains %`, `GMP`.
   - **Formula**: `[Company] IPO Listing: Debuts at [X]% Premium on NSE/BSE, Issue Price & Post-Listing Analysis`
4. **Listed Equities, Earnings & Corporate Actions**:
   - **Title Keywords**: `[Company Name] Share Price`, `Q1/Q2/Q3/Q4 Results`, `Net Profit`, `Order Book`, `Dividend / Valuation`.
   - **Formula**: `[Company] Share Price & [Catalyst/Results]: Revenue Growth, Valuation & NSE/BSE Filing`
5. **Meta Description (`excerpt`, 140–160 characters)**:
   - Front-load the exact entity name and weave at least **3 high-intent search modifiers** (`IPO dates`, `price band`, `lot size`, `GMP today`, `QIB/NII/Retail subscription status`, `allotment check`, or `share price & financials`) alongside verified numbers from the dossier.
6. **Subheadings (`<h2>` / `<h3>`) & Body Copy**:
   - Replace generic headings (*"Overview"*, *"Details"*) with entity + keyword headings:
     - `<h2>[Company Name] IPO Dates, Issue Schedule &amp; Allotment Timeline</h2>`
     - `<h2>[Company Name] IPO Price Band, Issue Size &amp; Retail/HNI Lot Size</h2>`
     - `<h2>[Company Name] IPO GMP Today (Grey Market Premium) &amp; Subscription Status</h2>`
     - `<h2>[Company Name] Business Model, RHP Financial Performance &amp; Peer Valuation (P/E)</h2>`
