<?php
/**
 * Runtime HTTP Isolation Proof for IPO Bulletin Theme 4.0.4
 */

error_reporting( E_ALL & ~E_NOTICE & ~E_WARNING );
ini_set( 'display_errors', '1' );

function log_step( $msg ) {
	echo "[" . date('H:i:s') . "] " . $msg . "\n";
	@flush();
	if ( defined( 'STDOUT' ) ) {
		@fflush( STDOUT );
	}
}

log_step( "Starting isolation test script..." );

$root = dirname( __DIR__ );
$wp_dir = $root . '/scratch/wordpress';

if ( ! file_exists( $wp_dir . '/wp-load.php' ) ) {
	log_step( "ERROR: Local WordPress not found at {$wp_dir}" );
	exit( 1 );
}

// 1. Boot WordPress
log_step( "Booting WordPress..." );
define( 'WP_USE_THEMES', false );
$_SERVER['HTTP_HOST'] = 'localhost:8088';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['SERVER_NAME'] = 'localhost';

require_once $wp_dir . '/wp-load.php';
log_step( "WordPress booted successfully." );

// Ensure Theme v4 is active
switch_theme( 'ipobulletin-v4' );
log_step( "Active theme: " . get_stylesheet() );

// Clear ALL transients and market options
function flush_all_caches_and_transients() {
	global $wpdb;
	$wpdb->query( "DELETE FROM {$wpdb->options} WHERE option_name LIKE '%transient%'" );
	$wpdb->query( "DELETE FROM {$wpdb->options} WHERE option_name LIKE 'ipob_%'" );
	wp_cache_flush();
}

// Hook pre_http_request to intercept and log EVERY single outbound call
global $captured_http_requests, $current_page_context;
$captured_http_requests = array();
$current_page_context   = 'INIT';

add_filter( 'pre_http_request', function( $pre, $args, $url ) use ( $root ) {
	global $captured_http_requests, $current_page_context;
	$host = parse_url( $url, PHP_URL_HOST );

	log_step( "HTTP INTERCEPTED: [{$current_page_context}] Host: {$host} | URL: {$url}" );

	$item = array(
		'page'   => $current_page_context,
		'url'    => $url,
		'host'   => $host,
		'method' => $args['method'] ?? 'GET',
	);
	$captured_http_requests[] = $item;

	// Mock api.ipobulletin.com so the page gets valid structure
	if ( false !== strpos( $host, 'api.ipobulletin.com' ) ) {
		if ( false !== strpos( $url, 'site-bundle' ) ) {
			$bundle_file = $root . '/data/site_bundle.json';
			$bundle_body = file_exists( $bundle_file ) ? file_get_contents( $bundle_file ) : '{"status":"ok"}';
			return array(
				'response' => array( 'code' => 200, 'message' => 'OK' ),
				'body'     => $bundle_body,
				'headers'  => array( 'Content-Type' => 'application/json' ),
				'cookies'  => array(),
			);
		}

		$mock_markets = array(
			'as_of'   => '22 Oct 2026, 14:30 IST',
			'source'  => 'Yahoo Finance via IPO Bulletin API',
			'indices' => array(
				'NIFTY 50'   => array( 'value' => 22811.30, 'change_pct' => 0.55, 'currency' => 'INR', 'source' => 'Yahoo Finance (^NSEI)' ),
				'BANK NIFTY' => array( 'value' => 49200.10, 'change_pct' => -0.21, 'currency' => 'INR', 'source' => 'Yahoo Finance (^NSEBANK)' ),
				'SENSEX'     => array( 'value' => 74800.50, 'change_pct' => 0.48, 'currency' => 'INR', 'source' => 'Yahoo Finance (^BSESN)' ),
				'INDIA VIX'  => array( 'value' => 13.80, 'change_pct' => -1.45, 'currency' => 'pts', 'source' => 'Yahoo Finance (^INDIAVIX)' ),
				'GOLD'       => array( 'value' => 4129.20, 'change_pct' => null, 'currency' => 'USD/oz', 'source' => 'Yahoo Finance (GC=F)' ),
				'BRENT CRUDE'=> array( 'value' => 110.64, 'change_pct' => 1.67, 'currency' => 'USD/bbl', 'source' => 'Yahoo Finance (BZ=F)' ),
				'USDINR'     => array( 'value' => 94.45, 'change_pct' => null, 'currency' => 'INR', 'source' => 'Yahoo Finance (INR=X)' ),
			),
		);
		return array(
			'response' => array( 'code' => 200, 'message' => 'OK' ),
			'body'     => json_encode( $mock_markets ),
			'headers'  => array( 'Content-Type' => 'application/json' ),
			'cookies'  => array(),
		);
	}

	// For any other host (including Yahoo), return error immediately
	return array(
		'response' => array( 'code' => 503, 'message' => 'Blocked in test' ),
		'body'     => '{}',
		'headers'  => array(),
		'cookies'  => array(),
	);
}, 10, 3 );

echo "\n========================================================================\n";
echo "RUNTIME HTTP ISOLATION AUDIT — THEME 4.0.4\n";
echo "Testing: Home, Article, Category, and Hub with EMPTY CACHES\n";
echo "========================================================================\n\n";

$pages_to_test = array(
	'home'     => 'Home Page (front-page.php)',
	'article'  => 'Article Page (single.php)',
	'category' => 'Category Page (archive.php)',
	'hub'      => 'Hub Page (taxonomy-ipob_ipo.php)',
);

$page_results = array();

foreach ( $pages_to_test as $key => $label ) {
	log_step( "Flushing caches and starting render of {$label}..." );
	flush_all_caches_and_transients();
	$current_page_context = $label;

	$req_before = count( $captured_http_requests );
	ob_start();

	if ( 'home' === $key ) {
		global $wp_query;
		$wp_query = new WP_Query();
		$wp_query->is_home = true;
		$wp_query->is_front_page = true;
		include get_template_directory() . '/front-page.php';
	} elseif ( 'article' === $key ) {
		$posts = get_posts( array( 'numberposts' => 1, 'post_status' => 'publish' ) );
		if ( empty( $posts ) ) {
			$pid = wp_insert_post( array(
				'post_title'   => 'Test Runtime Article',
				'post_content' => '<p>Article body for testing runtime calls.</p>',
				'post_status'  => 'publish',
				'post_name'    => 'test-runtime-article',
			) );
			$target_post = get_post( $pid );
		} else {
			$target_post = $posts[0];
		}
		global $post, $wp_query;
		$post = $target_post;
		setup_postdata( $post );
		$wp_query = new WP_Query( array( 'p' => $target_post->ID ) );
		$wp_query->is_single = true;
		$wp_query->is_singular = true;
		$wp_query->queried_object = $target_post;
		$wp_query->queried_object_id = $target_post->ID;
		include get_template_directory() . '/single.php';
		wp_reset_postdata();
	} elseif ( 'category' === $key ) {
		$cats = get_categories( array( 'hide_empty' => false, 'number' => 1 ) );
		if ( empty( $cats ) ) {
			$cid = wp_create_category( 'IPO News & Analysis' );
			$cat = get_category( $cid );
		} else {
			$cat = $cats[0];
		}
		global $wp_query;
		$wp_query = new WP_Query( array( 'cat' => $cat->term_id, 'posts_per_page' => 10 ) );
		$wp_query->is_category = true;
		$wp_query->is_archive = true;
		$wp_query->queried_object = $cat;
		$wp_query->queried_object_id = $cat->term_id;
		include get_template_directory() . '/archive.php';
	} elseif ( 'hub' === $key ) {
		if ( ! taxonomy_exists( 'ipob_ipo' ) ) {
			register_taxonomy( 'ipob_ipo', 'post', array( 'public' => true, 'label' => 'IPOs' ) );
		}
		$terms = get_terms( array( 'taxonomy' => 'ipob_ipo', 'hide_empty' => false, 'number' => 1 ) );
		if ( empty( $terms ) || is_wp_error( $terms ) ) {
			$tid = wp_insert_term( 'Acme Smart Rings IPO', 'ipob_ipo', array( 'slug' => 'acme-smart-rings-ipo' ) );
			$term = get_term( $tid['term_id'], 'ipob_ipo' );
		} else {
			$term = $terms[0];
		}
		global $wp_query;
		$wp_query = new WP_Query( array( 'tax_query' => array( array( 'taxonomy' => 'ipob_ipo', 'field' => 'term_id', 'terms' => $term->term_id ) ) ) );
		$wp_query->is_tax = true;
		$wp_query->is_archive = true;
		$wp_query->queried_object = $term;
		$wp_query->queried_object_id = $term->term_id;
		include get_template_directory() . '/taxonomy-ipob_ipo.php';
	}

	$rendered_html = ob_get_clean();
	$req_after = count( $captured_http_requests );
	$page_requests = array_slice( $captured_http_requests, $req_before );
	log_step( "Finished render of {$label}. Rendered " . strlen( $rendered_html ) . " bytes. Requests made: " . count( $page_requests ) );

	$page_results[ $key ] = array(
		'label'        => $label,
		'html_len'     => strlen( $rendered_html ),
		'requests'     => $page_requests,
	);
}

// 5. Evaluate and Print Audit Findings
$all_passed = true;
$summary_table = array();

echo "\n------------------------------------------------------------------------\n";
echo "AUDIT RESULTS BREAKDOWN\n";
echo "------------------------------------------------------------------------\n";

foreach ( $page_results as $key => $res ) {
	$hosts = array();
	$yahoo_calls = 0;
	$disallowed_hosts = array();

	foreach ( $res['requests'] as $r ) {
		$hosts[] = $r['host'];
		if ( false !== strpos( $r['host'], 'yahoo.com' ) ) {
			$yahoo_calls++;
		}
		if ( 'api.ipobulletin.com' !== $r['host'] ) {
			$disallowed_hosts[] = $r['host'];
		}
	}

	$hosts_unique = array_unique( $hosts );
	$is_clean = ( 0 === $yahoo_calls && empty( $disallowed_hosts ) );

	if ( ! $is_clean ) {
		$all_passed = false;
	}

	echo "PAGE: " . $res['label'] . "\n";
	echo "  - Rendered HTML Length: " . number_format( $res['html_len'] ) . " bytes\n";
	echo "  - Total Outbound HTTP Calls: " . count( $res['requests'] ) . "\n";
	if ( empty( $res['requests'] ) ) {
		echo "  - Outbound Hosts: [None - Purely Static/DB Render]\n";
	} else {
		echo "  - Outbound Hosts: " . implode( ', ', $hosts_unique ) . "\n";
		foreach ( $res['requests'] as $idx => $r ) {
			echo "    " . ( $idx + 1 ) . ") Host: " . $r['host'] . " | URL: " . $r['url'] . "\n";
		}
	}
	echo "  - Yahoo Finance Calls: " . $yahoo_calls . "\n";
	echo "  - Allowed Hosts Only (api.ipobulletin.com): " . ( empty( $disallowed_hosts ) ? "YES (PASS)" : "NO (FAIL: " . implode( ', ', $disallowed_hosts ) . ")" ) . "\n";
	echo "  - Verdict: " . ( $is_clean ? "PASS" : "FAIL" ) . "\n\n";

	$summary_table[] = array(
		'page'             => $res['label'],
		'html_bytes'       => $res['html_len'],
		'total_calls'      => count( $res['requests'] ),
		'unique_hosts'     => empty( $hosts_unique ) ? 'None' : implode( ', ', $hosts_unique ),
		'yahoo_calls'      => $yahoo_calls,
		'only_ipob_api'    => empty( $disallowed_hosts ) ? 'YES' : 'NO',
		'verdict'          => $is_clean ? 'PASS' : 'FAIL',
	);
}

// 6. Write JSON Results to Disk
$report_json = array(
	'timestamp'     => date( 'c' ),
	'all_passed'    => $all_passed,
	'summary_table' => $summary_table,
	'raw_requests'  => $captured_http_requests,
);

file_put_contents( $root . '/data/runtime_http_isolation_audit.json', json_encode( $report_json, JSON_PRETTY_PRINT ) );

if ( $all_passed ) {
	echo "========================================================================\n";
	echo "FINAL VERDICT: 100% PASS — ZERO YAHOO CALLS ON ALL 4 VISITOR SURFACES.\n";
	echo "The only outbound host observed is api.ipobulletin.com.\n";
	echo "========================================================================\n";
	exit( 0 );
} else {
	echo "========================================================================\n";
	echo "FINAL VERDICT: FAIL — DISALLOWED OUTBOUND CALLS DETECTED.\n";
	echo "========================================================================\n";
	exit( 1 );
}
