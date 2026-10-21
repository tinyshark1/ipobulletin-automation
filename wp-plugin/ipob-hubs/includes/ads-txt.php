<?php
/**
 * ads.txt serving & publisher management (ipob-hubs).
 *
 * Implements Google AdSense / Authorized Digital Sellers (IAB) ads.txt support.
 * Serves clean plain text at /ads.txt without theme dependencies.
 *
 * Configuration:
 *   - WordPress Admin: Settings -> Reading -> "ads.txt Content"
 *   - Customizer: Appearance -> Customize -> Site Identity -> "ads.txt content"
 *   - Option: `ipob_ads_txt_content` (with fallback to legacy theme mod `ipob_ads_txt`)
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_OPT_ADS_TXT = 'ipob_ads_txt_content';

/**
 * Retrieves the configured ads.txt content.
 * Checks option first, then falls back to legacy theme mod.
 */
function ipob_hubs_get_ads_txt_content() {
	$content = (string) get_option( IPOB_HUBS_OPT_ADS_TXT, '' );
	if ( '' === trim( $content ) ) {
		$content = (string) get_theme_mod( 'ipob_ads_txt', '' );
	}
	return trim( $content );
}

/**
 * Register rewrite rule for /ads.txt.
 */
add_action( 'init', function () {
	add_rewrite_rule( '^ads\.txt$', 'index.php?ipob_ads_txt=1', 'top' );
} );

/**
 * Register query var.
 */
add_filter( 'query_vars', function ( $vars ) {
	$vars[] = 'ipob_ads_txt';
	return $vars;
} );

/**
 * Intercept /ads.txt and serve clean text/plain content.
 */
add_action( 'template_redirect', function () {
	$path = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );

	if ( 'ads.txt' === $path || get_query_var( 'ipob_ads_txt' ) ) {
		$content = ipob_hubs_get_ads_txt_content();

		header( 'Content-Type: text/plain; charset=utf-8' );
		header( 'X-Content-Type-Options: nosniff' );

		if ( '' !== $content ) {
			// Output raw lines sanitized of dangerous characters, preserving exact publisher syntax
			echo esc_textarea( $content ) . "\n";
		} else {
			echo "# ads.txt - IPO Bulletin\n# No publisher records configured.\n";
		}
		exit;
	}
}, 0 );

/**
 * Register Setting in Settings -> Reading
 */
add_action( 'admin_init', function () {
	register_setting( 'reading', IPOB_HUBS_OPT_ADS_TXT, array(
		'type'              => 'string',
		'sanitize_callback' => 'sanitize_textarea_field',
		'default'           => '',
	) );

	add_settings_field(
		'ipob_ads_txt_field',
		'ads.txt Content',
		'ipob_hubs_render_ads_txt_field',
		'reading'
	);
} );

function ipob_hubs_render_ads_txt_field() {
	$value = ipob_hubs_get_ads_txt_content();
	?>
	<textarea name="<?php echo esc_attr( IPOB_HUBS_OPT_ADS_TXT ); ?>" id="<?php echo esc_attr( IPOB_HUBS_OPT_ADS_TXT ); ?>" rows="5" cols="60" class="large-text code" placeholder="google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0"><?php echo esc_textarea( $value ); ?></textarea>
	<p class="description">
		Paste the authorized seller line(s) provided by Google AdSense or your ad network. Served automatically at <a href="<?php echo esc_url( home_url( '/ads.txt' ) ); ?>" target="_blank"><?php echo esc_html( home_url( '/ads.txt' ) ); ?></a>.
	</p>
	<?php
}

/**
 * Support Appearance -> Customize -> Site Identity for backwards compatibility with v3.
 */
add_action( 'customize_register', function ( $wp_customize ) {
	$wp_customize->add_setting( 'ipob_ads_txt', array(
		'default'           => '',
		'sanitize_callback' => 'sanitize_textarea_field',
	) );
	$wp_customize->add_control( 'ipob_ads_txt', array(
		'label'       => __( 'ads.txt content (for AdSense)', 'ipob-hubs' ),
		'description' => __( 'Paste authorized digital seller line(s). Served automatically at /ads.txt.', 'ipob-hubs' ),
		'section'     => 'title_tagline',
		'type'        => 'textarea',
	) );
} );
