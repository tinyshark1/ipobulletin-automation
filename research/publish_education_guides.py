import sys
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD
from publisher.wp_client import get_auth_header
from seo.ai_schema_builder import inject_schema_into_html

headers = get_auth_header()
headers["Content-Type"] = "application/json"

def get_post_by_slug(slug: str):
    url = f"{WP_URL}/wp-json/wp/v2/posts?slug={slug}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data[0] if isinstance(data, list) and data else None
    except Exception as e:
        print(f"Error checking slug {slug}: {e}")
        return None

def publish_education_post(title: str, slug: str, raw_content: str, excerpt: str):
    existing = get_post_by_slug(slug)
    
    # Inject Schema.org JSON-LD
    perm_url = f"{WP_URL}/{slug}/"
    full_html = inject_schema_into_html(
        content_html=raw_content,
        title=title,
        url=perm_url,
        excerpt=excerpt,
        category="IPO Guides",
        entity="IPO Educational Framework"
    )
    
    payload = json.dumps({
        "title": title,
        "slug": slug,
        "content": full_html,
        "excerpt": excerpt,
        "status": "publish",
        "author": 1,  # Raj Verma
        "categories": [26]  # IPO Guides
    }).encode("utf-8")

    if existing:
        post_id = existing.get("id")
        url = f"{WP_URL}/wp-json/wp/v2/posts/{post_id}"
        print(f"Updating existing guide '{slug}' (ID: {post_id})...")
    else:
        url = f"{WP_URL}/wp-json/wp/v2/posts"
        print(f"Publishing new educational guide '{slug}'...")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"SUCCESS: Guide '{slug}' is LIVE at {data.get('link')} (ID: {data.get('id')})")
            return data.get("id")
    except Exception as e:
        print(f"FAILED to publish guide '{slug}': {e}")
        return None

# ==============================================================================
# GUIDE 1: WHAT IS GREY MARKET PREMIUM (GMP)?
# ==============================================================================
guide1_html = """
<div class="ipob-guide-body" style="line-height: 1.8; font-size: 1rem; color: inherit;">
  <p class="lead" style="font-size: 1.12rem; margin-bottom: 24px; opacity: 0.94;">
    <strong>Grey Market Premium (GMP)</strong> is the unofficial over-the-counter (OTC) premium at which an Initial Public Offering (IPO) share is traded in unregulated street circles before its formal listing on the stock exchanges (BSE and NSE). In Indian financial markets, GMP serves as an early gauge of market appetite, but it carries strict nuances that every investor must understand.
  </p>

  <h2>How is Grey Market Premium (GMP) Calculated?</h2>
  <p>
    The calculation of GMP is straightforward. It is quoted as an absolute rupee value per share above the upper price band declared in the company's Red Herring Prospectus (RHP).
  </p>
  <div style="padding: 16px 20px; background: rgba(56, 189, 248, 0.08); border-left: 4px solid #38bdf8; border-radius: 6px; margin: 20px 0;">
    <p style="margin: 0; font-family: monospace; font-size: 1.05rem;"><strong>Implied Expected Listing Price</strong> = Upper Price Band + Grey Market Premium (GMP)</p>
    <p style="margin: 6px 0 0 0; font-family: monospace; font-size: 1.05rem;"><strong>Estimated Listing Gain (%)</strong> = (GMP / Upper Price Band) × 100</p>
  </div>
  <p>
    For example, if an IPO has an upper price band of ₹400 and the grey market trades at ₹100, the implied listing price is ₹500, indicating an anticipated listing gain of 25%. You can track real-time multi-source figures across our <a href="https://ipobulletin.com/gmp-tracker/" style="color: inherit; text-decoration: underline;">Live IPO GMP Tracker</a>.
  </p>

  <h2>Kostak Rate vs. Subject to Sauda (SS)</h2>
  <p>In grey market transactions, two core settlement mechanisms exist:</p>
  <ol style="margin-left: 20px; margin-bottom: 24px;">
    <li><strong>Kostak Rate</strong>: The fixed profit amount paid by a grey market buyer to an applicant for their IPO application, regardless of whether shares are ultimately allotted. The seller locks in a guaranteed profit, while the buyer assumes the allotment risk.</li>
    <li><strong>Subject to Sauda (SS)</strong>: A conditional contract where profit is paid only if the applicant actually receives an allotment. If no shares are allotted, the deal is null and void.</li>
  </ol>

  <h2>Why Do Grey Market Premiums Fluctuate?</h2>
  <p>GMP is highly volatile and fluctuates based on several core catalysts:</p>
  <ul>
    <li><strong>Institutional Subscription (QIB Demand)</strong>: Heavy bidding by Mutual Funds and Foreign Institutional Investors (FIIs) on Day 3 typically causes GMP to surge.</li>
    <li><strong>Overall Secondary Market Direction</strong>: A sharp correction in the benchmark Nifty 50 or Sensex immediately depresses grey market sentiment.</li>
    <li><strong>Anchor Book Quality</strong>: Participation of marquee sovereign wealth funds (e.g. GIC, Abu Dhabi Investment Authority) stabilizes street expectations.</li>
  </ul>

  <h2>Why You Should Never Rely Exclusively on GMP</h2>
  <p>
    Grey market transactions are completely unregulated by the Securities and Exchange Board of India (SEBI). Key risks include:
  </p>
  <ul>
    <li><strong>Zero Settlement Guarantee</strong>: Trades rely purely on word-of-mouth trust; counterparty defaults occur frequently during sharp market drops.</li>
    <li><strong>Artificial Operator Manipulation</strong>: Operators with small volumes can inflate GMP to manufacture artificial retail FOMO.</li>
    <li><strong>Divergence on Listing Day</strong>: High GMP does not guarantee positive listing. Liquidity shocks on debut day can erase premiums within seconds of the opening bell.</li>
  </ul>

  <h2>Frequently Asked Questions</h2>
  <h3>Is Grey Market Premium (GMP) legal in India?</h3>
  <p>Trading in the grey market has no official legal backing and is not recognized or regulated by SEBI, BSE, or NSE. It is an informal, cash-settled street arrangement operating outside the exchange framework.</p>

  <h3>Can an IPO list at a discount despite a positive GMP?</h3>
  <p>Yes. If broader market conditions deteriorate or institutional liquidity withdraws prior to listing day, an IPO can open at a discount regardless of previous positive grey market quotes.</p>

  <h3>How does IPO Bulletin verify GMP figures?</h3>
  <p>IPO Bulletin uses a multi-source consensus framework comparing quotes across Chittorgarh, IPOWatch, Samco Securities/IPO360, and primary market desks to eliminate operator bias.</p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Grey Market Premium (GMP) is an unregulated, unofficial metric provided for educational tracking only. It does not constitute investment advice. Consult a SEBI-registered advisor before applying.</p>
  </div>
</div>
"""

# ==============================================================================
# GUIDE 2: HOW THE BOOK-BUILDING PROCESS WORKS
# ==============================================================================
guide2_html = """
<div class="ipob-guide-body" style="line-height: 1.8; font-size: 1rem; color: inherit;">
  <p class="lead" style="font-size: 1.12rem; margin-bottom: 24px; opacity: 0.94;">
    In the Indian capital markets, the <strong>book-building process</strong> is the primary mechanism through which companies discover the true market value of their equity shares before listing on the BSE and NSE. Governed by SEBI (Issue of Capital and Disclosure Requirements) Regulations, book building ensures fair price discovery driven by institutional and retail demand.
  </p>

  <h2>Fixed Price Issue vs. Book-Building Issue</h2>
  <p>Historically, public issues operated under two distinct models:</p>
  <ul>
    <li><strong>Fixed Price Issue</strong>: The issuer and merchant bankers set a rigid offer price upfront (e.g. exactly ₹150 per share). Investors either bid at that price or abstain.</li>
    <li><strong>Book-Building Issue</strong>: The issuer provides a <strong>Price Band</strong> (e.g. ₹380 to ₹400). Investors submit bids indicating the quantity of shares and price they are willing to pay within this corridor. Over 98% of contemporary Indian IPOs use book building.</li>
  </ul>

  <h2>Understanding Price Bands: Floor Price &amp; Cap Price</h2>
  <p>
    Under SEBI ICDR regulations, the difference between the <strong>Floor Price</strong> (lower end) and the <strong>Cap Price</strong> (upper end) cannot exceed 20%. In practice, most Indian mainboard issues utilize a tight 3% to 5% spread.
  </p>
  <p>
    For example, in an issue priced at ₹475–₹500, ₹475 is the Floor Price and ₹500 is the Cap Price. To stay updated with ongoing price bands, explore our <a href="https://ipobulletin.com/ipo-calendar/" style="color: inherit; text-decoration: underline;">IPO Calendar Schedule</a>.
  </p>

  <h2>The "Cut-Off Price" Mechanism for Retail Investors</h2>
  <p>
    One of the most critical decisions for a retail applicant is whether to bid at a specific price or select the <strong>Cut-Off Price</strong> checkbox on their ASBA / UPI form:
  </p>
  <ul>
    <li><strong>Selecting Cut-Off</strong>: Signals to the registrar that you agree to pay whatever final price is discovered at the end of the bidding period (which almost always equals the Cap Price in oversubscribed issues).</li>
    <li><strong>Bidding below Cap Price</strong>: If an issue is oversubscribed and settles at the Cap Price (e.g. ₹500), any bids submitted at ₹480 or ₹490 are automatically rejected from allotment. Retail investors are therefore strongly advised to always select "Cut-Off Price".</li>
  </ul>

  <h2>How the Final Issue Price is Discovered</h2>
  <p>
    When the bidding window closes (usually at 5:00 PM on Day 3), the Book Running Lead Managers (BRLMs) compile the consolidated order book from BSE and NSE. The final issue price is determined at the highest price where 100% of the offered shares find valid buyers.
  </p>

  <h2>Frequently Asked Questions</h2>
  <h3>Why should retail investors always bid at the cut-off price?</h3>
  <p>Bidding at the cut-off price ensures your application remains valid regardless of where the final issue price settles. Bids below the final discovered price are automatically disqualified.</p>

  <h3>How long is the typical IPO book-building bidding window open?</h3>
  <p>Under SEBI regulations, an IPO book-building issue must remain open for a minimum of 3 working days and a maximum of 10 working days (typically 3 days for Indian mainboard issues).</p>

  <h3>Can an investor modify or cancel their bid during book building?</h3>
  <p>Retail and Non-Institutional Investors (sNII/bNII) can modify or cancel their bids while the issue window remains open. Qualified Institutional Buyers (QIBs) are prohibited from canceling bids once submitted.</p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">Regulatory Notice</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Book-building rules are governed under SEBI ICDR guidelines. Allotment is computerized and audited by stock exchange representatives.</p>
  </div>
</div>
"""

# ==============================================================================
# GUIDE 3: WHAT IS AN ANCHOR BOOK?
# ==============================================================================
guide3_html = """
<div class="ipob-guide-body" style="line-height: 1.8; font-size: 1rem; color: inherit;">
  <p class="lead" style="font-size: 1.12rem; margin-bottom: 24px; opacity: 0.94;">
    The <strong>Anchor Book</strong> is an institutional allocation mechanism where high-conviction institutional investors commit substantial capital to an IPO exactly one trading day before the public bidding opens. In Indian equity markets, the anchor book serves as a marquee institutional vote of confidence.
  </p>

  <h2>Who Can Participate as an Anchor Investor?</h2>
  <p>
    Under SEBI guidelines, only <strong>Qualified Institutional Buyers (QIBs)</strong> can participate in the anchor tranche. This includes:
  </p>
  <ul>
    <li>Domestic Mutual Funds (e.g. SBI Mutual Fund, HDFC AMC, ICICI Prudential)</li>
    <li>Foreign Portfolio Investors (FPIs) and Sovereign Wealth Funds (e.g. GIC, Temasek, ADIA)</li>
    <li>Domestic Life Insurance Companies (e.g. LIC, Max Life)</li>
    <li>Alternative Investment Funds (AIFs Category I &amp; II)</li>
  </ul>
  <p>The minimum application size for an anchor investor is <strong>₹10 Crore</strong>.</p>

  <h2>How Much of the IPO is Allocated to Anchor Investors?</h2>
  <p>
    SEBI permits issuers to allocate up to <strong>60% of the total Qualified Institutional Buyer (QIB) portion</strong> to anchor investors. For instance, in an issue where QIBs are allocated 50% of the entire IPO, up to 30% of the entire IPO value can be pre-sold to anchor investors.
  </p>

  <h2>Anchor Investor Lock-in Periods (30 Days vs. 90 Days)</h2>
  <p>
    To prevent anchor investors from flipping shares on listing day and crashing the price, SEBI enforces strict lock-in mandates:
  </p>
  <ul>
    <li><strong>50% of Anchor Shares</strong>: Locked in for <strong>30 days</strong> from the date of listing.</li>
    <li><strong>Remaining 50% of Anchor Shares</strong>: Locked in for <strong>90 days</strong> from the date of listing.</li>
  </ul>
  <p>
    When these lock-in windows expire, investors should anticipate potential supply pressure as institutional funds rebalance portfolios.
  </p>

  <h2>Why Retail Investors Should Analyze the Anchor Book</h2>
  <p>
    Checking the anchor allocation sheet (released by BSE/NSE on the evening before Day 1) offers three major signals:
  </p>
  <ol style="margin-left: 20px; margin-bottom: 24px;">
    <li><strong>Pricing at the Cap</strong>: Anchor investors must subscribe at a fixed price within or at the upper price band. If anchors agree to the top band, it confirms valuation acceptance.</li>
    <li><strong>Domestic Mutual Fund Share</strong>: A high concentration of top domestic mutual funds signals rigorous bottom-up forensic vetting.</li>
    <li><strong>Demand Depth</strong>: Strong anchor over-subscription often correlates directly with strong Day 3 QIB subscription multiples on our <a href="https://ipobulletin.com/subscription-tracker/" style="color: inherit; text-decoration: underline;">Live Subscription Tracker</a>.</li>
  </ol>

  <h2>Frequently Asked Questions</h2>
  <h3>Can retail investors bid in the anchor investor quota?</h3>
  <p>No. Anchor investor participation is restricted exclusively to Qualified Institutional Buyers (QIBs) with a minimum ticket size of ₹10 Crore.</p>

  <h3>What happens when the 30-day anchor lock-in expires?</h3>
  <p>When the 30-day lock-in expires, 50% of the anchor shares become eligible for secondary market sale, which can increase trading volumes and create short-term price volatility.</p>

  <h3>Are anchor investors guaranteed share allotment?</h3>
  <p>Anchor allocation is discretionary, finalized collaboratively by the issuer and lead managers based on investor reputation and long-term holding philosophy.</p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Anchor book data is sourced directly from exchange regulatory filings. Institutional participation does not guarantee post-listing capital appreciation.</p>
  </div>
</div>
"""

# ==============================================================================
# GUIDE 4: FRESH ISSUE VS OFFER FOR SALE (OFS)
# ==============================================================================
guide4_html = """
<div class="ipob-guide-body" style="line-height: 1.8; font-size: 1rem; color: inherit;">
  <p class="lead" style="font-size: 1.12rem; margin-bottom: 24px; opacity: 0.94;">
    When analyzing an Indian IPO prospectus (DRHP or RHP), the first financial breakdown an investor must scrutinize is the division between the <strong>Fresh Issue</strong> and the <strong>Offer for Sale (OFS)</strong>. This ratio reveals where your invested money actually flows — into company growth or existing shareholders' pockets.
  </p>

  <h2>What is a Fresh Issue?</h2>
  <p>
    A <strong>Fresh Issue</strong> involves the creation and issuance of brand-new equity shares by the company.
  </p>
  <ul>
    <li><strong>Capital Inflow</strong>: The gross proceeds (after issue expenses) go directly into the company's bank account.</li>
    <li><strong>Common Objects of the Issue</strong>: Capital expenditure (building factories, expanding data centers), debt reduction/deleveraging, working capital requirements, or research and development.</li>
    <li><strong>Equity Dilution</strong>: The company's total equity base expands, diluting existing promoter and investor percentages.</li>
  </ul>

  <h2>What is an Offer for Sale (OFS)?</h2>
  <p>
    In an <strong>Offer for Sale (OFS)</strong>, no new shares are created. Instead, existing shareholders — such as company founders, promoters, or early private equity (PE) / venture capital (VC) funds — sell their existing holdings to new public investors.
  </p>
  <ul>
    <li><strong>Capital Inflow</strong>: The proceeds go directly to the selling shareholders. <strong>The company receives ₹0</strong> from the OFS portion.</li>
    <li><strong>Equity Impact</strong>: The company's total share capital remains unchanged; only the ownership transfers from private hands to the public float.</li>
  </ul>

  <h2>Evaluating the Fresh Issue vs. OFS Ratio: Investor Red Flags</h2>
  <p>
    Understanding this balance is vital for evaluating management alignment:
  </p>
  <div style="padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; margin: 20px 0;">
    <p style="margin: 0; font-weight: 700; color: #eab308;">The 100% OFS Warning Signal:</p>
    <p style="margin: 6px 0 0 0; font-size: 0.92rem;">When an IPO is structured as a 100% OFS, the company is raising zero capital for expansion. While PE exits are normal, a heavy promoter sell-off at elevated valuations warrants deep scrutiny of corporate governance and future growth runways. Track operational metrics on our <a href="https://ipobulletin.com/financial-results/" style="color: inherit; text-decoration: underline;">Financial Results Scorecard</a>.</p>
  </div>

  <h2>Frequently Asked Questions</h2>
  <h3>Does a company receive any money from an Offer for Sale (OFS)?</h3>
  <p>No. Proceeds from an Offer for Sale go directly to the selling promoters and private equity investors. The company does not receive any capital from an OFS.</p>

  <h3>Is a 100% Fresh Issue always better than an OFS?</h3>
  <p>Generally, a high Fresh Issue component is favorable because funds bolster balance sheet liquidity, repay costly debt, or fund capex, driving future earnings growth.</p>

  <h3>Where can an investor find the Fresh Issue and OFS breakdown?</h3>
  <p>The exact breakdown is explicitly stated on the cover page and under "The Offer" section in the Draft Red Herring Prospectus (DRHP) filed with SEBI.</p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Always verify objects of the issue in the official prospectus before committing capital. Informational content only.</p>
  </div>
</div>
"""

# ==============================================================================
# GUIDE 5: HOW TO APPLY FOR AN IPO VIA ASBA & UPI
# ==============================================================================
guide5_html = """
<div class="ipob-guide-body" style="line-height: 1.8; font-size: 1rem; color: inherit;">
  <p class="lead" style="font-size: 1.12rem; margin-bottom: 24px; opacity: 0.94;">
    Applying for an Initial Public Offering (IPO) in India is 100% digital, cashless, and secured under SEBI's <strong>ASBA (Application Supported by Blocked Amount)</strong> framework. Whether applying through net banking or via a broker app with UPI, your funds remain in your bank account earning interest until share allotment is confirmed.
  </p>

  <h2>How ASBA Protects Retail Investors</h2>
  <p>
    Under ASBA, money is <strong>never debited</strong> when you submit an IPO application. Instead, your bank simply places a temporary lien (hold) on the exact application amount:
  </p>
  <ul>
    <li><strong>Full Allotment</strong>: If you receive shares, the blocked amount is debited on allotment day.</li>
    <li><strong>Non-Allotment</strong>: If you receive no shares, your bank lifts the hold, making funds instantly available.</li>
    <li><strong>Interest Earnings</strong>: Your blocked balance continues to accrue savings account interest throughout the bidding window.</li>
  </ul>

  <h2>Step-by-Step Guide: Applying via UPI on Broker Apps (Zerodha, Groww, Angel One)</h2>
  <ol style="margin-left: 20px; margin-bottom: 24px;">
    <li><strong>Log in to Your Trading App</strong>: Navigate to the "IPO" or "Bids" tab.</li>
    <li><strong>Select the Issue</strong>: Choose the open IPO from the active list.</li>
    <li><strong>Enter Lot Quantity &amp; Price</strong>: Select the number of lots (e.g. 1 lot) and ensure the <strong>"Cut-Off Price"</strong> checkbox is checked.</li>
    <li><strong>Enter Your Valid UPI ID</strong>: Provide your UPI VPA (e.g. yourname@okhdfcbank, yourname@icici).</li>
    <li><strong>Approve the UPI Mandate</strong>: Open your UPI app (Google Pay, PhonePe, BHIM) and authorize the mandate request before <strong>5:00 PM on closing day</strong>.</li>
  </ol>

  <h2>Investor Categories: Retail vs. sNII vs. bNII</h2>
  <p>SEBI classifies non-institutional applicants into three distinct tiers:</p>
  <ul>
    <li><strong>Retail Individual Investors (RII)</strong>: Application value up to <strong>₹2 Lakh</strong>. Eligible for cut-off price bidding and computerized lottery allotment.</li>
    <li><strong>Small NII (sNII)</strong>: Application value between <strong>₹2 Lakh and ₹10 Lakh</strong>. Cannot bid at cut-off; must specify price.</li>
    <li><strong>Big NII (bNII)</strong>: Application value exceeding <strong>₹10 Lakh</strong>. Competitive bidding tier.</li>
  </ul>

  <h2>Frequently Asked Questions</h2>
  <h3>What happens if I forget to approve the UPI mandate before 5:00 PM?</h3>
  <p>If you fail to approve the UPI mandate before the exchange cut-off (typically 5:00 PM on the closing date), your application is invalidated and will not be considered for allotment.</p>

  <h3>How can I check whether my application received allotment?</h3>
  <p>Allotment status can be checked directly via PAN number on registrar portals (Link Intime, KFintech) or on our <a href="https://ipobulletin.com/check-allotment/" style="color: inherit; text-decoration: underline;">IPO Allotment Checker</a>.</p>

  <h3>Can I apply for an IPO using multiple demat accounts under the same PAN?</h3>
  <p>No. Multiple applications under the same PAN in the same IPO are strictly prohibited by SEBI and are automatically rejected by the registrar.</p>

  <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px;">
    <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308;">SEBI Statutory Disclaimer</p>
    <p style="margin: 0; font-size: 0.84rem; opacity: 0.88; line-height: 1.6;">Educational guide on primary market participation. IPO applications are subject to market risks and allotment lottery probabilities.</p>
  </div>
</div>
"""

if __name__ == "__main__":
    print("=== PUBLISHING FOUNDATIONAL IPO EDUCATION GUIDES (ZERODHA VARSITY STYLE) ===")
    
    # 1. GMP Explainer
    publish_education_post(
        title="What is Grey Market Premium (GMP) in IPOs? Meaning, Calculation & Risks Explained",
        slug="what-is-gmp-in-ipo-meaning-calculation-risks",
        raw_content=guide1_html,
        excerpt="Comprehensive guide to Grey Market Premium (GMP) in Indian IPOs: calculation formula, Kostak rate, Subject to Sauda, and key investor risks."
    )
    
    # 2. Book-Building Process
    publish_education_post(
        title="How Does the IPO Book-Building Process Work in India? Price Bands, Bidding & Allotment",
        slug="how-ipo-book-building-process-works-india",
        raw_content=guide2_html,
        excerpt="Master the IPO book-building process: price bands, floor vs cap price, cut-off price mechanism, and how the final issue price is discovered."
    )
    
    # 3. Anchor Book
    publish_education_post(
        title="What is an Anchor Book in an IPO? Allocation Rules, Lock-in Periods & What It Signals",
        slug="what-is-anchor-book-in-ipo-allocation-lock-in",
        raw_content=guide3_html,
        excerpt="Deep dive into IPO anchor books: who can participate, 30-day and 90-day lock-in rules, and why retail investors must track anchor demand."
    )
    
    # 4. Fresh Issue vs OFS
    publish_education_post(
        title="Fresh Issue vs Offer for Sale (OFS) in an IPO: Key Differences & Valuation Impact",
        slug="fresh-issue-vs-offer-for-sale-ofs-ipo-differences",
        raw_content=guide4_html,
        excerpt="Understand Fresh Issue vs Offer for Sale (OFS) in an IPO: where the money flows, equity dilution, balance sheet impact, and key red flags."
    )
    
    # 5. ASBA & UPI Guide
    publish_education_post(
        title="How to Apply for an IPO Online via ASBA & UPI: Step-by-Step Guide for Retail Investors",
        slug="how-to-apply-ipo-online-asba-upi-guide",
        raw_content=guide5_html,
        excerpt="Step-by-step tutorial on applying for Indian IPOs online using ASBA and UPI: broker instructions, mandate approvals, and fund unblocking timelines."
    )
    
    print("\n=== ALL 5 FOUNDATIONAL IPO EDUCATION GUIDES PUBLISHED SUCCESSFULLY! ===")
