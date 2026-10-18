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
			<div>
				<div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
					<img src="<?php echo esc_url( get_template_directory_uri() . '/assets/logo-icon.webp' ); ?>" alt="IPO Bulletin" width="28" height="28" style="border-radius:4px; object-fit:contain; flex-shrink:0;">
					<strong style="font-family:var(--font-headline); font-size:18px;"><span class="footer-logo-ipo" style="color:var(--text-main);">IPO</span><span class="logo-accent">Bulletin</span></strong>
				</div>
				<p style="font-size:13px; line-height:1.6; max-width:320px; color:var(--text-muted);">
					Independent, data-driven Indian IPO intelligence, grey market analysis, and SEBI filing tracking by the IPO Bulletin research desk.
				</p>
			</div>

			<div>
				<h4 class="footer-col-title">Primary Markets</h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>">Upcoming IPOs</a></li>
					<li><a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">Open now</a></li>
					<li><a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>">GMP Updates</a></li>
					<li><a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Recently listed</a></li>
					<li><a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">Allotment status</a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title">Research &amp; Guides</h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/category/ipo-guides/' ) ); ?>">IPO Guides &amp; FAQs</a></li>
					<li><a href="<?php echo esc_url( home_url( '/category/subscription-update/' ) ); ?>">Subscription Updates</a></li>
					<li><a href="<?php echo esc_url( home_url( '/category/ipo-news-analysis/' ) ); ?>">News &amp; Analysis</a></li>
					<li><a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>">IPO Calendar</a></li>
					<li><a href="<?php echo esc_url( home_url( '/listing-performance/' ) ); ?>">Listing Performance</a></li>
				</ul>
			</div>

			<div>
				<h4 class="footer-col-title">Editorial &amp; Trust</h4>
				<ul class="footer-nav">
					<li><a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>">About us</a></li>
					<?php if ( get_page_by_path( 'editorial-policy' ) ) : ?>
					<li><a href="<?php echo esc_url( home_url( '/editorial-policy/' ) ); ?>">Editorial policy</a></li>
					<?php endif; ?>
					<li><a href="<?php echo esc_url( home_url( '/corrections-policy/' ) ); ?>">Corrections</a></li>
					<li><a href="<?php echo esc_url( home_url( '/contact-us/' ) ); ?>">Contact</a></li>
					<li><a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>">Privacy</a></li>
					<li><a href="<?php echo esc_url( home_url( '/terms-and-conditions/' ) ); ?>">Terms</a></li>
					<li><a href="<?php echo esc_url( home_url( '/disclaimer/' ) ); ?>">Disclaimer</a></li>
					<?php if ( get_page_by_path( 'comment-policy' ) ) : ?>
					<li><a href="<?php echo esc_url( home_url( '/comment-policy/' ) ); ?>">Comment policy</a></li>
					<?php endif; ?>
				</ul>
			</div>
		</div>

		<div class="footer-disclaimer-box">
			<p style="margin-bottom:8px;">
				<strong>SEBI Compliance & Risk Disclosure:</strong> IPO Bulletin is a financial publishing and data analytics service. It is not registered as an Investment Adviser (IA) or Research Analyst (RA) with the Securities and Exchange Board of India (SEBI). Nothing on this website constitutes financial advice, stock recommendation, or solicitation to invest. IPO investments carry equity market risks. Consult a certified financial advisor before making bidding decisions.
			</p>
			<p>© <?php echo gmdate( 'Y' ); ?> IPO Bulletin. All rights reserved.</p>
		</div>
	</div>
</footer>

<?php wp_footer(); ?>
</body>
</html>
