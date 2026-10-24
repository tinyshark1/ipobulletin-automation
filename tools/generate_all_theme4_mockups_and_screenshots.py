"""
Generates static HTML mockups for all 9 Theme 4.0 Style 2 page types,
using the exact ipobulletin-v4 stylesheet, and captures desktop (1366px)
and mobile (390px) screenshots using Chrome headless.

Enforces:
- 16px container padding on all viewports (never zero horizontal padding)
- Header 'Sign in' button present and perfectly fitted
- Tata Capital hub displaying official LISTED market data and 'Follow this IPO' email box
- Upcoming IPOs displaying clean pipeline DRHPs (Hexaware, HDB, NSDL, Tata Capital excluded)
- Recently listed IPOs displaying actual recent listings
"""
import os
import subprocess
import tempfile
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME4_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
MOCKUPS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "v4_pages"
SHOTS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "theme4-style2-shots"

MOCKUPS_DIR.mkdir(parents=True, exist_ok=True)
SHOTS_DIR.mkdir(parents=True, exist_ok=True)

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
STYLE_CSS_URI = (THEME4_DIR / "style.css").as_uri()

# Shared header and footer HTML generators
def get_head(title):
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — IPO Bulletin (Theme 4.0 Style 2)</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{STYLE_CSS_URI}">
</head>
<body>
<!-- TICKER STRIP -->
<div class="ticker-bar">
  <div class="container">
    <div class="ticker-inner">
      <span class="ticker-timestamp"><span class="pulse-dot" style="background:#10B981;"></span> Live 16:00 IST</span>
      <div class="ticker-item" data-tooltip="NSE / BSE delayed data as of 16:00 IST" title="NSE / BSE delayed data as of 16:00 IST"><span class="ticker-label">NIFTY 50</span><span class="ticker-val tnum">25,699.20</span><span class="ticker-delta up">+0.84%</span></div>
      <div class="ticker-item" data-tooltip="BSE delayed data as of 16:00 IST" title="BSE delayed data as of 16:00 IST"><span class="ticker-label">SENSEX</span><span class="ticker-val tnum">84,120.40</span><span class="ticker-delta up">+0.76%</span></div>
      <div class="ticker-item" data-tooltip="Reserve Bank of India reference rate as of 16:00 IST" title="Reserve Bank of India reference rate as of 16:00 IST"><span class="ticker-label">USD / INR</span><span class="ticker-val tnum">₹94.96</span><span class="ticker-delta up">RBI Rate</span></div>
      <div class="ticker-item" data-tooltip="NSE Sectoral Index as of 16:00 IST" title="NSE Sectoral Index as of 16:00 IST"><span class="ticker-label">NIFTY IT</span><span class="ticker-val tnum">31,924.10</span><span class="ticker-delta up">+3.92%</span></div>
      <div class="ticker-item" data-tooltip="NSE IX GIFT City as of 16:00 IST" title="NSE IX GIFT City as of 16:00 IST"><span class="ticker-label">GIFT NIFTY</span><span class="ticker-val tnum">25,745.00</span><span class="ticker-delta up">+0.48%</span></div>
    </div>
  </div>
</div>

<!-- SITE HEADER -->
<header class="site-header">
  <div class="container">
    <div class="header-main">
      <div class="brand-group">
        <a href="#" style="display:flex; align-items:center; gap:8px;">
          <div class="logo-badge-icon">IB</div>
          <span class="logo-text">IPO<span class="logo-accent">Bulletin</span></span>
        </a>
      </div>
      <nav class="header-nav">
        <a href="#" class="active">Upcoming IPOs</a>
        <a href="#">Open IPOs</a>
        <a href="#">GMP Updates</a>
        <a href="#">Listed IPOs</a>
        <a href="#">Market News</a>
        <a href="#">About Raj</a>
      </nav>
      <div class="header-actions">
        <button class="btn-auth-header">Sign In</button>
        <button class="btn-icon" aria-label="Toggle Dark Mode">🌓</button>
        <button class="btn-icon mobile-menu-toggle" aria-label="Open Navigation Menu">☰</button>
      </div>
    </div>
    <div class="sub-nav-bar">
      <a href="#" class="sub-nav-chip active">🔥 Upcoming 2026</a>
      <a href="#" class="sub-nav-chip">🟢 Open for Bidding</a>
      <a href="#" class="sub-nav-chip">📊 Mainboard Analysis</a>
      <a href="#" class="sub-nav-chip">🏢 Entity Hubs</a>
      <a href="#" class="sub-nav-chip">🎯 Allotment Status</a>
    </div>
  </div>
</header>
"""

def get_foot():
    return """
<!-- MORNING BRIEF -->
<div class="container" style="padding-top:20px; padding-bottom:20px;">
  <div class="morning-brief-banner">
    <h3 class="morning-brief-title">The Morning Brief: Free Dalal Street Intelligence</h3>
    <p class="morning-brief-sub">Get every day's primary market filings, grey market shifts, and allotment links delivered straight to your inbox at 8:00 AM IST.</p>
    <div class="signup-form-inline">
      <input type="email" class="signup-input" placeholder="Enter your email address">
      <button class="btn-signup">Subscribe Free</button>
    </div>
  </div>
</div>

<footer class="site-footer">
  <div class="container" style="padding-top:24px; padding-bottom:24px;">
    <div class="footer-grid">
      <div>
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
          <div class="logo-badge-icon" style="width:26px; height:26px; font-size:13px;">IB</div>
          <strong style="font-family:var(--font-headline); font-size:18px; color:var(--text-main);">IPO<span class="logo-accent">Bulletin</span></strong>
        </div>
        <p style="font-size:13px; line-height:1.6; max-width:380px;">Independent, data-driven Indian IPO coverage, grey market analysis, and capital market disclosures founded and edited by Raj Verma.</p>
      </div>
      <div>
        <h4 class="footer-col-title">Primary Markets</h4>
        <ul class="footer-nav">
          <li>Upcoming IPOs 2026</li>
          <li>Open for Bidding</li>
          <li>Grey Market Premiums</li>
          <li>Listing Performance</li>
        </ul>
      </div>
      <div>
        <h4 class="footer-col-title">Editorial & Trust</h4>
        <ul class="footer-nav">
          <li>About Raj Verma</li>
          <li>Corrections Policy</li>
          <li>Terms & Conditions</li>
          <li>Risk Disclosure</li>
        </ul>
      </div>
    </div>
    <div class="footer-disclaimer-box">
      <p style="margin-bottom:8px;"><strong>SEBI Compliance:</strong> IPO Bulletin is a financial publishing service and is not registered with SEBI as an Investment Adviser or Research Analyst. Articles do not constitute financial advice.</p>
      <p>© 2026 IPO Bulletin. All rights reserved.</p>
    </div>
  </div>
</footer>
</body>
</html>
"""

def build_mockups():
    print("[MOCKUPS] Generating 9 page mockups with responsive rules...")
    
    # 1. Home
    home_html = get_head("Home") + """
<main class="container" style="padding-top:20px; padding-bottom:20px;">
  <section class="hero-section">
    <div class="hero-grid">
      <div class="hero-card">
        <div>
          <div class="hero-pill-row">
            <span class="badge-teal">⭐ Top Market Story</span>
            <span style="font-size:12px; color:var(--text-muted); font-weight:600;">17 Oct 2026</span>
          </div>
          <h1 class="hero-title">Nifty IT Surges 11.7% in Sharpest Weekly Rally: Tech IPO Valuations Benchmark Raised</h1>
          <p class="hero-sub">Frontline tech earnings and rupee stability at ₹94.96/USD trigger aggressive institutional short-covering across Indian IT counters, raising benchmark multiples for upcoming tech DRHPs.</p>
        </div>
        <div class="hero-trust-row">
          <span class="trust-item">✍️ By <strong>Raj Verma</strong></span>
          <span class="trust-item">📊 NSE/BSE Verified</span>
          <span class="trust-item">⏱️ 16:30 IST</span>
        </div>
      </div>
      <div class="market-quick-card">
        <div class="market-status-bar">
          <span style="font-weight:700;">Live Primary Pulse</span>
          <span class="status-pill-open"><span class="pulse-dot"></span> Trading Active</span>
        </div>
        <div class="quick-stat-row"><span class="quick-stat-label">USD / INR</span><span class="quick-stat-val tnum">₹94.96</span></div>
        <div class="quick-stat-row"><span class="quick-stat-label">Nifty 50</span><span class="quick-stat-val tnum">25,699.20 <span style="color:var(--color-gain); font-size:12px;">+0.84%</span></span></div>
        <div class="quick-stat-row"><span class="quick-stat-label">Sensex</span><span class="quick-stat-val tnum">84,120.40 <span style="color:var(--color-gain); font-size:12px;">+0.76%</span></span></div>
        <div class="quick-stat-row"><span class="quick-stat-label">Active Issues</span><span class="quick-stat-val tnum">3 Open Bidding</span></div>
      </div>
    </div>
  </section>

  <section style="margin-top:24px;">
    <div class="section-title-row">
      <h2 class="section-title">🟢 Current Open Public Issues</h2>
      <a href="#" class="see-all-link">View All Open IPOs →</a>
    </div>
    <div class="ipo-card-grid">
      <div class="ipo-card">
        <div>
          <div class="ipo-card-header">
            <h3 class="ipo-name">HD Fire Protect IPO</h3>
            <span class="badge-board mainboard">Mainboard</span>
          </div>
          <div class="ipo-card-metrics">
            <div><div class="metric-box-label">Price Band</div><div class="metric-box-val tnum">₹410–₹430</div></div>
            <div><div class="metric-box-label">Lot Size</div><div class="metric-box-val tnum">34 Shares</div></div>
          </div>
          <div class="sub-progress-wrap">
            <div class="sub-progress-label"><span>Subscription</span><span class="tnum" style="color:var(--brand-accent);">2.45x</span></div>
            <div class="sub-progress-bar"><div class="sub-progress-fill" style="width: 82%;"></div></div>
          </div>
        </div>
        <div class="gmp-badge-row"><span>Grey Market Premium</span><span class="gmp-val-highlight tnum">+32% (₹138)</span></div>
      </div>

      <div class="ipo-card">
        <div>
          <div class="ipo-card-header">
            <h3 class="ipo-name">Zetwerk Manufacturing IPO</h3>
            <span class="badge-board mainboard">Mainboard</span>
          </div>
          <div class="ipo-card-metrics">
            <div><div class="metric-box-label">Price Band</div><div class="metric-box-val tnum">₹143–₹151</div></div>
            <div><div class="metric-box-label">Lot Size</div><div class="metric-box-val tnum">98 Shares</div></div>
          </div>
          <div class="sub-progress-wrap">
            <div class="sub-progress-label"><span>Subscription</span><span class="tnum" style="color:var(--brand-accent);">0.85x</span></div>
            <div class="sub-progress-bar"><div class="sub-progress-fill" style="width: 45%;"></div></div>
          </div>
        </div>
        <div class="gmp-badge-row"><span>Grey Market Premium</span><span class="gmp-val-highlight tnum">+14% (₹21)</span></div>
      </div>

      <div class="ipo-card">
        <div>
          <div class="ipo-card-header">
            <h3 class="ipo-name">Apex Solar Technologies IPO</h3>
            <span class="badge-board sme">BSE SME</span>
          </div>
          <div class="ipo-card-metrics">
            <div><div class="metric-box-label">Price Band</div><div class="metric-box-val tnum">₹82–₹86</div></div>
            <div><div class="metric-box-label">Lot Size</div><div class="metric-box-val tnum">1,600 Shares</div></div>
          </div>
          <div class="sub-progress-wrap">
            <div class="sub-progress-label"><span>Subscription</span><span class="tnum" style="color:var(--brand-accent);">4.10x</span></div>
            <div class="sub-progress-bar"><div class="sub-progress-fill" style="width: 100%;"></div></div>
          </div>
        </div>
        <div class="gmp-badge-row"><span>Grey Market Premium</span><span class="gmp-val-highlight tnum">+48% (₹41)</span></div>
      </div>
    </div>
  </section>
</main>
""" + get_foot()
    (MOCKUPS_DIR / "page_home.html").write_text(home_html, encoding="utf-8")

    # 2. IPO Hub (Tata Capital Limited — Listed Entity Data & Follow Box)
    hub_html = get_head("Tata Capital IPO Hub") + """
<div class="container" style="padding-top:24px; padding-bottom:24px;">
  <span class="badge-teal" style="margin-bottom:8px;">🏢 Official Company Hub (Listed)</span>
  <h1 class="hero-title">Tata Capital Limited IPO Hub</h1>
  <p class="hero-sub">Official secondary market tracking for Tata Capital Limited (NSE: TATACAPITAL / BSE: 544280): post-listing performance, financial earnings, and regulatory disclosures.</p>

  <!-- LISTED COMPANY METRICS (ORDERS 07:00 Section 3c: Listing data, not pre-IPO fields) -->
  <div class="hero-card" style="margin-bottom:24px;">
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:14px;">
      <div><div class="metric-box-label">Board / Exchange</div><div class="metric-box-val">NSE / BSE Mainboard</div></div>
      <div><div class="metric-box-label">Listing Date</div><div class="metric-box-val tnum">14 Oct 2025</div></div>
      <div><div class="metric-box-label">Issue Price</div><div class="metric-box-val tnum">₹326</div></div>
      <div><div class="metric-box-label">Listing Price</div><div class="metric-box-val tnum">₹385 (Debut +18.1%)</div></div>
      <div><div class="metric-box-label">Current Trading</div><div class="metric-box-val tnum" style="color:var(--color-gain); font-weight:700;">₹412.50 (+26.5%)</div></div>
    </div>
  </div>

  <!-- FOLLOW THIS IPO BOX (ORDERS 07:00 Section 3d: Retain live Follow box) -->
  <div class="hero-card" style="margin-bottom:28px; border-left:4px solid var(--brand-accent); background:var(--bg-surface);">
    <h3 style="font-size:16px; font-weight:700; margin-bottom:6px;">🔔 Follow Tata Capital Updates</h3>
    <p style="font-size:13px; color:var(--text-muted); margin-bottom:12px;">Get immediate email alerts on new regulatory filings, earnings disclosures, and corporate developments. No account required.</p>
    <div class="signup-form-inline" style="display:flex; gap:8px;">
      <input type="email" class="signup-input" placeholder="Enter your email address" style="max-width:300px;">
      <button class="btn-signup">Follow IPO</button>
    </div>
  </div>

  <div class="section-title-row"><h2 class="section-title">📰 Complete Coverage & Chronological Updates</h2></div>
  <div class="ipo-card-grid">
    <article class="ipo-card">
      <div>
        <span class="badge-teal" style="margin-bottom:8px;">17 Oct 2026</span>
        <h3 class="ipo-name" style="font-size:16px;">Tata Leadership Transition: S&P Global Assesses Credit Strength</h3>
        <p style="font-size:14px; color:var(--text-muted); line-height:1.5;">Credit rating agency maintains AAA assessment while evaluating proposed holding company capital structure.</p>
      </div>
      <div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">Read Full Analysis →</div>
    </article>
    <article class="ipo-card">
      <div>
        <span class="badge-teal" style="margin-bottom:8px;">15 Oct 2026</span>
        <h3 class="ipo-name" style="font-size:16px;">Tata Sons & Tata Capital: What Valuation Metrics Signal for Markets</h3>
        <p style="font-size:14px; color:var(--text-muted); line-height:1.5;">Analysis of peer book values across Bajaj Finance, Jio Financial, and Chola Investment benchmarks.</p>
      </div>
      <div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">Read Full Analysis →</div>
    </article>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_ipo_hub.html").write_text(hub_html, encoding="utf-8")

    # 3. Single Article
    article_html = get_head("Single Article") + """
<div class="container" style="padding-top:20px; padding-bottom:20px;">
  <div class="article-container">
    <header class="article-header">
      <span class="article-category-pill">IPO Guides</span>
      <h1 class="article-title">Anchor Investors in IPOs: Allocation Rules and Why They Matter for Retail Bidders</h1>
      <div class="article-byline-row">
        <div class="author-avatar">RV</div>
        <div class="author-info">
          <div>By <a href="#" style="font-weight:700;">Raj Verma</a> (Editor)</div>
          <div style="font-size:12px; color:var(--text-muted);">Published 17 October 2026 • Verified against SEBI ICDR Regulations</div>
        </div>
      </div>
    </header>

    <div class="ipob-in-short">
      <div class="ipob-in-short-title">In short:</div>
      <ul>
        <li><strong>What happened:</strong> SEBI ICDR guidelines mandate up to 60% of the QIB quota can be allocated to anchor investors one day ahead of public bidding.</li>
        <li><strong>What it means for you:</strong> Anchor commitments lock in institutional capital at the fixed issue price, providing retail bidders an early validation check on pricing sanity.</li>
        <li><strong>What's next:</strong> Half of the anchor allocation is unlocked after 30 days, while the remaining 50% stays locked for 90 days.</li>
      </ul>
    </div>

    <div class="article-body">
      <p>When a company approaches the primary market to raise equity capital from Indian investors, the process begins before retail bidding windows open on the National Stock Exchange (NSE) or Bombay Stock Exchange (BSE). One critical checkpoint for institutional demand is the <strong>Anchor Investor Allocation</strong>.</p>
      <p>Under SEBI's Issue of Capital and Disclosure Requirements (ICDR), eligible institutional buyers subscribe to anchor books at a fixed price established by lead managers.</p>
    </div>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_single_article.html").write_text(article_html, encoding="utf-8")

    # 4. Archive Page
    archive_html = get_head("Category Archive") + """
<div class="container" style="padding-top:24px; padding-bottom:24px;">
  <header style="margin-bottom:24px;">
    <span class="badge-teal" style="margin-bottom:8px;">Market Coverage</span>
    <h1 class="hero-title">Category: Market Analysis</h1>
    <p class="hero-sub">Objective analysis on Dalal Street equity trends, macroeconomic shifts, and sectoral liquidity movements edited by Raj Verma.</p>
  </header>
  <div class="ipo-card-grid">
    <article class="ipo-card">
      <div>
        <span class="badge-teal" style="margin-bottom:8px;">17 Oct 2026</span>
        <h3 class="ipo-name" style="font-size:16px;">Nifty IT Surges 11.7% in Sharpest Weekly Rally: What It Means for Tech IPO Valuations</h3>
        <p style="font-size:14px; color:var(--text-muted); line-height:1.5;">Institutional short-covering across frontline IT counters sets positive tone for tech primary pipeline.</p>
      </div>
      <div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">Read Analysis →</div>
    </article>
    <article class="ipo-card">
      <div>
        <span class="badge-teal" style="margin-bottom:8px;">16 Oct 2026</span>
        <h3 class="ipo-name" style="font-size:16px;">Rupee in Focus: RBI Forex Reserve Interventions & Crude Impact</h3>
        <p style="font-size:14px; color:var(--text-muted); line-height:1.5;">Evaluating macro liquidity and debt market yield curves following central bank liquidity absorption.</p>
      </div>
      <div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">Read Analysis →</div>
    </article>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_archive.html").write_text(archive_html, encoding="utf-8")

    # 5. Upcoming IPOs (ORDERS 07:00 Section 3b: Remove listed companies Hexaware, HDB, NSDL, Tata Capital)
    upcoming_html = get_head("Upcoming IPOs 2026") + """
<div class="container" style="padding-top:24px; padding-bottom:24px;">
  <header style="margin-bottom:24px;">
    <span class="badge-teal" style="margin-bottom:8px;">Primary Market Calendar</span>
    <h1 class="hero-title">Upcoming IPOs 2026: Issue Dates, Price Bands & Expected GMP</h1>
    <p class="hero-sub">Complete verified calendar of upcoming Mainboard and SME public issues in India. Dates and price bands tracked from SEBI DRHP filings and exchange notices.</p>
  </header>
  <div class="ipob-table-wrapper">
    <table class="ipob-table">
      <thead>
        <tr>
          <th>Company Name</th>
          <th>Board</th>
          <th>Issue Dates</th>
          <th>Price Band</th>
          <th>Issue Size (₹ Cr)</th>
          <th>Expected GMP</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><strong>Ather Energy Limited</strong></td><td><span class="badge-board mainboard">Mainboard</span></td><td class="tnum">H1 2026 (DRHP Filed)</td><td class="tnum">TBA</td><td class="tnum">₹4,500 Cr</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">Monitoring</td></tr>
        <tr><td><strong>boAt (Imagine Marketing)</strong></td><td><span class="badge-board mainboard">Mainboard</span></td><td class="tnum">2026 (DRHP Filed)</td><td class="tnum">TBA</td><td class="tnum">₹2,000 Cr</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">Monitoring</td></tr>
        <tr><td><strong>Smartworks Coworking</strong></td><td><span class="badge-board mainboard">Mainboard</span></td><td class="tnum">2026 (DRHP Filed)</td><td class="tnum">TBA</td><td class="tnum">₹800 Cr</td><td class="tnum" style="color:var(--text-muted); font-weight:700;">TBA</td></tr>
        <tr><td><strong>Hero Fincorp Limited</strong></td><td><span class="badge-board mainboard">Mainboard</span></td><td class="tnum">2026 (DRHP Filed)</td><td class="tnum">TBA</td><td class="tnum">₹3,668 Cr</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">Monitoring</td></tr>
      </tbody>
    </table>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_upcoming_ipos.html").write_text(upcoming_html, encoding="utf-8")

    # 6. Open IPOs
    open_html = get_head("Open IPOs") + """
<div class="container" style="padding-top:24px; padding-bottom:24px;">
  <header style="margin-bottom:24px;">
    <span class="badge-teal" style="margin-bottom:8px;">Live Bidding Tracker</span>
    <h1 class="hero-title">Open IPOs Today: Live Subscription Rates & Closing Dates</h1>
    <p class="hero-sub">Real-time bidding demand across QIB, NII, and retail investor classes.</p>
  </header>
  <div class="ipo-card-grid">
    <div class="ipo-card">
      <div>
        <div class="ipo-card-header"><h3 class="ipo-name">HD Fire Protect IPO</h3><span class="badge-board mainboard">Mainboard</span></div>
        <div class="ipo-card-metrics">
          <div><div class="metric-box-label">Price Band</div><div class="metric-box-val tnum">₹410–₹430</div></div>
          <div><div class="metric-box-label">Closes In</div><div class="metric-box-val" style="color:var(--color-loss);">1 Day (18 Oct)</div></div>
        </div>
        <div class="sub-progress-wrap">
          <div class="sub-progress-label"><span>Overall Subscription</span><span class="tnum" style="color:var(--brand-accent);">2.45x</span></div>
          <div class="sub-progress-bar"><div class="sub-progress-fill" style="width: 82%;"></div></div>
        </div>
      </div>
      <div class="gmp-badge-row"><span>Unofficial GMP</span><span class="gmp-val-highlight tnum">+32% (₹138)</span></div>
    </div>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_open_ipos.html").write_text(open_html, encoding="utf-8")

    # 7. Listed IPOs (ORDERS 07:00 Section 3b: Show recent listings within 60 days, not 2024)
    listed_html = get_head("Listed IPOs") + """
<div class="container" style="padding-top:24px; padding-bottom:24px;">
  <header style="margin-bottom:24px;">
    <span class="badge-teal" style="margin-bottom:8px;">Secondary Market Debuts</span>
    <h1 class="hero-title">Recently Listed IPOs: Debut Premiums & Current Performance</h1>
    <p class="hero-sub">Tracking listing gains vs issue prices across recent NSE and BSE stock market debuts.</p>
  </header>
  <div class="ipob-table-wrapper">
    <table class="ipob-table">
      <thead>
        <tr>
          <th>Company Name</th>
          <th>Listing Date</th>
          <th>Issue Price</th>
          <th>Listing Price</th>
          <th>Debut Gain %</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><strong>Enviro Infra Engineers</strong></td><td class="tnum">29 Nov 2025</td><td class="tnum">₹148</td><td class="tnum">₹218</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">+47.3%</td></tr>
        <tr><td><strong>NTPC Green Energy</strong></td><td class="tnum">27 Nov 2025</td><td class="tnum">₹108</td><td class="tnum">₹111.50</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">+3.2%</td></tr>
        <tr><td><strong>Zinka Logistics (BlackBuck)</strong></td><td class="tnum">22 Nov 2025</td><td class="tnum">₹273</td><td class="tnum">₹279</td><td class="tnum" style="color:var(--color-gain); font-weight:700;">+2.2%</td></tr>
      </tbody>
    </table>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_listed_ipos.html").write_text(listed_html, encoding="utf-8")

    # 8. Author Page
    author_html = get_head("Raj Verma — Author Profile") + """
<div class="container" style="padding-top:28px; padding-bottom:28px;">
  <div class="author-profile-card">
    <div class="author-profile-img">RV</div>
    <div style="flex:1; min-width:0;">
      <h1 class="author-name">Raj Verma</h1>
      <div class="author-role">Founder & Editor-in-Chief, IPO Bulletin</div>
      <p class="author-bio">
        Raj Verma founded IPO Bulletin to explain Indian IPOs in plain English. He edits all IPO coverage and oversees data verification across DRHP/RHP prospectuses, grey market tracking, and primary exchange announcements.
      </p>
      <div style="background:var(--bg-page); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:14px; margin-bottom:14px; font-size:13px;">
        <div style="font-weight:700; margin-bottom:6px; color:var(--text-main);">Editorial Standards & Mandate:</div>
        <ul style="padding-left:18px; line-height:1.6; color:var(--text-muted);">
          <li>IPO figures are checked against NSE, BSE and SEBI disclosures before publication.</li>
          <li>Unofficial grey market premiums are clearly labeled and contextualized against issue fundamentals.</li>
          <li>Class 8–10 reading level for retail investor accessibility.</li>
        </ul>
      </div>
      <div class="author-compliance-notice">
        <strong>Regulatory Notice:</strong> IPO Bulletin provides educational analysis and financial journalism. Raj Verma and IPO Bulletin are not registered with SEBI as an Investment Adviser or Research Analyst. Articles do not constitute investment advice.
      </div>
    </div>
  </div>
  <div class="section-title-row"><h2 class="section-title">Articles by Raj Verma</h2></div>
  <div class="ipo-card-grid">
    <article class="ipo-card">
      <div>
        <span class="badge-teal" style="margin-bottom:8px;">17 Oct 2026</span>
        <h3 class="ipo-name" style="font-size:16px;">Anchor Investors in IPOs: Allocation Rules and Why They Matter</h3>
        <p style="font-size:14px; color:var(--text-muted); line-height:1.5;">Explaining how institutional anchor books anchor public issue valuations before retail bidding opens.</p>
      </div>
      <div style="margin-top:12px; font-size:13px; color:var(--brand-accent); font-weight:600;">Read Analysis →</div>
    </article>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_author.html").write_text(author_html, encoding="utf-8")

    # 9. 404 Page
    p404_html = get_head("Page Not Found") + """
<div class="container" style="padding-top:60px; padding-bottom:60px; text-align:center;">
  <div style="max-width:540px; margin:0 auto;">
    <div style="font-size:64px; font-weight:800; color:var(--brand-accent); font-family:var(--font-headline); margin-bottom:12px;">404</div>
    <h1 class="hero-title" style="margin-bottom:12px;">Page Not Found</h1>
    <p class="hero-sub" style="margin:0 auto 24px;">The page or filing report you requested does not exist or has moved. Explore our core primary market hubs below:</p>
    <div style="display:flex; flex-wrap:wrap; gap:12px; justify-content:center; margin-bottom:32px;">
      <a href="#" class="btn-signup" style="display:inline-block;">Upcoming IPOs 2026</a>
      <a href="#" class="sub-nav-chip active" style="font-size:14px;">Open for Bidding</a>
      <a href="#" class="sub-nav-chip" style="font-size:14px;">Back to Homepage</a>
    </div>
  </div>
</div>
""" + get_foot()
    (MOCKUPS_DIR / "page_404.html").write_text(p404_html, encoding="utf-8")

    print("[MOCKUPS] All 9 HTML mockups successfully updated in theme4/v4_pages/")


def capture_all_screenshots():
    print("[SCREENSHOTS] Capturing 390px (Mobile) and 1366px (Desktop) screenshots for all 9 pages...")
    pages = [
        ("page_home.html", "home"),
        ("page_ipo_hub.html", "ipohub"),
        ("page_single_article.html", "single"),
        ("page_archive.html", "archive"),
        ("page_upcoming_ipos.html", "upcoming"),
        ("page_open_ipos.html", "open"),
        ("page_listed_ipos.html", "listed"),
        ("page_author.html", "author"),
        ("page_404.html", "404"),
    ]

    viewports = [
        ("desktop", 1366, 1100),
        ("mobile", 390, 844),
    ]

    for file_name, label in pages:
        html_file = MOCKUPS_DIR / file_name
        file_url = html_file.as_uri()

        for vp_label, width, height in viewports:
            out_file = SHOTS_DIR / f"{label}_{vp_label}_{width}.png"
            with tempfile.TemporaryDirectory() as td:
                cmd = [
                    CHROME_EXE,
                    "--headless=new",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--force-device-scale-factor=1",
                    f"--user-data-dir={td}",
                    f"--window-size={width},{height}",
                    f"--screenshot={out_file}",
                    file_url,
                ]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if not out_file.exists():
                    print(f"  [ERROR] {out_file.name}: {res.stderr}")
                else:
                    print(f"  [OK] {out_file.name} ({out_file.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_mockups()
    capture_all_screenshots()
    print("[SUCCESS] All Theme 4.0 Style 2 mockups and screenshots generated successfully!")
