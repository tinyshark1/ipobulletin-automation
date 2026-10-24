"""
Generates static HTML mockups and captures desktop (1366px) and mobile (390px)
screenshots for the new Reader Accounts & Moderated Discussions features:
1. Sign-up Modal (Step 1)
2. OTP Verification Modal (Step 2)
3. Comment Box Logged-Out
4. Comment Box Logged-In
5. Reader Profile Page (DPDP compliance)
"""

import os
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME4_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
ACCOUNTS_DIR = ROOT / "wp-plugin" / "ipob-accounts"
MOCKUPS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "accounts_pages"
SHOTS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "theme4-style2-shots"

MOCKUPS_DIR.mkdir(parents=True, exist_ok=True)
SHOTS_DIR.mkdir(parents=True, exist_ok=True)

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
STYLE_CSS_URI = (THEME4_DIR / "style.css").as_uri()
ACCOUNTS_CSS_URI = (ACCOUNTS_DIR / "assets" / "css" / "accounts.css").as_uri()

def get_base_html(title, body_content, is_modal_active=False):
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
  <link rel="stylesheet" href="{ACCOUNTS_CSS_URI}">
</head>
<body {'class="modal-open"' if is_modal_active else ''}>

<!-- TICKER STRIP -->
<div class="ticker-bar">
  <div class="container">
    <div class="ticker-inner">
      <span class="ticker-timestamp"><span class="pulse-dot" style="background:#10B981;"></span> Live 16:00 IST</span>
      <div class="ticker-item" data-tooltip="NSE / BSE delayed data as of 16:00 IST" title="NSE / BSE delayed data as of 16:00 IST"><span class="ticker-label">NIFTY 50</span><span class="ticker-val tnum">25,699.20</span><span class="ticker-delta up">+0.84%</span></div>
      <div class="ticker-item" data-tooltip="BSE delayed data as of 16:00 IST" title="BSE delayed data as of 16:00 IST"><span class="ticker-label">SENSEX</span><span class="ticker-val tnum">84,120.40</span><span class="ticker-delta up">+0.76%</span></div>
      <div class="ticker-item" data-tooltip="Reserve Bank of India reference rate as of 16:00 IST" title="Reserve Bank of India reference rate as of 16:00 IST"><span class="ticker-label">USD / INR</span><span class="ticker-val tnum">₹94.96</span><span class="ticker-delta up">RBI Rate</span></div>
      <div class="ticker-item" data-tooltip="NSE Sectoral Index as of 16:00 IST" title="NSE Sectoral Index as of 16:00 IST"><span class="ticker-label">NIFTY IT</span><span class="ticker-val tnum">31,924.10</span><span class="ticker-delta up">+3.92%</span></div>
    </div>
  </div>
</div>

<!-- SITE HEADER -->
<header class="site-header">
  <div class="container">
    <div class="header-main">
      <div class="brand-group">
        <a href="#" style="display:flex; align-items:center; gap:10px;">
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
  </div>
</header>

<main>
  {body_content}
</main>

<footer class="site-footer">
  <div class="container">
    <div class="footer-disclaimer-box">
      <p><strong>SEBI Compliance:</strong> IPO Bulletin is an informational publishing desk. Independent data checked against NSE/BSE filings.</p>
      <p>© 2026 IPO Bulletin. All rights reserved.</p>
    </div>
  </div>
</footer>
</body>
</html>
"""

def generate_mockups():
    # 1. Sign-Up Modal (Step 1)
    signup_modal = """
    <div class="container" style="padding:40px 16px; text-align:center;">
      <h1 class="hero-title">Ather Energy Limited IPO Analysis</h1>
      <p style="color:var(--text-muted);">Background page content blurred under modal overlay.</p>
    </div>

    <!-- AUTH MODAL STEP 1 -->
    <div class="ipob-auth-modal is-active" style="opacity:1; visibility:visible;">
      <div class="ipob-auth-dialog">
        <button type="button" class="ipob-modal-close-btn">&times;</button>
        <div class="ipob-modal-header">
          <div style="display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:8px; background:var(--brand-accent); color:#FFF; font-weight:800; font-size:15px; margin-bottom:8px;">IB</div>
          <h3 class="ipob-modal-title">Reader Sign In / Sign Up</h3>
          <p class="ipob-modal-subtitle">Passwordless email login. Enter your email to receive a secure 6-digit login code.</p>
        </div>

        <form class="ipob-auth-form" onsubmit="return false;">
          <div class="ipob-form-group">
            <label class="ipob-form-label">Email Address</label>
            <input type="email" class="ipob-form-input" value="investor@dalalstreet.in">
          </div>

          <div class="ipob-form-group">
            <label class="ipob-form-label">Display Name <span style="font-weight:400; color:var(--text-muted);">(optional)</span></label>
            <input type="text" class="ipob-form-input" value="Priya Sharma">
          </div>

          <div class="ipob-consent-row">
            <input type="checkbox" checked style="margin-top:2px;">
            <label>
              I agree to the <a href="#" style="color:var(--brand-accent);">Terms of Service</a> and <a href="#" style="color:var(--brand-accent);">Privacy Policy</a>. IPO Bulletin will only use your email to send login codes and selected IPO alerts.
            </label>
          </div>

          <div class="ipob-consent-row">
            <input type="checkbox" checked style="margin-top:2px;">
            <label>Send me the free Morning Brief (primary market updates at 8:00 AM IST).</label>
          </div>

          <!-- TURNSTILE BADGE -->
          <div style="background:var(--bg-page); border:1px solid var(--border-color); border-radius:6px; padding:8px 12px; display:flex; align-items:center; justify-content:space-between; font-size:12px; color:var(--text-muted);">
            <div style="display:flex; align-items:center; gap:8px;">
              <span style="color:#10B981; font-weight:700;">✓</span>
              <span>Cloudflare Turnstile Verified</span>
            </div>
            <span style="font-size:10px; opacity:0.7;">Bot Protection</span>
          </div>

          <button type="button" class="ipob-btn-primary">
            Send Verification Code →
          </button>
        </form>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_signup.html").write_text(get_base_html("Reader Sign Up", signup_modal, True), encoding="utf-8")

    # 2. OTP Verification Modal (Step 2)
    otp_modal = """
    <div class="container" style="padding:40px 16px; text-align:center;">
      <h1 class="hero-title">Ather Energy Limited IPO Analysis</h1>
    </div>

    <!-- AUTH MODAL STEP 2 -->
    <div class="ipob-auth-modal is-active" style="opacity:1; visibility:visible;">
      <div class="ipob-auth-dialog">
        <button type="button" class="ipob-modal-close-btn">&times;</button>
        <div class="ipob-modal-header">
          <div style="display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:8px; background:var(--brand-accent); color:#FFF; font-weight:800; font-size:15px; margin-bottom:8px;">IB</div>
          <h3 class="ipob-modal-title">Enter Verification Code</h3>
          <p class="ipob-modal-subtitle">We sent a 6-digit code to <strong style="color:var(--text-main);">investor@dalalstreet.in</strong>. Valid for 10 minutes.</p>
        </div>

        <div class="ipob-notice ipob-notice-success" style="margin-bottom:14px; font-size:12px;">
          ✓ Verification code sent! Please check your inbox (and spam folder).
        </div>

        <form class="ipob-auth-form" onsubmit="return false;">
          <div class="ipob-otp-input-row">
            <div class="ipob-otp-boxes">
              <input type="text" class="ipob-otp-box" value="4" readonly>
              <input type="text" class="ipob-otp-box" value="8" readonly>
              <input type="text" class="ipob-otp-box" value="2" readonly>
              <input type="text" class="ipob-otp-box" value="9" readonly>
              <input type="text" class="ipob-otp-box" value="1" readonly>
              <input type="text" class="ipob-otp-box" value="0" readonly>
            </div>
          </div>

          <p style="font-size:12px; color:var(--text-muted); text-align:center; margin:0 0 14px 0;">
            Code expires in <strong>09:42</strong> • Single use security
          </p>

          <button type="button" class="ipob-btn-primary">
            Verify & Log In
          </button>
        </form>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_otp.html").write_text(get_base_html("Enter OTP Code", otp_modal, True), encoding="utf-8")

    # 3. Comment Box Logged-Out
    comments_logged_out = """
    <div class="container" style="max-width:840px; padding:32px 16px;">
      <span class="badge-teal" style="margin-bottom:8px;">Mainboard IPO Filing</span>
      <h1 class="hero-title">Tata Capital Limited IPO: RHP Deep-Dive</h1>
      <p style="font-size:16px; color:var(--text-muted); line-height:1.7;">
        Tata Capital has filed its red herring prospectus targeting a ₹15,000 crore primary and secondary offering. Below is the discussion section restricted to authenticated readers.
      </p>

      <!-- WAS THIS HELPFUL WIDGET (OPEN TO ALL) -->
      <div class="feedback-box-wrap" style="margin-top:32px;">
        <div class="feedback-title">Was this article helpful to your analysis?</div>
        <div class="feedback-button-row">
          <button class="btn-feedback">👍 Yes, helpful</button>
          <button class="btn-feedback">👎 Needs improvement</button>
        </div>
      </div>

      <!-- COMMENTS SECTION: LOGGED OUT STATE -->
      <div id="comments" class="comments-area" style="margin-top:36px; padding-top:28px; border-top:1px solid var(--border-color);">
        <h3 class="section-title">💬 Reader Discussions & Insights</h3>
        
        <div class="ipob-comment-policy-banner">
          <strong>Community Policy:</strong> IPO Bulletin is an informational research desk. Comments offering stock tips, buy/sell targets, price calls, or Telegram/WhatsApp solicitations are prohibited and removed immediately.
        </div>

        <!-- LOGGED OUT GATE -->
        <div class="ipob-comment-gate">
          <div class="ipob-comment-gate-title">Join the Discussion</div>
          <p class="ipob-comment-gate-desc">
            Only registered readers can post comments to keep discussions insightful, verified, and free of scam tips. Passwordless email login takes less than 30 seconds.
          </p>
          <button type="button" class="btn-primary" style="margin: 0 auto; display:inline-flex;">
            Log In or Sign Up with Email →
          </button>
        </div>

        <!-- COMMENTS LIST -->
        <ol class="comment-list" style="list-style:none; padding:0; display:flex; flex-direction:column; gap:14px;">
          <li class="comment-card">
            <div class="comment-meta-row">
              <div style="display:flex; align-items:center; gap:8px;">
                <div class="author-avatar" style="width:28px; height:28px; font-size:12px;">AK</div>
                <strong style="font-size:13px;">Anand Kulkarni</strong>
                <span class="badge-teal" style="font-size:10px; padding:1px 5px;">Signed-in reader</span>
                <span style="font-size:12px; color:var(--text-muted);">• 2 hours ago</span>
              </div>
              <button class="ipob-report-btn">Report</button>
            </div>
            <div style="font-size:14px; line-height:1.6;">
              <span style="display:inline-block; font-size:11px; font-weight:700; color:var(--brand-accent); background:rgba(13,148,136,0.1); padding:2px 6px; border-radius:4px; margin-right:6px;">[Demo Mockup Comment]</span>Notice the net NPA ratio dropped from 0.8% to 0.4% year-over-year. Very conservative provisioning compared to peers.
            </div>
          </li>
        </ol>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_comments_logged_out.html").write_text(get_base_html("Discussion (Logged Out)", comments_logged_out), encoding="utf-8")

    # 4. Comment Box Logged-In
    comments_logged_in = """
    <div class="container" style="max-width:840px; padding:32px 16px;">
      <span class="badge-teal" style="margin-bottom:8px;">Mainboard IPO Filing</span>
      <h1 class="hero-title">Tata Capital Limited IPO: RHP Deep-Dive</h1>

      <!-- COMMENTS SECTION: LOGGED IN STATE -->
      <div id="comments" class="comments-area" style="margin-top:36px; padding-top:28px; border-top:1px solid var(--border-color);">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px;">
          <h3 class="section-title" style="margin-bottom:0;">💬 Reader Discussions & Insights (1)</h3>
        </div>

        <div class="ipob-comment-policy-banner">
          <strong>Community Policy:</strong> IPO Bulletin is an informational research desk. Comments offering stock tips, buy/sell targets, price calls, or Telegram/WhatsApp solicitations are prohibited and removed immediately.
        </div>

        <!-- LOGGED IN COMMENT FORM -->
        <div class="comment-respond-card" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:10px; padding:20px; margin-bottom:28px;">
          <div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
            <div class="author-avatar" style="width:32px; height:32px; font-size:13px;">PS</div>
            <div>
              <strong style="font-size:14px;">Priya Sharma</strong>
              <span class="badge-teal" style="font-size:11px; padding:2px 6px; margin-left:6px;">Verified Reader</span>
            </div>
          </div>

          <form onsubmit="return false;">
            <textarea class="question-input" rows="3" placeholder="Share your analysis or question about Tata Capital's capital adequacy ratio..." style="margin-bottom:12px;"></textarea>
            <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
              <span style="font-size:12px; color:var(--text-muted);">First comments are held briefly for editorial review.</span>
              <button type="button" class="btn-primary" style="padding:8px 18px; font-size:13px;">Post Comment</button>
            </div>
          </form>
        </div>

        <!-- COMMENT CARD -->
        <ol class="comment-list" style="list-style:none; padding:0; display:flex; flex-direction:column; gap:14px;">
          <li class="comment-card">
            <div class="comment-meta-row">
              <div style="display:flex; align-items:center; gap:8px;">
                <div class="author-avatar" style="width:28px; height:28px; font-size:12px;">AK</div>
                <strong style="font-size:13px;">Anand Kulkarni</strong>
                <span class="badge-teal" style="font-size:10px; padding:1px 5px;">Signed-in reader</span>
                <span style="font-size:12px; color:var(--text-muted);">• 2 hours ago</span>
              </div>
              <button class="ipob-report-btn">Report</button>
            </div>
            <div style="font-size:14px; line-height:1.6;">
              <span style="display:inline-block; font-size:11px; font-weight:700; color:var(--brand-accent); background:rgba(13,148,136,0.1); padding:2px 6px; border-radius:4px; margin-right:6px;">[Demo Mockup Comment]</span>Notice the net NPA ratio dropped from 0.8% to 0.4% year-over-year. Very conservative provisioning compared to peers.
            </div>
            <div style="margin-top:8px;">
              <a href="#" style="font-size:12px; color:var(--brand-accent); font-weight:600;">Reply ↩</a>
            </div>
          </li>
        </ol>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_comments_logged_in.html").write_text(get_base_html("Discussion (Logged In)", comments_logged_in), encoding="utf-8")

    # 5. Reader Profile Page
    profile_page = """
    <div class="container">
      <div class="ipob-profile-container">
        <!-- PROFILE HEADER -->
        <div class="profile-header-card">
          <div class="profile-avatar-large">PS</div>
          <div class="profile-info-main">
            <h2 class="profile-name">Priya Sharma</h2>
            <div class="profile-meta">
              <span>📧 p***@dalalstreet.in</span>
              <span>💬 3 discussions</span>
              <span>🛡️ Verified Reader</span>
            </div>
          </div>
          <div class="profile-actions-top">
            <a href="#" class="btn-outline-danger">Sign Out</a>
          </div>
        </div>

        <!-- PROFILE SECTIONS -->
        <div class="profile-sections-grid">
          <!-- DISPLAY NAME -->
          <div class="profile-card">
            <h3 class="profile-card-title">Reader Identity</h3>
            <p class="profile-card-desc">Your display name appears beside your comments on IPO hubs and analysis articles. We never display your email publicly.</p>
            <form onsubmit="return false;" class="profile-form">
              <label class="form-label" style="font-size:13px; font-weight:600; display:block; margin-bottom:6px;">Display Name</label>
              <div class="input-with-button">
                <input type="text" class="form-control" value="Priya Sharma">
                <button type="button" class="btn-primary" style="padding:8px 18px;">Save Name</button>
              </div>
            </form>
          </div>

          <!-- NOTIFICATIONS -->
          <div class="profile-card">
            <h3 class="profile-card-title">Email Notification Preferences</h3>
            <p class="profile-card-desc">Choose which updates you receive. You can modify these preferences or unsubscribe at any time.</p>
            <div class="toggle-row">
              <div>
                <div class="toggle-title">Primary Market & Allotment Alerts</div>
                <div class="toggle-desc">Receive notifications when new DRHP/RHP filings land or when allotment links go live.</div>
              </div>
              <label class="switch">
                <input type="checkbox" checked>
                <span class="slider round"></span>
              </label>
            </div>
          </div>

          <!-- DPDP ACT COMPLIANCE & ACCOUNT ERASURE -->
          <div class="profile-card danger-zone">
            <h3 class="profile-card-title text-danger">Data Rights & Account Deletion (DPDP Act)</h3>
            <p class="profile-card-desc">Under India's Digital Personal Data Protection (DPDP) Act 2023, you have the right to full erasure. Deleting your account will permanently remove your login credentials, email address, and personal metadata from our servers. Any published comments will be anonymized to "Former Reader" to preserve conversation continuity.</p>
            <button type="button" class="btn-danger">Delete My Account Permanently</button>
          </div>
        </div>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_profile.html").write_text(get_base_html("Reader Profile", profile_page), encoding="utf-8")

    # 6. Avatar Picker UI (10 Built-In Avatars + Photo Upload)
    avatar_picker_page = f"""
    <div class="container">
      <div class="ipob-profile-container">
        <!-- PROFILE HEADER WITH AVATAR 1 -->
        <div class="profile-header-card">
          <div class="profile-avatar-large" style="padding:0; overflow:hidden; background:transparent;">
            <img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-1.svg').as_uri()}" alt="Current Avatar" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
          </div>
          <div class="profile-info-main">
            <h2 class="profile-name">Priya Sharma</h2>
            <div class="profile-meta">
              <span>📧 p***@dalalstreet.in</span>
              <span>💬 3 discussions</span>
              <span>🛡️ Verified Reader</span>
            </div>
          </div>
          <div class="profile-actions-top">
            <a href="#" class="btn-outline-danger">Sign Out</a>
          </div>
        </div>

        <!-- AVATAR PICKER CARD -->
        <div class="profile-card">
          <h3 class="profile-card-title">Profile Picture & Avatar</h3>
          <p class="profile-card-desc">Choose one of 10 official IPO Bulletin illustrated avatars, or upload your own photo (max 2 MB, converted to 256×256 WebP with EXIF stripped). Never uses third-party Gravatar tracking.</p>

          <div style="margin-bottom:20px;">
            <label class="form-label" style="font-size:13px; font-weight:700; display:block; margin-bottom:10px;">Select Built-In Avatar (Active Immediately)</label>
            <div class="ipob-avatar-grid">
              <button class="ipob-avatar-option-btn is-selected" title="Avatar 1"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-1.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 2"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-2.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 3"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-3.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 4"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-4.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 5"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-5.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 6"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-6.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 7"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-7.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 8"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-8.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 9"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-9.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
              <button class="ipob-avatar-option-btn" title="Avatar 10"><img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-10.svg').as_uri()}" style="width:46px; height:46px; border-radius:50%;"></button>
            </div>
            <div style="font-size:12px; color:#10B981; font-weight:600; margin-top:6px;">✓ Current: Professional Woman avatar selected</div>
          </div>

          <div style="padding-top:16px; border-top:1px solid var(--border-color);">
            <label class="form-label" style="font-size:13px; font-weight:700; display:block; margin-bottom:8px;">Or Upload Your Own Photo</label>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
              <input type="file" class="form-control" style="padding:8px 12px; font-size:13px; flex:1; min-width:200px;">
              <button type="button" class="btn-primary" style="padding:8px 18px; white-space:nowrap;">Upload Photo</button>
            </div>
            <p style="font-size:12px; color:var(--text-muted); margin:8px 0 0 0;">
              Max 2 MB (JPG/PNG/WebP). To prevent spam, uploaded custom photos appear on public comments after your first comment is approved. Built-in avatars are active immediately. Max 3 changes/day.
            </p>
          </div>
        </div>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_avatar_picker.html").write_text(get_base_html("Choose Avatar", avatar_picker_page), encoding="utf-8")

    # 7. Comment Thread with Avatars
    comment_with_avatar_page = f"""
    <div class="container" style="max-width:840px; padding:32px 16px;">
      <span class="badge-teal" style="margin-bottom:8px;">Mainboard IPO Filing</span>
      <h1 class="hero-title">Tata Capital Limited IPO: RHP Deep-Dive</h1>

      <div id="comments" class="comments-area" style="margin-top:36px; padding-top:28px; border-top:1px solid var(--border-color);">
        <h3 class="section-title">💬 Reader Discussions & Insights (3)</h3>

        <div class="ipob-comment-policy-banner">
          <strong>Community Policy:</strong> IPO Bulletin is an informational research desk. Comments offering stock tips, buy/sell targets, price calls, or Telegram/WhatsApp solicitations are prohibited and removed immediately.
        </div>

        <!-- COMMENT CARD 1: Priya Sharma (Avatar 1) -->
        <ol class="comment-list" style="list-style:none; padding:0; display:flex; flex-direction:column; gap:14px;">
          <li class="comment-card">
            <div class="comment-meta-row">
              <div style="display:flex; align-items:center; gap:10px;">
                <div class="author-avatar" style="width:32px; height:32px; padding:0; overflow:hidden; background:transparent;">
                  <img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-1.svg').as_uri()}" alt="Priya Sharma" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
                </div>
                <div>
                  <strong style="font-size:13px; color:var(--text-main);">Priya Sharma</strong>
                  <span class="badge-teal" style="font-size:10px; padding:1px 5px; margin-left:4px;">Verified Reader</span>
                  <span style="font-size:12px; color:var(--text-muted); margin-left:6px;">• 2 hours ago</span>
                </div>
              </div>
              <button class="ipob-report-btn">Report</button>
            </div>
            <div style="font-size:14px; line-height:1.6; color:var(--text-main);">
              Notice the net NPA ratio dropped from 0.8% to 0.4% year-over-year in the latest DRHP update. Very conservative provisioning compared to NBFC peers.
            </div>
            <div style="margin-top:8px;">
              <a href="#" style="font-size:12px; color:var(--brand-accent); font-weight:600;">Reply ↩</a>
            </div>

            <!-- THREADED REPLY (1 LEVEL): Vikram S. (Avatar 7: Candlestick) -->
            <div style="margin-top:14px; padding-left:20px; border-left:2px solid var(--brand-accent);">
              <div class="comment-meta-row">
                <div style="display:flex; align-items:center; gap:8px;">
                  <div class="author-avatar" style="width:26px; height:26px; padding:0; overflow:hidden; background:transparent;">
                    <img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-7.svg').as_uri()}" alt="Vikram S." style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
                  </div>
                  <strong style="font-size:13px; color:var(--text-main);">Vikram S.</strong>
                  <span class="badge-teal" style="font-size:9px; padding:1px 4px;">Verified Reader</span>
                  <span style="font-size:11px; color:var(--text-muted); margin-left:4px;">• 1 hour ago</span>
                </div>
                <button class="ipob-report-btn">Report</button>
              </div>
              <div style="font-size:13px; line-height:1.5; color:var(--text-main);">
                Agreed Priya. Their tier-1 capital adequacy ratio also sits comfortably above 18.2%, providing substantial headroom for credit expansion.
              </div>
            </div>
          </li>

          <!-- COMMENT CARD 2: Anand Kulkarni (Avatar 2) -->
          <li class="comment-card">
            <div class="comment-meta-row">
              <div style="display:flex; align-items:center; gap:10px;">
                <div class="author-avatar" style="width:32px; height:32px; padding:0; overflow:hidden; background:transparent;">
                  <img src="{(ACCOUNTS_DIR / 'assets' / 'avatars' / 'avatar-2.svg').as_uri()}" alt="Anand Kulkarni" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
                </div>
                <div>
                  <strong style="font-size:13px; color:var(--text-main);">Anand Kulkarni</strong>
                  <span class="badge-teal" style="font-size:10px; padding:1px 5px; margin-left:4px;">Verified Reader</span>
                  <span style="font-size:12px; color:var(--text-muted); margin-left:6px;">• 30 mins ago</span>
                </div>
              </div>
              <button class="ipob-report-btn">Report</button>
            </div>
            <div style="font-size:14px; line-height:1.6; color:var(--text-main);">
              Will Raj Verma be publishing an allotment probability analysis once the retail quota subscriptions cross 5x on Day 2?
            </div>
          </li>
        </ol>
      </div>
    </div>
    """
    (MOCKUPS_DIR / "accounts_comment_with_avatar.html").write_text(get_base_html("Comments with Avatars", comment_with_avatar_page), encoding="utf-8")

    print("[SUCCESS] All 7 static mockups generated in:", MOCKUPS_DIR)

def capture_screenshots():
    pages = [
        ("accounts_signup.html", "accounts_signup"),
        ("accounts_otp.html", "accounts_otp"),
        ("accounts_comments_logged_out.html", "accounts_comments_logged_out"),
        ("accounts_comments_logged_in.html", "accounts_comments_logged_in"),
        ("accounts_profile.html", "accounts_profile"),
        ("accounts_avatar_picker.html", "accounts_avatar_picker"),
        ("accounts_comment_with_avatar.html", "accounts_comment_with_avatar"),
    ]

    for html_name, prefix in pages:
        html_file = MOCKUPS_DIR / html_name
        file_url = html_file.as_uri()

        # Desktop 1366x1050
        desk_shot = SHOTS_DIR / f"{prefix}_desktop_1366.png"
        cmd_desk = [
            CHROME_EXE,
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=1",
            "--window-size=1366,1050",
            f"--screenshot={desk_shot}",
            file_url
        ]
        subprocess.run(cmd_desk, check=True)
        print(f"Captured: {desk_shot.name} ({desk_shot.stat().st_size:,} bytes)")

        # Mobile 390x844
        mob_shot = SHOTS_DIR / f"{prefix}_mobile_390.png"
        cmd_mob = [
            CHROME_EXE,
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=1",
            "--window-size=390,844",
            f"--screenshot={mob_shot}",
            file_url
        ]
        subprocess.run(cmd_mob, check=True)
        print(f"Captured: {mob_shot.name} ({mob_shot.stat().st_size:,} bytes)")

if __name__ == "__main__":
    generate_mockups()
    capture_screenshots()

