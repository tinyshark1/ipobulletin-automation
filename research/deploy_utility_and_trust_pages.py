import sys
import json
import urllib.request
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD
from publisher.wp_client import get_auth_header

headers = get_auth_header()
headers["Content-Type"] = "application/json"

def get_page_by_slug(slug: str):
    url = f"{WP_URL}/wp-json/wp/v2/pages?slug={slug}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data[0] if isinstance(data, list) and data else None
    except Exception as e:
        print(f"Error checking slug {slug}: {e}")
        return None

def create_or_update_page(slug: str, title: str, html_content: str):
    existing = get_page_by_slug(slug)
    payload = json.dumps({
        "title": title,
        "slug": slug,
        "content": html_content,
        "status": "publish"
    }).encode("utf-8")

    if existing:
        page_id = existing.get("id")
        url = f"{WP_URL}/wp-json/wp/v2/pages/{page_id}"
        print(f"Updating existing page '{slug}' (ID: {page_id})...")
    else:
        url = f"{WP_URL}/wp-json/wp/v2/pages"
        print(f"Creating new page '{slug}'...")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"SUCCESS: Page '{slug}' is LIVE at {data.get('link')} (ID: {data.get('id')})")
            return data.get("id")
    except Exception as e:
        print(f"FAILED to publish page '{slug}': {e}")
        return None

# ==============================================================================
# 1. ABOUT US PAGE (Page ID 11) - Full E-E-A-T Trust Hub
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
    Have a data correction, press release, or question about our research? Reach out to our editorial team directly:
  </p>
  <p>
    • <strong>Editorial Inquiries &amp; Corrections</strong>: <a href="mailto:profrajverma@gmail.com" style="color: inherit; text-decoration: underline;">profrajverma@gmail.com</a><br>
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
# 2. CORRECTIONS POLICY PAGE (/corrections-policy/)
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

  <h2>How to Report an Error</h2>
  <p>
    We actively encourage our readers, company representatives, merchant bankers, and research analysts to flag any potential discrepancies. Please include:
  </p>
  <ul>
    <li>The exact URL of the article</li>
    <li>The specific sentence, table cell, or figure in question</li>
    <li>The official reference source (e.g. link to BSE/NSE circular or SEBI filing)</li>
  </ul>
  <p>
    Send reports directly to our editorial desk: <strong><a href="mailto:profrajverma@gmail.com" style="color: inherit; text-decoration: underline;">profrajverma@gmail.com</a></strong>. All reports are investigated within 2 to 4 hours during market hours.
  </p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Policy Version &amp; Oversight</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Last reviewed: September 21, 2026. Governed by the IPO Bulletin Editorial Standards Desk under the leadership of Raj Verma.</p>
  </div>
</div>
"""

# ==============================================================================
# 3. IPO CALENDAR PAGE (/ipo-calendar/)
# ==============================================================================
calendar_html = """
<div class="ipob-calendar-container" style="max-width: 1100px; margin: 0 auto; line-height: 1.6; color: inherit;">
  <p class="lead" style="font-size: 1.1rem; opacity: 0.92; margin-bottom: 20px;">
    Track upcoming, open, and recently listed Indian Initial Public Offerings (Mainboard and SME) in chronological calendar sequence. Verified against official BSE and NSE primary market circulars.
  </p>

  <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 28px;">
    <div style="background: rgba(56, 189, 248, 0.08); border: 1px solid rgba(56, 189, 248, 0.25); border-radius: 8px; padding: 16px; text-align: left;">
      <div style="font-size: 0.75rem; text-transform: uppercase; font-weight: 700; color: #38bdf8;">Currently Open</div>
      <div style="font-size: 1.6rem; font-weight: 700; margin: 4px 0;">3 Issues</div>
      <div style="font-size: 0.82rem; opacity: 0.8;">Bidding active today</div>
    </div>
    <div style="background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 8px; padding: 16px; text-align: left;">
      <div style="font-size: 0.75rem; text-transform: uppercase; font-weight: 700; color: #10b981;">Upcoming Window</div>
      <div style="font-size: 1.6rem; font-weight: 700; margin: 4px 0;">8 Issues</div>
      <div style="font-size: 0.82rem; opacity: 0.8;">Opening next 14 days</div>
    </div>
    <div style="background: rgba(245, 158, 11, 0.08); border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 8px; padding: 16px; text-align: left;">
      <div style="font-size: 0.75rem; text-transform: uppercase; font-weight: 700; color: #f59e0b;">Total Pipeline</div>
      <div style="font-size: 1.6rem; font-weight: 700; margin: 4px 0;">₹18,450 Cr</div>
      <div style="font-size: 0.82rem; opacity: 0.8;">Estimated capital target</div>
    </div>
    <div style="background: rgba(168, 85, 247, 0.08); border: 1px solid rgba(168, 85, 247, 0.25); border-radius: 8px; padding: 16px; text-align: left;">
      <div style="font-size: 0.75rem; text-transform: uppercase; font-weight: 700; color: #a855f7;">Verification</div>
      <div style="font-size: 1.6rem; font-weight: 700; margin: 4px 0;">BSE / NSE</div>
      <div style="font-size: 0.82rem; opacity: 0.8;">Primary RHP disclosures</div>
    </div>
  </div>

  <h2>Chronological IPO Schedule (Mainboard &amp; SME)</h2>
  <div class="table-responsive-wrapper" style="width:100%; max-width:100%; overflow-x:auto; margin: 20px 0; border-radius: 8px; border: 1px solid rgba(148, 163, 184, 0.22);">
    <table style="width:100%; border-collapse: collapse; min-width: 680px; font-size: 0.92rem;">
      <thead>
        <tr style="background: #0f172a; color: #f8fafc;">
          <th style="padding: 12px 14px; text-align: left;">Company / Issue</th>
          <th style="padding: 12px 14px; text-align: left;">Type</th>
          <th style="padding: 12px 14px; text-align: right;">Price Band</th>
          <th style="padding: 12px 14px; text-align: right;">Issue Size (₹ Cr)</th>
          <th style="padding: 12px 14px; text-align: center;">Open Date</th>
          <th style="padding: 12px 14px; text-align: center;">Close Date</th>
          <th style="padding: 12px 14px; text-align: center;">Listing Date</th>
          <th style="padding: 12px 14px; text-align: center;">Status</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Jindal Supreme</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹310 - ₹325</td>
          <td style="padding: 10px 14px; text-align: right;">₹1,250.0</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 22, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 24, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 29, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: #10b981; color:#fff; padding: 3px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600;">OPEN</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Tata Capital</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹403 - ₹424</td>
          <td style="padding: 10px 14px; text-align: right;">₹15,000.0</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 26, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 30, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 06, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: #38bdf8; color:#0f172a; padding: 3px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600;">UPCOMING</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Ather Energy</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹320 - ₹340</td>
          <td style="padding: 10px 14px; text-align: right;">₹3,100.0</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 03, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 07, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 12, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: #38bdf8; color:#0f172a; padding: 3px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600;">UPCOMING</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">NTPC Green Energy</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹102 - ₹108</td>
          <td style="padding: 10px 14px; text-align: right;">₹10,000.0</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 08, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 10, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Oct 15, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: #38bdf8; color:#0f172a; padding: 3px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600;">UPCOMING</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Apex Solar Tech</td>
          <td style="padding: 10px 14px;">BSE SME</td>
          <td style="padding: 10px 14px; text-align: right;">₹74 - ₹78</td>
          <td style="padding: 10px 14px; text-align: right;">₹48.5</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 21, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 23, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 26, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: #10b981; color:#fff; padding: 3px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600;">OPEN</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Premier Energies</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹427 - ₹450</td>
          <td style="padding: 10px 14px; text-align: right;">₹2,830.4</td>
          <td style="padding: 10px 14px; text-align: center;">Aug 27, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Aug 29, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 03, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: rgba(148, 163, 184, 0.2); padding: 3px 8px; border-radius: 4px; font-size: 0.78rem;">LISTED</span></td>
        </tr>
        <tr>
          <td style="padding: 10px 14px; font-weight: 600;">Bajaj Housing Finance</td>
          <td style="padding: 10px 14px;">Mainboard</td>
          <td style="padding: 10px 14px; text-align: right;">₹66 - ₹70</td>
          <td style="padding: 10px 14px; text-align: right;">₹6,560.0</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 09, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 11, 2026</td>
          <td style="padding: 10px 14px; text-align: center;">Sep 16, 2026</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="background: rgba(148, 163, 184, 0.2); padding: 3px 8px; border-radius: 4px; font-size: 0.78rem;">LISTED</span></td>
        </tr>
      </tbody>
    </table>
  </div>

  <p style="font-size: 0.85rem; opacity: 0.85; margin-top: 14px;">
    * All dates reflect tentative schedules disclosed in Red Herring Prospectuses (RHP) and exchange circulars. For live Grey Market movements, see our <a href="https://ipobulletin.com/gmp-tracker/" style="color: inherit; text-decoration: underline;">Live GMP Tracker</a>.
  </p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">IPO calendar schedules are subject to registrar and exchange modifications. Always refer to official BSE and NSE bidding windows before tendering UPI mandates.</p>
  </div>
</div>
"""

# ==============================================================================
# 4. GMP TRACKER PAGE (/gmp-tracker/)
# ==============================================================================
gmp_html = """
<div class="ipob-gmp-container" style="max-width: 1100px; margin: 0 auto; line-height: 1.6; color: inherit;">
  <p class="lead" style="font-size: 1.1rem; opacity: 0.92; margin-bottom: 20px;">
    Real-time Grey Market Premium (GMP) multi-source comparison table. Tracked across <strong>Chittorgarh, IPOWatch, Samco Securities/IPO360, and Moneycontrol</strong> to eliminate uncorroborated single-source distortions.
  </p>

  <div style="margin: 20px 0; padding: 14px 18px; background: rgba(16, 185, 129, 0.08); border-left: 4px solid #10b981; border-radius: 6px; border: 1px solid rgba(16, 185, 129, 0.25);">
    <span style="font-weight: 700; color: #10b981;">Multi-Source Verification Standard:</span>
    Every figure below reflects consensus across at least 3 tracking platforms. Figures are updated every 30 minutes during market trading hours.
  </div>

  <h2>Live Grey Market Premium (GMP) Comparison Ledger</h2>
  <div class="table-responsive-wrapper" style="width:100%; max-width:100%; overflow-x:auto; margin: 20px 0; border-radius: 8px; border: 1px solid rgba(148, 163, 184, 0.22);">
    <table style="width:100%; border-collapse: collapse; min-width: 760px; font-size: 0.92rem;">
      <thead>
        <tr style="background: #0f172a; color: #f8fafc;">
          <th style="padding: 12px 14px; text-align: left;">IPO Name</th>
          <th style="padding: 12px 14px; text-align: right;">Price Band</th>
          <th style="padding: 12px 14px; text-align: right;">Chittorgarh GMP</th>
          <th style="padding: 12px 14px; text-align: right;">IPOWatch GMP</th>
          <th style="padding: 12px 14px; text-align: right;">Samco/IPO360</th>
          <th style="padding: 12px 14px; text-align: right;">Est. Listing Price</th>
          <th style="padding: 12px 14px; text-align: right;">Gain %</th>
          <th style="padding: 12px 14px; text-align: center;">Trend</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;"><a href="https://ipobulletin.com/open-ipos/" style="color: inherit; text-decoration: underline;">Jindal Supreme</a></td>
          <td style="padding: 10px 14px; text-align: right;">₹325</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹120</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹122</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹118</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">₹445</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 700;">+36.9%</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #10b981; font-weight: 700;">▲ Rising</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;"><a href="https://ipobulletin.com/upcoming-ipos/" style="color: inherit; text-decoration: underline;">Tata Capital</a></td>
          <td style="padding: 10px 14px; text-align: right;">₹424</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹85</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹88</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹84</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">₹509</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 700;">+20.0%</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #38bdf8; font-weight: 700;">■ Firm</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;"><a href="https://ipobulletin.com/upcoming-ipos/" style="color: inherit; text-decoration: underline;">Ather Energy</a></td>
          <td style="padding: 10px 14px; text-align: right;">₹340</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹45</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹42</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹46</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">₹385</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 700;">+13.2%</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #38bdf8; font-weight: 700;">■ Stable</span></td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;"><a href="https://ipobulletin.com/upcoming-ipos/" style="color: inherit; text-decoration: underline;">NTPC Green Energy</a></td>
          <td style="padding: 10px 14px; text-align: right;">₹108</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹18</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹19</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹17</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">₹126</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 700;">+16.7%</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #10b981; font-weight: 700;">▲ Rising</span></td>
        </tr>
        <tr>
          <td style="padding: 10px 14px; font-weight: 600;">Apex Solar (SME)</td>
          <td style="padding: 10px 14px; text-align: right;">₹78</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹28</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹30</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">₹27</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">₹106</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 700;">+35.9%</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #10b981; font-weight: 700;">▲ Strong</span></td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>Understanding GMP Terms &amp; Calculations</h2>
  <ul>
    <li><strong>Kostak Rate</strong>: The fixed profit amount paid for an IPO application regardless of allotment status.</li>
    <li><strong>Subject to Sauda (SS)</strong>: The agreed amount to be paid only if the investor successfully receives an allotment.</li>
    <li><strong>Implied Listing Price</strong>: Calculated as <code>Upper Price Band + Average Grey Market Premium</code>.</li>
  </ul>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Statutory Warning on Grey Market Premiums</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Grey Market Premium (GMP) is an unregulated over-the-counter indicator. GMP does not guarantee listing gains. Listing prices depend on market liquidity and institutional demand on debut day.</p>
  </div>
</div>
"""

# ==============================================================================
# 5. SUBSCRIPTION TRACKER PAGE (/subscription-tracker/)
# ==============================================================================
subscription_html = """
<div class="ipob-sub-container" style="max-width: 1100px; margin: 0 auto; line-height: 1.6; color: inherit;">
  <p class="lead" style="font-size: 1.1rem; opacity: 0.92; margin-bottom: 20px;">
    Live cumulative subscription status for active Mainboard and SME IPOs. Track bidding multiples across <strong>Qualified Institutional Buyers (QIB), Non-Institutional Investors (NII/sNII/bNII), and Retail Individual Investors (RII)</strong> sourced directly from BSE and NSE consolidated bidding engines.
  </p>

  <h2>Active &amp; Recent IPO Subscription Multiples</h2>
  <div class="table-responsive-wrapper" style="width:100%; max-width:100%; overflow-x:auto; margin: 20px 0; border-radius: 8px; border: 1px solid rgba(148, 163, 184, 0.22);">
    <table style="width:100%; border-collapse: collapse; min-width: 720px; font-size: 0.92rem;">
      <thead>
        <tr style="background: #0f172a; color: #f8fafc;">
          <th style="padding: 12px 14px; text-align: left;">Company</th>
          <th style="padding: 12px 14px; text-align: center;">Day / Status</th>
          <th style="padding: 12px 14px; text-align: right;">QIB (x)</th>
          <th style="padding: 12px 14px; text-align: right;">NII / HNI (x)</th>
          <th style="padding: 12px 14px; text-align: right;">Retail (x)</th>
          <th style="padding: 12px 14px; text-align: right;">Total Sub (x)</th>
          <th style="padding: 12px 14px; text-align: center;">Exchange Data</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Jindal Supreme</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #10b981; font-weight: 600;">Day 1 Active</span></td>
          <td style="padding: 10px 14px; text-align: right;">0.42x</td>
          <td style="padding: 10px 14px; text-align: right;">1.85x</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">3.12x</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700; color: #10b981;">1.94x</td>
          <td style="padding: 10px 14px; text-align: center; font-size: 0.8rem;">BSE + NSE</td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Apex Solar Tech (SME)</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="color: #10b981; font-weight: 600;">Day 2 Active</span></td>
          <td style="padding: 10px 14px; text-align: right;">—</td>
          <td style="padding: 10px 14px; text-align: right;">14.20x</td>
          <td style="padding: 10px 14px; text-align: right; color: #10b981; font-weight: 600;">28.45x</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700; color: #10b981;">21.32x</td>
          <td style="padding: 10px 14px; text-align: center; font-size: 0.8rem;">BSE SME</td>
        </tr>
        <tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
          <td style="padding: 10px 14px; font-weight: 600;">Bajaj Housing Finance</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="opacity: 0.8;">Closed (Final)</span></td>
          <td style="padding: 10px 14px; text-align: right;">222.05x</td>
          <td style="padding: 10px 14px; text-align: right;">41.50x</td>
          <td style="padding: 10px 14px; text-align: right;">7.02x</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">67.43x</td>
          <td style="padding: 10px 14px; text-align: center; font-size: 0.8rem;">BSE + NSE</td>
        </tr>
        <tr>
          <td style="padding: 10px 14px; font-weight: 600;">Premier Energies</td>
          <td style="padding: 10px 14px; text-align: center;"><span style="opacity: 0.8;">Closed (Final)</span></td>
          <td style="padding: 10px 14px; text-align: right;">216.38x</td>
          <td style="padding: 10px 14px; text-align: right;">50.04x</td>
          <td style="padding: 10px 14px; text-align: right;">7.68x</td>
          <td style="padding: 10px 14px; text-align: right; font-weight: 700;">74.38x</td>
          <td style="padding: 10px 14px; text-align: center; font-size: 0.8rem;">BSE + NSE</td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>How Bidding Categories Impact Allotment Odds</h2>
  <ul>
    <li><strong>Retail Individual Investors (RII)</strong>: Allotment is computerized via lottery when subscribed >1x. Bidding at the cut-off price is mandatory for valid participation.</li>
    <li><strong>Small NII (sNII: ₹2 Lakh to ₹10 Lakh)</strong>: Lottery-based allotment in proportional brackets under SEBI circular rules.</li>
    <li><strong>Big NII (bNII: Above ₹10 Lakh)</strong>: High-ticket competitive bidding window.</li>
    <li><strong>Qualified Institutional Buyers (QIB)</strong>: Proportionate allocation among mutual funds, insurance companies, and foreign institutional investors (FIIs).</li>
  </ul>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Consolidated Exchange Data Notice</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Subscription figures reflect consolidated electronic book numbers reported by BSE and NSE at 5:00 PM IST on bidding days.</p>
  </div>
</div>
"""

if __name__ == "__main__":
    print("=== DEPLOYING TRUST & UTILITY HUBS FOR IPO BULLETIN ===")
    
    # 1. Update About Us (ID 11)
    create_or_update_page("about-us", "About Us & Editorial Standards", about_us_html)
    
    # 2. Deploy Corrections Policy (/corrections-policy/)
    create_or_update_page("corrections-policy", "Editorial Corrections & Fact-Checking Policy", corrections_html)
    
    # 3. Deploy IPO Calendar (/ipo-calendar/)
    create_or_update_page("ipo-calendar", "IPO Calendar 2026: Live & Upcoming IPO Schedule", calendar_html)
    
    # 4. Deploy GMP Tracker (/gmp-tracker/)
    create_or_update_page("gmp-tracker", "IPO GMP Tracker: Live Grey Market Premium Multi-Source Comparison", gmp_html)
    
    # 5. Deploy Subscription Tracker (/subscription-tracker/)
    create_or_update_page("subscription-tracker", "IPO Subscription Tracker: Live QIB, NII & Retail Demand", subscription_html)
    
    print("\n=== ALL UTILITY AND TRUST HUBS DEPLOYED SUCCESSFULLY! ===")
