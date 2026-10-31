<?php
/**
 * Render test page with live API data
 */

define( 'ABSPATH', dirname( __DIR__ ) . '/' );
define( 'IPOB_HUBS_VERSION', '1.3.8' );
define( 'IPOB_HUBS_DIR', dirname( __DIR__ ) . '/wp-plugin/ipob-hubs/' );
define( 'IPOB_HUBS_URL', './wp-plugin/ipob-hubs/' );

function add_action( $hook, $cb, $priority = 10 ) {}
function add_filter( $hook, $cb, $priority = 10 ) {}
function add_shortcode( $tag, $cb ) {}
function shortcode_atts( $pairs, $atts, $s = '' ) {
	$out = array();
	foreach ( $pairs as $n => $d ) {
		$out[ $n ] = ( is_array( $atts ) && array_key_exists( $n, $atts ) ) ? $atts[ $n ] : $d;
	}
	return $out;
}
function wp_register_style( $h, $s, $d = array(), $v = false ) {}
function wp_enqueue_style( $h ) {}
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' ); }
function esc_url( $s ) { return filter_var( $s, FILTER_SANITIZE_URL ) ?: ''; }
function esc_html__( $s, $d = 'default' ) { return esc_html( $s ); }
function esc_attr_e( $s, $d = 'default' ) { echo esc_attr( $s ); }
function esc_html_e( $s, $d = 'default' ) { echo esc_html( $s ); }
function __( $s, $d = 'default' ) { return $s; }
function number_format_i18n( $n, $d = 0 ) { return number_format( (float) $n, $d ); }
function wp_date( $format, $ts = null, $tz = null ) {
	$dt = new DateTime( '@' . ( $ts ?? time() ) );
	if ( $tz ) {
		$dt->setTimezone( $tz );
	}
	return $dt->format( $format );
}
$transients = array();
function get_transient( $k ) { global $transients; return $transients[ $k ] ?? false; }
function set_transient( $k, $v, $t ) { global $transients; $transients[ $k ] = $v; return true; }
function is_wp_error( $t ) { return false; }
function get_term_by( $f, $v, $t ) { return false; }

// Use real curl/HTTP for wp_remote_get
function wp_remote_get( $url, $args = array() ) {
	$ch = curl_init();
	curl_setopt( $ch, CURLOPT_URL, $url );
	curl_setopt( $ch, CURLOPT_RETURNTRANSFER, true );
	curl_setopt( $ch, CURLOPT_TIMEOUT, 10 );
	curl_setopt( $ch, CURLOPT_SSL_VERIFYPEER, false );
	curl_setopt( $ch, CURLOPT_SSL_VERIFYHOST, false );
	curl_setopt( $ch, CURLOPT_USERAGENT, 'ipob-hubs/1.3.8' );
	$body = curl_exec( $ch );
	$code = curl_getinfo( $ch, CURLINFO_HTTP_CODE );
	$err  = curl_error( $ch );
	curl_close( $ch );
	if ( $err ) {
		echo "CURL Error: " . $err . "\n";
	}
	return array(
		'response' => array( 'code' => $code ),
		'body'     => $body,
	);
}
function wp_remote_retrieve_response_code( $resp ) { return $resp['response']['code'] ?? 500; }
function wp_remote_retrieve_body( $resp ) { return $resp['body'] ?? ''; }

require_once IPOB_HUBS_DIR . 'includes/api.php';
require_once IPOB_HUBS_DIR . 'includes/hub-data.php';
require_once IPOB_HUBS_DIR . 'includes/templates.php';
require_once IPOB_HUBS_DIR . 'includes/shortcodes.php';

$gmp_html = ipob_hubs_gmp_table_shortcode();
$ipo_html = ipob_hubs_ipo_list_shortcode( array( 'status' => 'upcoming' ) );

$css_content = file_get_contents( IPOB_HUBS_DIR . 'assets/shortcodes.css' );

$full_html = <<<HTML
<!DOCTYPE html>
<html lang="en">
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<title>IPO Bulletin - Live GMP & IPO List Shortcodes</title>
	<style>
		body {
			font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
			background-color: #f1f5f9;
			color: #0f172a;
			margin: 0;
			padding: 2rem 1rem;
		}
		.test-container {
			max-width: 1100px;
			margin: 0 auto;
			background: #ffffff;
			padding: 2rem;
			border-radius: 12px;
			box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
		}
		h1 {
			margin-top: 0;
			font-size: 1.75rem;
			color: #0f172a;
			border-bottom: 2px solid #e2e8f0;
			padding-bottom: 0.75rem;
		}
		h2 {
			font-size: 1.25rem;
			color: #1e293b;
			margin-top: 2rem;
			margin-bottom: 0.5rem;
		}
		.shortcode-badge {
			display: inline-block;
			background: #e2e8f0;
			color: #475569;
			font-family: monospace;
			padding: 0.2rem 0.5rem;
			border-radius: 4px;
			font-size: 0.85rem;
			margin-bottom: 0.5rem;
		}
		{$css_content}
	</style>
</head>
<body>
	<div class="test-container">
		<h1>IPO Bulletin Live Data Shortcodes</h1>
		
		<section>
			<h2>Grey Market Premium (GMP) Table</h2>
			<div class="shortcode-badge">[ipob_gmp_table]</div>
			{$gmp_html}
		</section>

		<section style="margin-top: 2.5rem;">
			<h2>Upcoming IPOs List</h2>
			<div class="shortcode-badge">[ipob_ipo_list status="upcoming"]</div>
			{$ipo_html}
		</section>
	</div>
</body>
</html>
HTML;

file_put_contents( dirname( __DIR__ ) . '/tests/test_page.html', $full_html );
echo "Test page generated successfully at tests/test_page.html\n";
