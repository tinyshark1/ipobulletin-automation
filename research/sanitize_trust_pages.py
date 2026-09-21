import urllib.request
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL
from publisher.wp_client import get_auth_header

headers = get_auth_header()
headers["Content-Type"] = "application/json"

# ==============================================================================
# 1. ABOUT US PAGE (Page ID 11) - Zero Exposed Email, Interactive Secure Form
# ==============================================================================
about_us_html = """
<div class="ipob-about-container" style="max-width: 860px; margin: 0 auto; line-height: 1.8; color: inherit; font-size: 1rem;">
  <p class="lead" style="font-size: 1.15rem; opacity: 0.92; margin-bottom: 24px;">
    <strong>IPO Bulletin (ipobulletin.com)</strong> is an independent financial publishing and primary capital markets intelligence desk founded to provide Indian retail and institutional investors with audited, real-time data on Mainboard IPOs, SME issues, corporate financial scorecards, and cross-verified Grey Market Premiums (GMP).
  </p>

  <div style="margin: 28px 0; padding: 20px 24px; background: rgba(56, 189, 248, 0.08); border-left: 4px solid #38bdf8; border-radius: 8px; border: 1px solid rgba(56, 189, 248, 0.25);">
    <h3 style="margin: 0 0 8px 0; color: #38bdf8; font-size: 1.1rem; text-transform: uppercase; letter-spacing: 0.05em;">Editorial Leadership &amp; Masthead</h3>
    <p style="margin: 0 0 6px 0; font-size: 1rem;">
      <strong>Raj Verma</strong> — <em>Founder &amp; Lead Financial Editor</em> (<a href="https://ipobulletin.com/author/raj-verma/" style="color: #38bdf8; text-decoration: underline;">View Profile &amp; Research Archives</a>)
    </p>
    <p style="margin: 0; font-size: 0.92rem; opacity: 0.88;">
      Heading an AI-assisted primary markets research desk with mandatory human editorial review. Raj oversees capital market teardowns, institutional flow audits, prospectus verifications, and compliance with SEBI LODR disclosure standards.
    </p>
  </div>

  <h2 style="margin-top: 36px;">Our Editorial Process: AI-Assisted, Human-Verified</h2>
  <p>
    At IPO Bulletin, we believe in complete transparency with our readers. Our coverage is generated through an advanced AI-assisted financial synthesis engine that ingests primary exchange filings and multi-source tracking data, which is then rigorously verified, reviewed, and audited by our editorial desk before publication.
  </p>
  <p>
    We do not publish uncorroborated rumors, single-broker claims, or unverified street speculation. Every financial metric published on this website must pass our mandatory <strong>7-Source Fact-Checking Framework</strong>.
  </p>

  <h2 style="margin-top: 36px;">The 7-Source Fact-Checking Framework</h2>
  <p>Every article, scorecard, and data table published on IPO Bulletin is cross-referenced against seven primary institutional and market benchmarks:</p>
  <ol style="margin-left: 20px; margin-bottom: 24px;">
    <li style="margin-bottom: 8px;"><strong>BSE India (Bombay Stock Exchange)</strong>: Official primary market disclosures, circulars, and listing notices.</li>
    <li style="margin-bottom: 8px;"><strong>NSE India (National Stock Exchange)</strong>: Centralized IPO bidding reports, cumulative subscription updates, and exchange announcements.</li>
    <li style="margin-bottom: 8px;"><strong>SEBI Official Filings</strong>: Audited Draft Red Herring Prospectuses (DRHP), Red Herring Prospectuses (RHP), and addendums submitted to the Securities and Exchange Board of India.</li>
    <li style="margin-bottom: 8px;"><strong>Chittorgarh</strong>: Historical primary market tracker and baseline grey market consensus.</li>
    <li style="margin-bottom: 8px;"><strong>IPOWatch &amp; Secondary Trackers</strong>: Independent market sentiment tracking and trend verification.</li>
    <li style="margin-bottom: 8px;"><strong>Screener.in &amp; Trendlyne</strong>: Post-listing valuation multiples, peer P/E ratios, Return on Net Worth (RoNW), and institutional balance sheet diagnostics.</li>
    <li style="margin-bottom: 8px;"><strong>Institutional Financial Media</strong>: Corroboration with primary desks at Moneycontrol, Livemint, The Economic Times, and The Hindu BusinessLine.</li>
  </ol>

  <h2 style="margin-top: 36px;">Our Multi-Source GMP Protocol</h2>
  <p>
    Grey Market Premium (GMP) is an unregulated, unofficial secondary indicator of street sentiment. Recognizing that single-source quotes are often prone to distortion, IPO Bulletin enforces a <strong>Multi-Source GMP Comparison Protocol</strong>:
  </p>
  <ul style="margin-left: 20px; margin-bottom: 24px;">
    <li>Every IPO article quotes at least 3-4 independent tracking platforms with exact rupee amounts.</li>
    <li>We calculate the implied percentage premium and projected listing price based on the upper price band.</li>
    <li>When sources diverge, we explicitly publish the highest and lowest range rather than a misleading single number.</li>
    <li>We remind readers consistently that GMP carries zero regulatory guarantee.</li>
  </ul>

  <h2 style="margin-top: 36px;">Zero Commercial Bias &amp; Independence</h2>
  <p>
    IPO Bulletin does not accept paid coverage, sponsored IPO reviews, or promotional placements from issuers, merchant bankers, or underwriters. All editorial opinions are derived strictly from audited financial metrics, risk factors in the prospectus, and sector valuation multiples.
  </p>

  <h2 style="margin-top: 36px;">Contact the Editorial Desk</h2>
  <p>
    Have a data correction, press release, or question about our research? Send a message directly to our editorial desk using the secure form below:
  </p>

  [ipob_contact_form]

  <p style="margin-top: 20px; font-size: 0.92rem; opacity: 0.88;">
    • <strong>Dedicated Contact Portal</strong>: <a href="https://ipobulletin.com/contact-us/" style="color: inherit; text-decoration: underline;">ipobulletin.com/contact-us/</a><br>
    • <strong>Corrections Policy</strong>: <a href="https://ipobulletin.com/corrections-policy/" style="color: inherit; text-decoration: underline;">ipobulletin.com/corrections-policy/</a><br>
    • <strong>Office Desk</strong>: Mumbai / New Delhi, India
  </p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">IPO Bulletin (ipobulletin.com) is an educational and news publication. We are not SEBI-registered investment advisors. Information provided here does not constitute financial advice or an offer to buy or sell securities. Capital market investments carry risk; consult your certified financial planner before applying.</p>
  </div>
</div>
"""

# ==============================================================================
# 2. CORRECTIONS POLICY PAGE (Page ID 1692) - Zero Exposed Email, Dedicated Form
# ==============================================================================
corrections_html = """
<div class="ipob-corrections-container" style="max-width: 860px; margin: 0 auto; line-height: 1.8; color: inherit; font-size: 1rem;">
  <p class="lead" style="font-size: 1.15rem; opacity: 0.92; margin-bottom: 24px;">
    At <strong>IPO Bulletin</strong>, factual precision and transparency are the bedrocks of our primary capital market reporting. Financial information demands zero tolerance for uncorrected errors. This document outlines our formal standards for handling data updates, typographical fixes, and material corrections.
  </p>

  <h2>Our Commitment to Accuracy</h2>
  <p>
    Our editorial desk, led by Founder &amp; Lead Financial Editor <strong>Raj Verma</strong>, verifies all price bands, issue sizes, lot sizes, subscription numbers, and earnings figures against primary filings from BSE, NSE, and SEBI. However, during rapid corporate actions, addendums, and grey market shifts, errors or discrepancies can occasionally arise.
  </p>

  <h2>How We Handle Corrections</h2>
  <ol style="margin-left: 20px; margin-bottom: 24px;">
    <li style="margin-bottom: 12px;">
      <strong>Immediate Rectification</strong>: As soon as a verified error in numbers (e.g. IPO price band, allotment ratio, or financial earnings) is confirmed, our editorial team immediately updates the article text, data tables, and structured JSON-LD data.
    </li>
    <li style="margin-bottom: 12px;">
      <strong>Visible Correction Notes</strong>: For material corrections that alter investment parameters (such as an incorrect issue price or revised bidding date), we place an explicit correction notice at the top or bottom of the article detailing:
      <ul style="margin-top: 6px;">
        <li>What was originally published</li>
        <li>The correct audited figure</li>
        <li>The primary source (BSE, NSE, or SEBI RHP filing) confirming the correction</li>
        <li>The timestamp of the revision</li>
      </ul>
    </li>
    <li style="margin-bottom: 12px;">
      <strong>Structured Data (ClaimReview)</strong>: Where applicable, corrected factual claims are indexed with Schema.org <code>ClaimReview</code> markup to ensure search engines and AI crawlers immediately update their knowledge caches.
    </li>
    <li style="margin-bottom: 12px;">
      <strong>Typographical &amp; Minor Updates</strong>: Minor typos, grammatical updates, or layout refinements that do not alter financial figures are corrected directly without a formal notice, while updating the article's <code>dateModified</code> timestamp.
    </li>
  </ol>

  <h2>Submit a Correction or Error Report</h2>
  <p>
    We actively encourage our readers, company representatives, merchant bankers, and research analysts to flag any potential discrepancies. Please submit the details using the secure editorial submission form below. Include:
  </p>
  <ul style="margin-bottom: 20px;">
    <li>The exact URL of the article</li>
    <li>The specific sentence, table cell, or figure in question</li>
    <li>The official reference source (e.g. link to BSE/NSE circular or SEBI filing)</li>
  </ul>

  [ipob_contact_form]

  <p style="margin-top: 20px; font-size: 0.92rem; opacity: 0.88;">
    All reports are investigated within 2 to 4 hours during Indian market trading hours.
  </p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Policy Version &amp; Oversight</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Last reviewed: September 22, 2026. Governed by the IPO Bulletin Editorial Standards Desk under the leadership of Raj Verma.</p>
  </div>
</div>
"""

def update_page(page_id: int, title: str, content: str):
    url = f"{WP_URL}/wp-json/wp/v2/pages/{page_id}"
    payload = json.dumps({"title": title, "content": content}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"[OK] Page {page_id} updated: {data.get('link')}")

if __name__ == "__main__":
    print("Updating Page 11 (About Us)...")
    update_page(11, "About Us & Editorial Standards", about_us_html)
    print("Updating Page 1692 (Corrections Policy)...")
    update_page(1692, "Editorial Corrections & Fact-Checking Policy", corrections_html)
    print("DONE!")
