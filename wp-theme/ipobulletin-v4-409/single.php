<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$comment_mode = get_theme_mod( 'ipob_comment_system', 'option_b' );
?>

<div class="container">
	<div class="article-container">
		<?php while ( have_posts() ) : the_post(); ?>
		<article id="post-<?php the_ID(); ?>" <?php post_class(); ?>>
			<header class="article-header">
				<?php
				$cats = get_the_category();
				$valid_cat = null;
				if ( ! empty( $cats ) ) {
					foreach ( $cats as $c ) {
						if ( 'uncategorized' !== strtolower( $c->slug ) && 'uncategorized' !== strtolower( $c->name ) ) {
							$valid_cat = $c->name;
							break;
						}
					}
				}
				?>
				<?php if ( ! empty( $valid_cat ) ) : ?>
					<span class="article-category-pill"><?php echo esc_html( $valid_cat ); ?></span>
				<?php endif; ?>
				<h1 class="article-title"><?php the_title(); ?></h1>
			<?php echo ipob_hub_chip_html(); ?>
				
				<div class="article-byline-row">
					<div class="author-avatar">IB</div>
					<div class="author-info">
						<div>By <a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>" style="color:var(--text-main); font-weight:700;">Team IPO Bulletin</a></div>
						<div style="font-size:12px; color:var(--text-muted);">
							Published on <?php echo esc_html( get_the_date( 'j F Y' ) ); ?>
							<?php
							$data_as_of = get_post_meta( get_the_ID(), '_ipob_data_as_of', true );
							$data_is_bundle = false;
							if ( empty( $data_as_of ) && get_post_meta( get_the_ID(), '_ipob_living_article', true ) ) {
								$bundle = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_site_bundle() : array();
								if ( ! empty( $bundle['generated_at'] ) ) {
									$data_as_of = ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $bundle['generated_at'], 'j M Y, H:i' ) : date( 'j M Y, H:i', strtotime( $bundle['generated_at'] ) ) ) . ' IST';
									$data_is_bundle = true;
								}
							}
							if ( ! empty( $data_as_of ) ) : ?>
								• <?php echo $data_is_bundle ? 'IPO data updated ' . esc_html( $data_as_of ) : 'IPO figures from NSE/BSE data · as of ' . esc_html( $data_as_of ); ?>
							<?php endif; ?>
						</div>
					</div>
				</div>

				<div class="article-top-disclosure" style="font-size:13px; color:var(--text-main); margin-top:14px; padding:10px 14px; background:var(--bg-card); border:1px solid var(--border-color); border-left:4px solid var(--brand-accent); border-radius:var(--radius-sm); line-height:1.5;">
					<strong>Editorial Note:</strong> Independent primary market intelligence. Not SEBI-registered investment advice. Verify all figures with the offer document (RHP) before bidding.
				</div>

				<?php
				$featured_html = function_exists( 'ipob_get_safe_post_thumbnail_html' )
					? ipob_get_safe_post_thumbnail_html( get_the_ID(), 'large', 'article-featured-image' )
					: ( has_post_thumbnail() ? get_the_post_thumbnail( get_the_ID(), 'large', array( 'class' => 'article-featured-image', 'loading' => 'eager', 'alt' => esc_attr( get_the_title() ) ) ) : '' );
				?>
				<?php if ( ! empty( $featured_html ) ) : ?>
				<div class="article-featured-image-wrap" style="margin:20px 0 24px; border-radius:var(--radius-md); overflow:hidden; aspect-ratio:16/9; background:var(--bg-card); border:1px solid var(--border-color);">
					<?php echo $featured_html; ?>
				</div>
				<?php endif; ?>
			</header>

			<!-- AUDIO PLAYER SLOT (SHOWN ONLY WHEN AUDIO FILE EXISTS) -->
			<?php
			$audio_url = get_post_meta( get_the_ID(), '_ipob_audio_file', true );
			$audio_duration = get_post_meta( get_the_ID(), '_ipob_audio_duration', true );
			if ( ! empty( $audio_url ) ) :
			?>
			<div id="ipob-audio-player" class="ipob-audio-player-container">
				<div class="ipob-audio-card" style="display:flex; align-items:center; gap:14px; background:var(--bg-surface); border:1px solid var(--border-color); border-radius:var(--radius-md); padding:12px 16px; margin:20px 0; box-shadow:var(--shadow-subtle);">
					<button type="button" class="ipob-audio-play-btn" style="width:40px; height:40px; border-radius:50%; background:var(--brand-accent); color:#fff; border:none; display:flex; align-items:center; justify-content:center; cursor:pointer; flex-shrink:0; font-size:16px;" aria-label="Listen to AI-narrated summary" data-audio-src="<?php echo esc_url( $audio_url ); ?>">▶</button>
					<div style="flex:1; min-width:0;">
						<div style="font-size:12px; font-weight:700; color:var(--brand-accent); text-transform:uppercase; letter-spacing:0.5px; margin-bottom:2px;">🎙️ AI-narrated summary</div>
						<div style="font-size:13px; color:var(--text-muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">Audio overview generated with AI narration</div>
					</div>
					<?php if ( ! empty( $audio_duration ) ) : ?>
						<div style="font-size:12px; color:var(--text-muted); font-weight:600; flex-shrink:0;" class="tnum"><?php echo esc_html( $audio_duration ); ?></div>
					<?php endif; ?>
				</div>
			</div>
			<?php endif; ?>

			<!-- ARTICLE BODY -->
			<div class="article-body">
				<?php the_content(); ?>
			</div>

			<!-- SEBI STATUTORY COMPLIANCE & RISK NOTICE -->
			<div class="article-sebi-notice" style="margin:28px 0; padding:14px 18px; background:var(--bg-card); border:1px solid var(--border-color); border-radius:var(--radius-sm); font-size:12px; line-height:1.6; color:var(--text-muted);">
				<strong>SEBI Regulatory Compliance &amp; Risk Disclosure:</strong> IPO Bulletin is a financial publishing and data analysis portal. It is not registered as an Investment Adviser (IA) or Research Analyst (RA) with SEBI. Content published here is solely for educational and research purposes. Grey Market Premium (GMP) data is unofficial and informal. Equity investments in initial public offerings carry risk of capital loss. Always consult a certified financial advisor.
			</div>

			<!-- OPTION B FEEDBACK & QUESTION WIDGET (OPEN TO ALL READERS) -->
			<div class="feedback-box-wrap" id="article-feedback-widget" data-post-id="<?php the_ID(); ?>">
				<div class="feedback-title">Was this article helpful to your analysis?</div>
				<div class="feedback-button-row">
					<button class="btn-feedback" id="feedback-yes-btn">
						👍 Yes, helpful
					</button>
					<button class="btn-feedback" id="feedback-no-btn">
						👎 Needs improvement
					</button>
					<span id="feedback-status-msg" style="font-size:13px; color:var(--brand-accent); font-weight:600; display:none;"></span>
				</div>

				<div class="question-form-wrap">
					<div style="font-weight:700; font-size:14px; margin-bottom:8px;">Have a question about this IPO or company?</div>
					<input type="email" id="question-email" class="question-input" placeholder="Your email (optional, for direct reply)">
					<div style="font-size:11px; color:var(--text-muted); margin-top:-4px; margin-bottom:8px;">We use your email only to reply. See <a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>" style="color:inherit; text-decoration:underline;">Privacy Policy</a>.</div>
					<textarea id="question-text" class="question-input" rows="2" maxlength="1000" placeholder="Ask a question about this IPO or filing..."></textarea>
					<button type="button" class="btn-submit-question" id="submit-question-btn">Send Question to Editorial Desk</button>
					<span id="question-status-msg" style="margin-left:12px; font-size:13px; color:var(--brand-accent); font-weight:600; display:none;"></span>
				</div>
			</div>

			<!-- MODERATED READER DISCUSSIONS (LOGGED-IN ONLY) -->
			<?php comments_template(); ?>

		</article>
		<?php endwhile; ?>
	</div>
</div>

<?php
// Article JSON-LD structured data (D3)
if ( function_exists( 'ipob_article_schema' ) ) {
    echo ipob_article_schema( get_the_ID() );
} else {
    $post_id = get_the_ID();
    $url = get_permalink( $post_id );
    $img_id = get_post_thumbnail_id( $post_id );
    $img_url = $img_id ? wp_get_attachment_image_url( $img_id, 'large' ) : '';
    $author = 'Team IPO Bulletin';
    $wc = str_word_count( strip_tags( get_the_content( '', '', $post_id ) ) );
    $schema = array(
        '@context' => 'https://schema.org',
        '@type' => 'Article',
        'headline' => get_the_title( $post_id ),
        'datePublished' => get_the_date( 'c', $post_id ),
        'dateModified' => get_the_modified_date( 'c', false, $post_id ),
        'author' => array( '@type' => 'Organization', 'name' => $author ),
        'publisher' => array( '@type' => 'Organization', 'name' => 'IPO Bulletin', 'logo' => array( '@type' => 'ImageObject', 'url' => esc_url( home_url( '/favicon-120.png' ) ) ) ),
        'image' => $img_url ? array( $img_url ) : null,
        'description' => function_exists( 'wp_trim_words' ) ? wp_trim_words( get_the_content( '', '', $post_id ), 30 ) : '',
        'wordCount' => $wc,
        'timeRequired' => 'PT' . ceil( $wc / 200 ) . 'M',
    );
    echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
}
?>
<?php get_footer(); ?>
