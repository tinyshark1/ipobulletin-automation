# Canonical Article Template (`article_template.md`)

**Target Length**: 800–1,200 words  
**Output Format**: Semantic HTML fragment (`content_html`) inside the generator JSON payload  
**Rules**:
- Omit any table row whose value is missing or unconfirmed (`content/empty_rows.py`).
- Omit the Peer Comparison section completely if verified peer valuation figures are not in the dossier.
- Every milestone date must match the verified dossier or exchange feed (`content/date_grounding.py`).
- Include at least one official primary source link (`nseindia.com`, `bseindia.com`, `sebi.gov.in`, `rbi.org.in`, `sec.gov`, or `londonstockexchange.com`).

---

## HTML Structure Template

```html
<!-- 1. EXECUTIVE DIRECT ANSWER WITH DATELINE (60-90 words) -->
<p class="ipo-direct-answer" style="text-align: left;">
  <strong>MUMBAI, [MONTH DD, YYYY]</strong> — [Company Name] ([Board: Mainboard / NSE Emerge / BSE SME]) [concise 2-3 sentence summary stating the exact corporate event, verified issue size in ₹ Crore, price band, or financial result, and the primary exchange/regulator filing reference].
</p>

<!-- 1B. EXECUTIVE KEY TAKEAWAYS BOX (3 scannable bullets for readers & AI Overviews) -->
<div class="ipo-key-takeaways" style="margin: 18px 0 24px 0; padding: 16px 20px; background: rgba(56, 189, 248, 0.07); border-left: 4px solid #0284c7; border-radius: 6px; border: 1px solid rgba(56, 189, 248, 0.22); border-left-width: 4px; text-align: left;">
  <p style="margin: 0 0 8px 0; font-size: 0.86rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #38bdf8; text-align: left;">Key Takeaways at a Glance</p>
  <ul style="margin: 0; padding-left: 18px; font-size: 0.92rem; color: inherit; line-height: 1.6; text-align: left;">
    <li><strong>Issue &amp; Valuation Snapshot:</strong> [Exact issue size in ₹ Crore, price band ₹Low–₹High, or core corporate action metric].</li>
    <li><strong>Timeline &amp; Lot Economics:</strong> [Confirmed open/close/listing dates and minimum 1-lot retail outlay in ₹].</li>
    <li><strong>Filing &amp; Market Context:</strong> [Primary regulator/exchange filing source and verified subscription or grey market tracking status].</li>
  </ul>
</div>

<!-- 2. KEY DATES & TIMELINE TABLE (Include ONLY rows with confirmed dates in the dossier) -->
<h2>[Company Name] IPO: Confirmed Schedule &amp; Key Dates</h2>
<p style="text-align: left;">
  According to the [Red Herring Prospectus (RHP) / exchange notice] filed with [SEBI / NSE / BSE] on [Exact Filing Date], the issue schedule is structured as follows:
</p>
<table style="width:100%; border-collapse: collapse; margin: 18px 0; font-size: 0.92rem; border: 1px solid rgba(148, 163, 184, 0.22);">
  <thead>
    <tr style="background-color: #0f172a; color: #ffffff;">
      <th style="padding: 10px 14px; text-align: left; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Milestone</th>
      <th style="padding: 10px 14px; text-align: right; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Confirmed Date</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Bidding Opens</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">[Month DD, YYYY]</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Bidding Closes</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">[Month DD, YYYY]</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Basis of Allotment</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">[Month DD, YYYY]</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Listing on [BSE / NSE]</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">[Month DD, YYYY]</td>
    </tr>
  </tbody>
</table>

<!-- 3. ISSUE STRUCTURE & RETAIL / HNI LOT ECONOMICS (Include ONLY confirmed rows) -->
<h2>Issue Structure, Price Band &amp; Lot Economics</h2>
<p style="text-align: left;">
  [120-160 words explaining the total issue size in ₹ Crore, the split between Fresh Issue and Offer for Sale (OFS) in plain English, the book-running lead managers (BRLMs), registrar, and quota reservation across QIB, NII, and Retail categories.]
</p>
<table style="width:100%; border-collapse: collapse; margin: 18px 0; font-size: 0.92rem; border: 1px solid rgba(148, 163, 184, 0.22);">
  <thead>
    <tr style="background-color: #0f172a; color: #ffffff;">
      <th style="padding: 10px 14px; text-align: left; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Parameter</th>
      <th style="padding: 10px 14px; text-align: right; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Verified Detail</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Price Band</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">₹[Low] – ₹[High] per share</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Total Issue Size</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">₹[X] Crore</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Minimum Lot Size</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">[N] Shares</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Minimum Retail Application (1 Lot)</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">₹[Amount] ([N] Shares)</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Minimum sNII (HNI) Application</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right; font-variant-numeric: tabular-nums;">₹[Amount] ([K] Lots / [Shares] Shares)</td>
    </tr>
    <tr>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Listing Exchanges</td>
      <td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right;">[BSE, NSE]</td>
    </tr>
  </tbody>
</table>

<!-- 4. GREY MARKET PREMIUM (GMP) & SUBSCRIPTION STATUS (100-150 words) -->
<h2>Grey Market Premium (GMP) &amp; Subscription Trends</h2>
<p style="text-align: left;">
  [State exact GMP in ₹ and % over upper price band from Chittorgarh and IPOWatch, or write "GMP data is not yet available from tracked sources." State verified QIB, NII, and Retail subscription multiples if bidding has opened.]
</p>

<!-- 5. BUSINESS MODEL, FINANCIAL PERFORMANCE & USE OF PROCEEDS (250-350 words) -->
<h2>Business Model, Financial Track Record &amp; Objects of the Issue</h2>
<p style="text-align: left;">
  [Detailed plain-English analysis of what the company makes or sells, revenue streams, customer concentration, manufacturing or tech footprint, and how Fresh Issue proceeds will be deployed—e.g., debt repayment, capex, working capital.]
</p>
<p style="text-align: left;">
  [Multi-year financial performance from the DRHP/RHP: revenue from operations, EBITDA margin, profit after tax (PAT), net worth, and total borrowings across FY24, FY25, and latest stub period, citing the official exchange/SEBI filing link.]
</p>

<!-- 6. OPTIONAL: PEER VALUATION COMPARISON (Include ONLY if verified peer data is in the dossier) -->
<h2>Sector Peer Valuation Context</h2>
<p style="text-align: left;">
  [Comparison of post-issue P/E, RoNW, and revenue scale against listed sector peers from the RHP peer table.]
</p>

<!-- 7. KEY STRENGTHS & RISK FACTORS (150-200 words) -->
<h2>Key Operational Strengths &amp; Risk Factors</h2>
<h3 style="text-align: left;">Core Strengths Disclosed in the Filing</h3>
<ul>
  <li style="text-align: left;"><strong>[Strength 1]:</strong> [Concrete factual point with verified numbers from the filing.]</li>
  <li style="text-align: left;"><strong>[Strength 2]:</strong> [Concrete factual point with verified numbers from the filing.]</li>
  <li style="text-align: left;"><strong>[Strength 3]:</strong> [Concrete factual point with verified numbers from the filing.]</li>
</ul>
<h3 style="text-align: left;">Key Risks to Monitor</h3>
<ul>
  <li style="text-align: left;"><strong>[Risk 1]:</strong> [Specific risk disclosed in the RHP, e.g., working capital intensity, client concentration, regulatory litigation.]</li>
  <li style="text-align: left;"><strong>[Risk 2]:</strong> [Specific risk disclosed in the RHP.]</li>
  <li style="text-align: left;"><strong>[Risk 3]:</strong> [Specific risk disclosed in the RHP.]</li>
</ul>

<!-- 8. NEUTRAL "WHAT TO CHECK BEFORE APPLYING" BOX (No advice, no verdict) -->
<div class="ipo-check-before-applying" style="margin: 28px 0; padding: 16px 20px; background: rgba(148, 163, 184, 0.08); border-left: 4px solid #64748b; border-radius: 6px; border: 1px solid rgba(148, 163, 184, 0.25); border-left-width: 4px; text-align: left;">
  <p style="margin: 0 0 8px 0; font-size: 0.9rem; font-weight: 700; color: inherit; text-align: left;">What to check before applying</p>
  <ul style="margin: 0; padding-left: 18px; font-size: 0.88rem; color: inherit; line-height: 1.6; text-align: left;">
    <li>Compare the upper-band P/E and Return on Net Worth (RoNW) against listed peers in the RHP.</li>
    <li>Check the split between Fresh Issue proceeds (growth capital/debt reduction) and Offer for Sale (shareholder exit).</li>
    <li>Review cash flow from operations alongside reported net profit across the last three financial years.</li>
    <li>Read the outstanding litigation and contingent liability disclosures in the Risk Factors section of the RHP.</li>
  </ul>
</div>

<!-- 9. FREQUENTLY ASKED QUESTIONS (3 factual Q&As for readers & AI search) -->
<h2 style="text-align: left;">Frequently Asked Questions</h2>
<h3 style="text-align: left;">What should investors check before applying for the [Company Name] IPO?</h3>
<p style="text-align: left;">
  Investors should review the official Red Herring Prospectus (RHP) for the price band, minimum lot outlay, post-issue P/E valuation relative to listed peers, operating cash flow trends, and how the fresh issue proceeds will be utilized.
</p>
<h3 style="text-align: left;">What is the lot size and minimum investment for the [Company Name] IPO?</h3>
<p style="text-align: left;">
  [Exact factual answer from the dossier, or state that lot size and minimum application outlay will be confirmed upon RHP price band announcement.]
</p>
<h3 style="text-align: left;">Where will [Company Name] shares list and how can applicants check allotment status?</h3>
<p style="text-align: left;">
  The shares are proposed to list on [BSE and NSE / NSE Emerge / BSE SME]. Once the basis of allotment is finalized, applicants can verify their status on the official registrar portal ([Registrar Name]) or via the BSE/NSE IPO application check pages.
</p>

<!-- 10. MANDATORY SEBI COMPLIANCE & STATUTORY DISCLAIMER -->
<div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px; text-align: left;">
  <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308; text-align: left;">SEBI Compliance &amp; Statutory Disclaimer</p>
  <p style="margin: 0; font-size: 0.84rem; color: inherit; opacity: 0.88; line-height: 1.6; text-align: left;">The information and analysis presented on IPO Bulletin (ipobulletin.com) are for informational and educational purposes only and do not constitute financial, investment, or legal advice. Securities market investments are subject to market risks; please read all offer documents (DRHP/RHP) thoroughly before committing capital. Grey Market Premium (GMP) figures are unofficial, unregulated street estimates. Always consult a SEBI-registered investment advisor before making financial decisions.</p>
</div>

<!-- 11. HONEST SOURCES FOOTER -->
<p style="margin-top: 14px; font-size: 0.8rem; opacity: 0.75; text-align: left;">
  Sources referenced: [List only actual sources used, e.g., NSE India, BSE India, SEBI DRHP/RHP filing, Chittorgarh].
</p>
```
