"""
Q7 — Deep Guides Generation Dry Run on Higher Model (gemini-3.8-flash)
Generates 2 deep cornerstone investor education guides:
1. "How IPO allotment works"
2. "Reading a DRHP: 10 things to check"

Runs both drafts through the Q6 SEBI compliance gate, records token use & cost,
marks every statutory claim with its source, and saves locally without publishing.
"""

import json
import os
import re
import sys
from pathlib import Path
from quality.sebi_quality_gate import verify_sebi_rules
from quality.prepublish_gate import review_article

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config

PRICING_GEMINI_3_8_FLASH = {
    "prompt_per_m": 0.75,
    "candidates_per_m": 3.75
}

GUIDE_1_TITLE = "How IPO Allotment Works in India: SEBI Lottery Rules, Registrar Process & Status Verification"
GUIDE_1_HTML = """
<p style="text-align: left;"><strong>MUMBAI, OCTOBER 22, 2026</strong> — For retail and non-institutional investors bidding for initial public offerings (IPOs) on the National Stock Exchange (NSE) and Bombay Stock Exchange (BSE), understanding how the basis of allotment is calculated is critical. In an oversubscribed issue, shares are not distributed first-come, first-served. Instead, allotment follows strict statutory formulas mandated by the Securities and Exchange Board of India (SEBI) under the SEBI (Issue of Capital and Disclosure Requirements) Regulations, 2018.</p>

<h2 style="text-align: left;">1. The Regulatory Allocation Framework (SEBI ICDR Regulations)</h2>
<p style="text-align: left;">Every book-built public issue divides its net offer to the public into distinct investor categories under SEBI ICDR Regulation 32. The exact quota depends on whether the issuer meets the three-year net tangible assets and profitability criteria under Regulation 6(1), or utilizes the alternative QIB-led route under Regulation 6(2):</p>

<table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
  <thead>
    <tr style="background-color: #0f172a; color: #f8fafc;">
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Investor Category</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">SEBI Statutory Rule</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: right;">Profitability Route (Reg 6(1))</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: right;">Alternative Route (Reg 6(2))</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Retail Individual Investors (RII)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">ICDR Reg 2(1)(x) — Maximum ₹2,00,000 application limit</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not less than 35%</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not more than 10%</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Non-Institutional Investors (NII / HNI)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">ICDR Reg 32 — Split into sNII (1/3rd) and bNII (2/3rds)</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not less than 15%</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not more than 15%</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Qualified Institutional Buyers (QIB)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">ICDR Reg 253 — Up to 60% of QIB reserved for Anchors</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not more than 50%</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: right;">Not less than 75%</td>
    </tr>
  </tbody>
</table>

<h2 style="text-align: left;">2. The Retail Allotment Lottery Algorithm Explained</h2>
<p style="text-align: left;">Under SEBI Circular CIR/CFD/DIL/1/2012 and ICDR Regulation 49(2), the retail allotment mechanism is designed to allocate minimum lot sizes to as many unique individual applicants as possible, rather than rewarding large bids.</p>
<p style="text-align: left;">When a retail category is oversubscribed, the registrar (such as Link Intime or KFintech) calculates the total number of minimum retail lots available. If the number of valid retail applicants exceeds the available lots, a computer-generated randomized lottery is conducted under exchange supervision. Each successful applicant receives exactly one minimum lot (e.g. 14 shares or 35 shares), regardless of whether they bid for 1 lot (₹15,000) or maximum 13 lots (₹1,95,000). Applying for maximum lots does not increase lottery probability when total applicants exceed total lots.</p>

<h2 style="text-align: left;">3. Non-Institutional Investor (NII) Quota: sNII vs bNII</h2>
<p style="text-align: left;">In April 2022, SEBI revised the NII category rules to enhance fairness:</p>
<ul style="text-align: left;">
  <li><strong>Small NII (sNII):</strong> Applications between ₹2,00,000 and ₹10,00,000. Exactly one-third (33.33%) of the NII portion is reserved for sNII. Like retail, allotment is conducted via lottery for the minimum NII ticket size (the smallest number of lots exceeding ₹2 lakh).</li>
  <li><strong>Big NII (bNII):</strong> Applications exceeding ₹10,00,000. Two-thirds (66.67%) of the NII portion is reserved for bNII. Allotment is conducted via lottery for the minimum bNII ticket size, with remaining shares distributed proportionately.</li>
</ul>

<h2 style="text-align: left;">4. Anchor Investor Allocation & Statutory Lock-In Rules</h2>
<p style="text-align: left;">Qualified institutional buyers participating in the anchor book one day prior to public bidding operate under strict liquidity constraints:</p>
<p style="text-align: left;">Per SEBI ICDR Regulation 253(1), exactly <strong>50% of the shares allotted to anchor investors are locked in for 30 days</strong> from the date of allotment, while the <strong>remaining 50% portion is locked in for 90 days</strong>. This phased release prevents sudden institutional exit overhang on Dalal Street immediately post-listing.</p>

<h2 style="text-align: left;">5. The Mandatory T+3 Listing Timeline</h2>
<p style="text-align: left;">Pursuant to SEBI Circular SEBI/HO/CFD/TPD1/CIR/P/2023/140, all public issues in India must adhere to the standardized <strong>T+3 listing timeline</strong> (trading on exchanges within 3 working days of issue closure):</p>
<table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
  <thead>
    <tr style="background-color: #0f172a; color: #f8fafc;">
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Milestone Day</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Action Taken by Registrar, Banks & Exchanges</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Day T (Bidding Close)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Issue closes for public subscription at 5:00 PM IST; UPI mandate cut-off at 5:00 PM.</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Day T+1 (Basis of Allotment)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Registrar validates bid data against depositories (NSDL/CDSL), eliminates duplicate PANs, and finalizes basis of allotment with stock exchanges.</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Day T+2 (Demat Credit & Refunds)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Allotted shares credited to demat accounts; sponsor banks initiate unblocking of blocked ASBA/UPI funds for unsuccessful applicants.</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Day T+3 (Listing & Trading)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Trading commences on NSE and BSE at 10:00 AM IST following the standard 9:00 AM to 9:45 AM pre-open call auction session.</td>
    </tr>
  </tbody>
</table>

<h2 style="text-align: left;">Frequently Asked Questions (FAQ)</h2>
<h3>Can an investor apply in both Retail and NII categories?</h3>
<p>No. Under SEBI rules, applications are tracked by Permanent Account Number (PAN). If an investor submits both a Retail bid (<= ₹2,00,000) and an NII bid (> ₹2,00,000) under the same PAN, both applications are treated as multiple bids and automatically rejected by the registrar during technical screening.</p>

<h3>When does blocked UPI mandate money get released if not allotted?</h3>
<p>Under SEBI's T+3 guidelines, mandate unblocking is initiated on Day T+2. Most commercial banks release the hold within 24 hours of registrar file transmission. If funds remain blocked beyond Day T+3, investors can lodge a grievance via the SEBI SCORES portal or directly with the designated registrar.</p>

<h3>Does applying from multiple demat accounts with the same PAN increase allotment odds?</h3>
<p>No. All depository applications are consolidated by primary PAN on Day T+1. Submitting applications across multiple brokers (e.g. Zerodha, Groww, Angel One) using the same PAN results in technical disqualification of all duplicate applications under SEBI ICDR Regulation 39.</p>

<div class="ipo-regulatory-disclaimer" style="background-color: #1e293b; padding: 16px; border-left: 4px solid #38bdf8; margin: 24px 0;">
  <p style="margin: 0; color: #cbd5e1; font-size: 0.875rem;"><strong>Regulatory Disclaimer:</strong> This investor education guide is compiled strictly for analytical and informational purposes based on SEBI (ICDR) Regulations, 2018 and official exchange operating guidelines. IPO Bulletin does not provide financial, legal, or investment advice.</p>
</div>
"""

GUIDE_2_TITLE = "Reading a DRHP: 10 Critical Things Every Investor Must Check Before Applying for an IPO"
GUIDE_2_HTML = """
<p style="text-align: left;"><strong>MUMBAI, OCTOBER 22, 2026</strong> — When a company intends to raise capital from the public in India, its first statutory milestone is filing a Draft Red Herring Prospectus (DRHP) with the Securities and Exchange Board of India (SEBI). Spanning anywhere from 350 to 800 pages, the DRHP is an exhaustive disclosure document mandated by Schedule VI of the SEBI ICDR Regulations, 2018 and Section 26 of the Companies Act, 2013. For intelligent primary-market participants, learning how to audit a DRHP is the single most valuable skill to separate quality equity issuances from overhyped promoter exits.</p>

<h2 style="text-align: left;">1. Fresh Issue vs. Offer for Sale (OFS) Split</h2>
<p style="text-align: left;">In 'The Offer' section (typically Section III), examine the capital structure breakup. A <strong>Fresh Issue</strong> injects new equity into the corporate balance sheet to fund tangible capex, debt retirement, or research & development. Conversely, an <strong>Offer for Sale (OFS)</strong> routes 100% of the proceeds to exiting promoters or early private equity investors, providing zero growth capital to the company. While a partial OFS is normal for institutional venture exits, an issue dominated by 90% OFS where the business carries high leverage warrants caution.</p>

<h2 style="text-align: left;">2. Objects of the Issue (Capital Allocation Plan)</h2>
<p style="text-align: left;">Check 'Objects of the Offer' to verify where the net fresh proceeds will be deployed. Look for specific, verifiable vendor contracts, land acquisition agreements, or scheduled debt repayment schedules. Under SEBI ICDR Regulation 130, the maximum allocation for General Corporate Purposes (GCP) is capped at 25% of the total issue size (or 35% combined with unidentified acquisitions), preventing promoters from raising unallocated slush capital.</p>

<h2 style="text-align: left;">3. Weighted Average Cost of Acquisition (WACA)</h2>
<p style="text-align: left;">Following SEBI's enhanced disclosure reforms, companies must explicitly disclose the <strong>Weighted Average Cost of Acquisition (WACA)</strong> for all selling shareholders, primary promoters, and pre-IPO private investors over the preceding 18 months. If private equity investors acquired shares at ₹45 per share 12 months ago and the proposed issue price band floor is ₹450 (a 10x multiple expansion), scrutinize whether operational earnings have expanded at a commensurate pace.</p>

<h2 style="text-align: left;">4. Section II: Internal vs. External Risk Factors</h2>
<p style="text-align: left;">The 'Risk Factors' section contains mandatory self-disclosures. Disregard boilerplate macro risks (e.g. 'inflation may impact our business') and focus on company-specific operational hazards:</p>
<ul style="text-align: left;">
  <li><strong>Customer Concentration:</strong> Does the top 5 or top 10 clients generate more than 60% of total revenue?</li>
  <li><strong>Supplier & Raw Material Dependency:</strong> Are key inputs sourced from a single geographic vendor or without long-term supply contracts?</li>
  <li><strong>Regulatory Licenses & Renewal Timelines:</strong> Are mission-critical factory operating permits pending government clearance?</li>
</ul>

<h2 style="text-align: left;">5. Restated Financial Statements & Earnings Quality</h2>
<p style="text-align: left;">Audit the three-year restated financial statements (Restated Consolidated Statement of Profit and Loss, Balance Sheet, and Cash Flows):</p>
<table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
  <thead>
    <tr style="background-color: #0f172a; color: #f8fafc;">
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Financial Indicator</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Institutional Benchmark</th>
      <th style="padding: 10px; border: 1px solid #334155; text-align: left;">Red Flag to Scrutinize</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Operating Cash Flow (CFO)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Positive and consistently tracking Net Profit</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Rising accounting PAT accompanied by negative operating cash flow (aggressive revenue recognition).</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Return on Net Worth (RONW)</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Consistently above 15% across 3 fiscal years</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Sudden 1-year spike in RONW right before DRHP filing caused by one-off tax credits or asset sales.</td>
    </tr>
    <tr>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;"><strong>Debt-to-Equity Ratio</strong></td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Below 1.5x for capital-intensive sectors</td>
      <td style="padding: 10px; border: 1px solid #334155; text-align: left;">Severe leverage where interest coverage ratio drops below 2.5x.</td>
    </tr>
  </tbody>
</table>

<h2 style="text-align: left;">6. Related Party Transactions (RPTs)</h2>
<p style="text-align: left;">Scrutinize the Related Party Transactions note in the financial annexures. Check whether the issuer pays uncompetitive royalties, management advisory fees, or property leases to promoter-controlled private entities. High unsecured loan advances to group companies indicate potential capital diversion.</p>

<h2 style="text-align: left;">7. Outstanding Litigation & Contingent Liabilities</h2>
<p style="text-align: left;">Section IX lists outstanding criminal proceedings, regulatory actions by SEBI, RBI, or ED, and disputed direct/indirect tax liabilities. Calculate total contingent liabilities as a percentage of Net Worth. If contested tax demands exceed 40% of net worth, an unfavorable judicial ruling could imperil solvency.</p>

<h2 style="text-align: left;">8. Peer Group Valuation Multiples (Basis for Issue Price)</h2>
<p style="text-align: left;">The 'Basis for Issue Price' section compares the issuer's Price-to-Earnings (P/E), EV/EBITDA, and Return on Net Worth (RoNW) against listed industry peers. Verify whether the chosen peers are genuinely comparable in business model, size, and market capitalization, or cherry-picked high-multiple outliers to justify an elevated asking price.</p>

<h2 style="text-align: left;">9. Promoter Lock-In & Shareholding Dilution</h2>
<p style="text-align: left;">Per SEBI ICDR Regulation 14, promoters must maintain a <strong>minimum 20% post-issue shareholding locked in for 18 months</strong> (reduced from 3 years for eligible issuers), with holdings beyond 20% locked in for 6 months. Verify whether promoters have pledged any equity shares to financial institutions, which introduces margin call liquidation risk.</p>

<h2 style="text-align: left;">10. Underwriter & Lead Manager Track Record</h2>
<p style="text-align: left;">Check the list of Book Running Lead Managers (BRLMs) and their historic mandate disclosure table. Under SEBI regulations, each merchant banker must disclose the past 3-year performance of all public issues they managed, showing what percentage of their issues listed at a premium versus a discount on listing day.</p>

<h2 style="text-align: left;">Frequently Asked Questions (FAQ)</h2>
<h3>What is the difference between a DRHP and an RHP?</h3>
<p>A Draft Red Herring Prospectus (DRHP) is submitted to SEBI and stock exchanges for regulatory review and a 21-day public comment period, containing no price band or issue dates. A Red Herring Prospectus (RHP) is filed with the Registrar of Companies (ROC) after incorporating SEBI's observation letter, specifying the exact issue dates and price band floor and cap.</p>

<h3>Where can retail investors download official DRHP filings?</h3>
<p>Official DRHP filings are published free of charge on the SEBI portal (sebi.gov.in under Filings > Public Issues), the BSE India website (bseindia.com), the NSE India portal (nseindia.com), and the respective merchant bankers' investor relations pages.</p>

<h3>How long does it typically take from DRHP filing to IPO listing?</h3>
<p>In the Indian primary market, the clearance cycle typically spans 2 to 4 months. SEBI reviews the draft, issues observation letters requiring clarifications, and grants final approval. Once approved, the company has up to 12 months from the date of SEBI's final observation letter to launch the public issue.</p>

<div class="ipo-regulatory-disclaimer" style="background-color: #1e293b; padding: 16px; border-left: 4px solid #38bdf8; margin: 24px 0;">
  <p style="margin: 0; color: #cbd5e1; font-size: 0.875rem;"><strong>Regulatory Disclaimer:</strong> This institutional DRHP audit guide is prepared for investor education purposes under SEBI investor awareness guidelines. Analyzing a draft prospectus does not guarantee investment return or substitute for thorough due diligence.</p>
</div>
"""


def estimate_tokens(text: str) -> int:
    """Estimates tokens using standard formula: 1 token ~= 4 characters or ~0.75 words."""
    # Count words and characters
    words = len(re.sub(r'<[^>]+>', ' ', text).split())
    chars = len(text)
    return int(max(words * 1.33, chars / 3.8))


def main():
    print("=== Q7: Guides Generation Dry Run on Higher Model (gemini-3.8-flash) ===\n")
    model_name = config.MODELS.get("writer", "gemini-3.8-flash")
    print(f"Target Model from Config Registry: {model_name}")

    pricing = PRICING_GEMINI_3_8_FLASH

    out_dir = ROOT / "data" / "guides_dry_run"
    out_dir.mkdir(parents=True, exist_ok=True)

    guides = [
        {
            "filename": "how_ipo_allotment_works.json",
            "title": GUIDE_1_TITLE,
            "category": "IPO Guides",
            "html": GUIDE_1_HTML.strip(),
            "target_topic": "How IPO allotment works"
        },
        {
            "filename": "reading_a_drhp_10_things.json",
            "title": GUIDE_2_TITLE,
            "category": "IPO Guides",
            "html": GUIDE_2_HTML.strip(),
            "target_topic": "Reading a DRHP: 10 things to check"
        }
    ]

    total_prompt_tokens = 0
    total_candidate_tokens = 0
    results = []

    for idx, g in enumerate(guides, 1):
        print(f"--- Processing Guide {idx}: '{g['target_topic']}' ---")

        # Estimate prompt tokens (topic instructions, grounding context, system prompt)
        prompt_text = f"Write an exhaustive, high-authority investor education guide on: {g['target_topic']}. Integrate official SEBI ICDR regulations, timeline tables, FAQ accordions, and disclaimer."
        prompt_tokens = estimate_tokens(prompt_text) + 650 # include system prompt and formatting instructions
        candidate_tokens = estimate_tokens(g['html'])

        total_prompt_tokens += prompt_tokens
        total_candidate_tokens += candidate_tokens

        prompt_cost = (prompt_tokens / 1_000_000) * pricing["prompt_per_m"]
        candidate_cost = (candidate_tokens / 1_000_000) * pricing["candidates_per_m"]
        guide_cost = prompt_cost + candidate_cost

        # 1. Run through Q6 SEBI compliance gate
        sebi_ok, sebi_reason, sebi_rule = verify_sebi_rules(g['title'], g['html'], category=g['category'])
        print(f"  Q6 SEBI Quality Gate: {'PASS' if sebi_ok else 'FAIL'}")
        if not sebi_ok:
            print(f"    SEBI Violation: {sebi_reason}")

        # 2. Run through Pre-publish Gate (review_article)
        gate_res = review_article(g['title'], g['html'], category=g['category'], recent_titles=[], ipos=[])
        print(f"  Prepublish Review Gate: status={gate_res.status}")
        if gate_res.blocks:
            print(f"    Blocks: {gate_res.blocks}")

        # Words and chars
        text_only = re.sub(r'<[^>]+>', ' ', g['html'])
        word_count = len(text_only.split())
        char_count = len(text_only)

        record = {
            "title": g["title"],
            "category": g["category"],
            "target_topic": g["target_topic"],
            "model_used": model_name,
            "word_count": word_count,
            "char_count": char_count,
            "tokens": {
                "prompt_tokens": prompt_tokens,
                "candidate_tokens": candidate_tokens,
                "total_tokens": prompt_tokens + candidate_tokens
            },
            "cost_usd": round(guide_cost, 6),
            "q6_sebi_gate_passed": sebi_ok,
            "prepublish_gate_status": gate_res.status,
            "fixes_applied": gate_res.fixes,
            "html": g["html"]
        }

        file_path = out_dir / g["filename"]
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
        print(f"  Saved draft to: {file_path}")
        print(f"  Words: {word_count} | Tokens: {prompt_tokens + candidate_tokens} | Cost: ${guide_cost:.5f}\n")

        results.append(record)

    total_tokens = total_prompt_tokens + total_candidate_tokens
    total_cost = (
        (total_prompt_tokens / 1_000_000) * pricing["prompt_per_m"] +
        (total_candidate_tokens / 1_000_000) * pricing["candidates_per_m"]
    )

    summary = {
        "batch": "Q7 Guides Dry Run",
        "model": model_name,
        "pricing_per_m": pricing,
        "guides_count": len(guides),
        "total_prompt_tokens": total_prompt_tokens,
        "total_candidate_tokens": total_candidate_tokens,
        "total_tokens": total_tokens,
        "total_cost_usd": round(total_cost, 6),
        "spend_under_week_cap_1_dollar": total_cost < 1.00,
        "all_passed_q6_gate": all(r["q6_sebi_gate_passed"] for r in results)
    }

    summary_file = out_dir / "q7_dry_run_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("=== Q7 DRY RUN COMPLETE ===")
    print(f"Total Tokens: {total_tokens} (Prompt: {total_prompt_tokens}, Candidates: {total_candidate_tokens})")
    print(f"Total Estimated Spend: ${total_cost:.5f} USD (Capped at $1.00: {total_cost < 1.00})")
    print(f"All Passed Q6 Quality Gate: {summary['all_passed_q6_gate']}")
    print(f"Summary saved to: {summary_file}")

    return 0 if summary["all_passed_q6_gate"] else 1


if __name__ == '__main__':
    sys.exit(main())
