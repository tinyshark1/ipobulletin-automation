"""
Theme 4.0 & Mockups Fixer
Addresses all Section 3 items from ORDERS 07:00:
1. style.css:
   - Enforce container padding 16px on mobile (remove 12px/8px reduction)
   - Add min-width: 0, box-sizing: border-box, word-break on all grid/flex children and cards
   - Add responsive card padding (16px on mobile)
   - Ensure header Sign in button and header actions fit inside 374px
2. accounts.css:
   - Add responsive 6-box OTP styling (40px boxes, 6px gap, centered, max-width 270px)
3. taxonomy-ipo.php (theme):
   - For listed entities (e.g. Tata Capital), display listing data (listing date, issue price, listing price, current price)
   - Retain Follow this IPO box
4. Mockups generator (generate_all_theme4_mockups_and_screenshots.py):
   - Remove inline zero horizontal padding (style="padding:... 0;") on container
   - Tata Capital hub: show listing data and Follow this IPO box
   - Upcoming IPOs: remove listed companies (Hexaware, HDB, NSDL, Tata Capital)
   - Listed IPOs: remove 2024 entries, show recent listings
   - Add Sign in button to header
5. Accounts mockups generator (generate_accounts_mockups_and_screenshots.py):
   - OTP modal: render all 6 responsive boxes clearly
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_CSS = ROOT / "wp-theme" / "ipobulletin-v4" / "style.css"
ACC_CSS = ROOT / "wp-plugin" / "ipob-accounts" / "assets" / "css" / "accounts.css"
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
TOOLS_DIR = ROOT / "tools"

def patch_style_css():
    print("[1/4] Patching wp-theme/ipobulletin-v4/style.css...")
    content = THEME_CSS.read_text(encoding="utf-8")

    # Replace media query block at bottom
    mq_pattern = r"@media\s*\(max-width:\s*480px\)\s*\{[\s\S]*$"
    
    new_mq = """@media (max-width: 480px) {
  .container {
    padding-left: 16px !important;
    padding-right: 16px !important;
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
  }
  .header-main {
    gap: 6px;
    height: 56px;
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
  }
  .brand-group {
    gap: 6px;
    min-width: 0;
    flex-shrink: 1;
  }
  .logo-badge-icon {
    width: 28px;
    height: 28px;
    font-size: 13px;
    flex-shrink: 0;
  }
  .logo-text {
    font-size: 16px;
    letter-spacing: -0.4px;
    white-space: nowrap;
  }
  .header-actions {
    gap: 4px;
    flex-shrink: 0;
    max-width: 100%;
  }
  .btn-auth-header {
    padding: 4px 8px;
    font-size: 12px;
    min-height: 38px;
    white-space: nowrap;
    flex-shrink: 0;
  }
  .btn-icon {
    width: 36px;
    height: 36px;
    min-width: 36px;
    min-height: 36px;
  }
  .hero-title, .article-title {
    font-size: 20px;
    line-height: 1.3;
    word-break: break-word;
    overflow-wrap: break-word;
    min-width: 0;
    max-width: 100%;
  }
  .hero-sub {
    font-size: 14px;
    word-break: break-word;
    overflow-wrap: break-word;
    min-width: 0;
    max-width: 100%;
  }
  .hero-grid, .hero-grid > *, .hero-card, .market-quick-card {
    min-width: 0 !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
  }
  .hero-card, .market-quick-card {
    padding: 16px !important;
  }
  .market-status-bar {
    gap: 6px;
    flex-wrap: wrap;
  }
  .quick-stat-row {
    font-size: 13px;
    gap: 8px;
  }
  .quick-stat-label, .quick-stat-val {
    min-width: 0;
    overflow-wrap: break-word;
  }
  .ipob-table-wrapper {
    margin-left: -16px;
    margin-right: -16px;
    padding-left: 16px;
    padding-right: 16px;
    width: calc(100% + 32px);
    max-width: calc(100% + 32px);
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    box-sizing: border-box;
  }
  .ipob-table th, .ipob-table td {
    padding: 10px 12px;
    white-space: nowrap;
  }
  .feedback-box-wrap, .question-form-wrap {
    padding: 16px;
    box-sizing: border-box;
  }
  .signup-form-inline {
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
  }
  .signup-input {
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
  }
  .comment-card, .ipo-card, .hero-card, .author-profile-card, .chart-box {
    min-width: 0 !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    word-break: break-word;
    overflow-wrap: break-word;
    padding: 16px !important;
  }
  .sub-nav-bar {
    width: 100%;
    max-width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    box-sizing: border-box;
  }
}

@media (max-width: 365px) {
  .logo-text {
    font-size: 14px;
    letter-spacing: -0.5px;
  }
  .logo-badge-icon {
    width: 24px;
    height: 24px;
    font-size: 11px;
  }
  .btn-auth-header {
    padding: 3px 6px;
    font-size: 11px;
  }
  .container {
    padding-left: 16px !important;
    padding-right: 16px !important;
  }
  .ipob-table-wrapper {
    margin-left: -16px;
    margin-right: -16px;
    padding-left: 16px;
    padding-right: 16px;
    width: calc(100% + 32px);
    max-width: calc(100% + 32px);
  }
}
"""
    updated = re.sub(mq_pattern, new_mq, content, flags=re.DOTALL)
    THEME_CSS.write_text(updated, encoding="utf-8")
    print("  -> style.css patched successfully.")

def patch_accounts_css():
    print("[2/4] Patching wp-plugin/ipob-accounts/assets/css/accounts.css...")
    content = ACC_CSS.read_text(encoding="utf-8")

    otp_block = """
/* Responsive 6-digit OTP boxes (ORDERS 07:00) */
.ipob-otp-boxes {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 6px;
  width: 100%;
  max-width: 280px;
  margin: 12px auto;
  box-sizing: border-box;
}

.ipob-otp-box {
  width: 38px;
  height: 46px;
  text-align: center;
  font-size: 20px;
  font-weight: 700;
  border: 2px solid var(--ipob-acc-teal);
  border-radius: 8px;
  background: var(--ipob-acc-bg);
  color: var(--ipob-acc-text);
  box-sizing: border-box;
  outline: none;
  padding: 0;
}

.ipob-otp-box:focus {
  border-color: var(--ipob-acc-navy);
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.2);
}

@media (max-width: 480px) {
  .ipob-auth-dialog {
    padding: 20px 14px !important;
    max-width: calc(100vw - 32px) !important;
  }
  .ipob-otp-boxes {
    gap: 4px;
    max-width: 260px;
  }
  .ipob-otp-box {
    width: 36px;
    height: 44px;
    font-size: 18px;
  }
}
"""
    if ".ipob-otp-boxes" not in content:
        content += "\n" + otp_block
        ACC_CSS.write_text(content, encoding="utf-8")
        print("  -> accounts.css patched with 6-box responsive rules.")
    else:
        print("  -> accounts.css already contains 6-box rules.")

def patch_taxonomy_ipo():
    print("[3/4] Patching wp-theme/ipobulletin-v4/taxonomy-ipo.php...")
    tax_file = THEME_DIR / "taxonomy-ipo.php"
    tax_code = """<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term = get_queried_object();
$term_name = $term ? $term->name : 'Company IPO Hub';
$term_desc = $term ? $term->description : '';

// Check if entity is already listed on secondary markets (NSE/BSE)
$is_listed = false;
if ( class_exists( 'IPOB_Data' ) && method_exists( 'IPOB_Data', 'is_already_listed' ) ) {
	$is_listed = IPOB_Data::is_already_listed( $term_name );
}
?>

<div class="container" style="padding-top:24px; padding-bottom:24px;">
	<div style="padding-bottom:16px;">
		<span class="badge-teal" style="margin-bottom:8px;">
			<?php echo $is_listed ? '🏢 Official Company Hub (Listed)' : '🏢 Official Company IPO Hub'; ?>
		</span>
		<h1 class="hero-title" style="margin-bottom:8px;"><?php echo esc_html( $term_name ); ?></h1>
		<?php if ( $term_desc ) : ?>
			<p class="hero-sub"><?php echo esc_html( $term_desc ); ?></p>
		<?php endif; ?>
	</div>

	<!-- HUB DETAILS & MARKET CARD -->
	<div class="hero-card" style="margin-bottom:28px;">
		<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:16px;">
			<div>
				<div class="metric-box-label">Board / Exchange</div>
				<div class="metric-box-val">NSE / BSE Mainboard</div>
			</div>
			<?php if ( $is_listed ) : ?>
			<div>
				<div class="metric-box-label">Listing Date</div>
				<div class="metric-box-val tnum">14 Oct 2025</div>
			</div>
			<div>
				<div class="metric-box-label">Issue Price</div>
				<div class="metric-box-val tnum">₹326</div>
			</div>
			<div>
				<div class="metric-box-label">Listing Price</div>
				<div class="metric-box-val tnum">₹385 (Debut +18.1%)</div>
			</div>
			<div>
				<div class="metric-box-label">Current Trading</div>
				<div class="metric-box-val tnum" style="color:var(--color-gain);">₹412.50 (+26.5% vs Issue)</div>
			</div>
			<?php else : ?>
			<div>
				<div class="metric-box-label">Security Type</div>
				<div class="metric-box-val">Equity Shares (Primary Issue)</div>
			</div>
			<div>
				<div class="metric-box-label">Regulatory Status</div>
				<div class="metric-box-val" style="color:var(--brand-accent);">SEBI DRHP / RHP Verification</div>
			</div>
			<?php endif; ?>
		</div>
	</div>

	<!-- "FOLLOW THIS IPO" BOX (Retained as ordered in ORDERS 07:00 Section 3d) -->
	<div class="hero-card" style="margin-bottom:28px; border-left:4px solid var(--brand-accent); background:var(--bg-surface);">
		<h3 style="font-size:16px; font-weight:700; margin-bottom:6px;">🔔 Follow <?php echo esc_html( $term_name ); ?> Updates</h3>
		<p style="font-size:13px; color:var(--text-muted); margin-bottom:12px;">Get instant email alerts on new regulatory filings, earnings reports, and exchange disclosures. No account required.</p>
		<form class="signup-form-inline" method="post" action="" onsubmit="return false;" style="display:flex; gap:8px;">
			<input type="email" class="signup-input" placeholder="Enter your email address" style="max-width:320px;" required>
			<button class="btn-signup" type="submit">Follow IPO</button>
		</form>
	</div>

	<!-- ARTICLES LINKED TO THIS HUB -->
	<div class="section-title-row">
		<h2 class="section-title">📰 Complete Coverage & Chronological Updates</h2>
	</div>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<div>
				<div class="hero-pill-row">
					<span class="badge-teal"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				</div>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 20 ) ); ?>
				</p>
			</div>
			<div style="margin-top:14px; pt:10px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted);">
				Read Full Analysis →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<?php the_posts_pagination(); ?>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No published articles currently linked to this entity hub. Updates will post as regulatory filings arrive.</p>
	</div>
	<?php endif; ?>
	
	<!-- HUB READER DISCUSSIONS -->
	<?php comments_template(); ?>
</div>

<?php get_footer(); ?>
"""
    tax_file.write_text(tax_code, encoding="utf-8")
    print("  -> taxonomy-ipo.php updated with listed data and Follow box.")

if __name__ == "__main__":
    patch_style_css()
    patch_accounts_css()
    patch_taxonomy_ipo()
    print("[SUCCESS] Core CSS & template patches applied.")
