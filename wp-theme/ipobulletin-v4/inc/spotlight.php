<?php
/**
 * IPO Spotlight — a featured video slot on the home page (e.g. "IPO of the
 * Week" explainer, a listing-day reaction clip, a founder interview). You
 * set the YouTube link once in Customizer > IPO Spotlight; it embeds
 * responsively with no extra plugin. This is the kind of "stop and look"
 * module that makes a data site feel alive rather than just a table —
 * something for a visitor to watch even if they didn't come for a specific
 * IPO.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_spotlight_customizer( $wp_customize ) {
	$wp_customize->add_section( 'ipob_spotlight', array(
		'title'    => __( 'IPO Spotlight video', 'ipo-bulletin' ),
		'priority' => 35,
	) );
	$wp_customize->add_setting( 'ipob_spotlight_youtube_url', array( 'default' => '', 'sanitize_callback' => 'esc_url_raw' ) );
	$wp_customize->add_control( 'ipob_spotlight_youtube_url', array(
		'label'       => __( 'YouTube video URL', 'ipo-bulletin' ),
		'description' => __( 'e.g. IPO of the Week, a listing-day recap, a founder interview. Leave blank to hide this section.', 'ipo-bulletin' ),
		'section'     => 'ipob_spotlight',
		'type'        => 'url',
	) );
	$wp_customize->add_setting( 'ipob_spotlight_title', array( 'default' => 'IPO Spotlight', 'sanitize_callback' => 'sanitize_text_field' ) );
	$wp_customize->add_control( 'ipob_spotlight_title', array(
		'label'   => __( 'Section title', 'ipo-bulletin' ),
		'section' => 'ipob_spotlight',
		'type'    => 'text',
	) );
	$wp_customize->add_setting( 'ipob_spotlight_caption', array( 'default' => '', 'sanitize_callback' => 'sanitize_text_field' ) );
	$wp_customize->add_control( 'ipob_spotlight_caption', array(
		'label'   => __( 'One-line caption under the video', 'ipo-bulletin' ),
		'section' => 'ipob_spotlight',
		'type'    => 'text',
	) );
}
add_action( 'customize_register', 'ipob_spotlight_customizer' );

function ipob_get_youtube_embed_url( $url ) {
	if ( preg_match( '~(?:youtu\.be/|youtube\.com/(?:watch\?v=|embed/|shorts/))([A-Za-z0-9_-]{11})~', $url, $m ) ) {
		return 'https://www.youtube.com/embed/' . $m[1];
	}
	return '';
}

/** Render the Spotlight video section — used on front-page.php */
function ipob_render_spotlight() {
	$url = get_theme_mod( 'ipob_spotlight_youtube_url', '' );
	if ( ! $url ) return;
	$embed = ipob_get_youtube_embed_url( $url );
	if ( ! $embed ) return;

	$title   = get_theme_mod( 'ipob_spotlight_title', 'IPO Spotlight' );
	$caption = get_theme_mod( 'ipob_spotlight_caption', '' );
	?>
	<section class="spotlight">
		<div class="section-head">
			<h2><?php echo esc_html( $title ); ?></h2>
		</div>
		<div class="spotlight-embed">
			<iframe src="<?php echo esc_url( $embed ); ?>" title="<?php echo esc_attr( $title ); ?>" loading="lazy" allowfullscreen></iframe>
		</div>
		<?php if ( $caption ) : ?>
			<p class="pulse-note"><?php echo esc_html( $caption ); ?></p>
		<?php endif; ?>
	</section>
	<?php
}
