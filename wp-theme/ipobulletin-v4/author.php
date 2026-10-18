<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:28px 0;">
	<div class="author-profile-card">
		<div class="author-profile-img">RV</div>
		<div style="flex:1;">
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

	<div class="section-title-row">
		<h2 class="section-title">Articles by Raj Verma</h2>
	</div>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<div>
				<span class="badge-teal" style="margin-bottom:8px;"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 18 ) ); ?>
				</p>
			</div>
			<div style="margin-top:12px; font-size:13px; color:var(--brand-accent); font-weight:600;">
				Read Analysis →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<?php the_posts_pagination(); ?>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
