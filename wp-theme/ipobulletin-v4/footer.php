<?php if ( ! defined( 'ABSPATH' ) ) exit; ?>

<!-- MORNING BRIEF NEWSLETTER CALLOUT -->
<div class="container">
	<div class="morning-brief-banner">
		<h3 class="morning-brief-title">The Morning Brief: Free Dalal Street Intelligence</h3>
		<p class="morning-brief-sub">Get every day's primary market filings, grey market shifts, and allotment links delivered straight to your inbox at 8:00 AM IST.</p>
		<form class="signup-form-inline" action="<?php echo esc_url( home_url( '/' ) ); ?>" method="get">
			<input type="email" name="brief_email" class="signup-input" placeholder="Enter your email address" required>
			<button type="submit" class="btn-signup">Subscribe Free</button>
		</form>
	</div>
</div>

<footer class="site-footer">
	<div class="container">
		<div class="footer-grid">
			<div class="footer-brand-col">
				<div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
					<img src="<?php echo esc_url( get_template_directory_uri() . '/assets/logo-icon.webp' ); ?>" alt="IPO Bulletin" width="28" height="28" style="border-radius:4px; object-fit:contain; flex-shrink:0;">
					<strong style="font-family:var(--font-headline); font-size:18px;"><span class="footer-logo-ipo">IPO</span><span class="logo-accent">Bulletin</span></strong>
				</div>
				<p style="font-size:13px; line-height:1.6; max-width:280px; color:var(--text-muted); margin-bottom:12px;">
					Independent, data-driven Indian IPO intelligence, grey market analysis, and SEBI filing tracking by the IPO Bulletin research desk.
				</p>
				<div class="footer-brand-meta" style="font-size:11px; color:#94A3B8;">
					<span>Fast &middot; Verified &middot; Institutional Plain English</span>
				</div>
			</div>

			<div>
				<h4 class="footer-col-title"><?php esc_html_e( 'Primary Markets', 'ipobulletin' ); ?></h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>"><?php esc_html_e( 'Upcoming IPOs', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>"><?php esc_html_e( 'Open now', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>"><?php esc_html_e( 'GMP Updates', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>"><?php esc_html_e( 'Recently listed', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>"><?php esc_html_e( 'Allotment status', 'ipobulletin' ); ?></a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title"><?php esc_html_e( 'Research &amp; Data', 'ipobulletin' ); ?></h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/category/ipo-guides/' ) ); ?>"><?php esc_html_e( 'IPO Guides &amp; FAQs', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/category/subscription-update/' ) ); ?>"><?php esc_html_e( 'Subscription Updates', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/category/ipo-news-analysis/' ) ); ?>"><?php esc_html_e( 'News &amp; Analysis', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>"><?php esc_html_e( 'IPO Calendar', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/listing-performance/' ) ); ?>"><?php esc_html_e( 'Listing Performance', 'ipobulletin' ); ?></a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title"><?php esc_html_e( 'Editorial &amp; Trust', 'ipobulletin' ); ?></h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>"><?php esc_html_e( 'About us', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/editorial-policy/' ) ); ?>"><?php esc_html_e( 'Editorial policy', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/corrections-policy/' ) ); ?>"><?php esc_html_e( 'Corrections policy', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/comment-policy/' ) ); ?>"><?php esc_html_e( 'Reader guidelines', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/contact-us/' ) ); ?>"><?php esc_html_e( 'Contact desk', 'ipobulletin' ); ?></a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title"><?php esc_html_e( 'Legal &amp; Compliance', 'ipobulletin' ); ?></h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>"><?php esc_html_e( 'Privacy policy', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/terms-and-conditions/' ) ); ?>"><?php esc_html_e( 'Terms &amp; conditions', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/disclaimer/' ) ); ?>"><?php esc_html_e( 'SEBI Disclaimer', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/risk-disclosure/' ) ); ?>"><?php esc_html_e( 'Risk disclosure', 'ipobulletin' ); ?></a></li>
					<li><a href="<?php echo esc_url( home_url( '/refund-and-cancellation-policy/' ) ); ?>"><?php esc_html_e( 'Refund policy', 'ipobulletin' ); ?></a></li>
				</ul>
			</div>
		</div>

		<div class="footer-disclaimer-box">
			<p style="margin-bottom:8px;">
				<strong>SEBI Compliance &amp; Risk Disclosure:</strong> IPO Bulletin is a financial publishing and data analytics service. It is not registered as an Investment Adviser (IA) or Research Analyst (RA) with the Securities and Exchange Board of India (SEBI). Nothing on this website constitutes financial advice, stock recommendation, or solicitation to invest. IPO investments carry equity market risks. Consult a certified financial advisor before making bidding decisions.
			</p>
			<p>© <?php echo gmdate( 'Y' ); ?> IPO Bulletin. All rights reserved.</p>
		</div>
	</div>
</footer>

<?php wp_footer(); ?>
</body>
</html>
