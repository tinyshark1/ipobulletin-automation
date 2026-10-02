<?php
/**
 * Render-time JSON-LD clean-up (ipob-site-fixes 1.8.0). No post is edited or deleted.
 *
 * Older posts (~22–29 Sep 2026) still print JSON-LD with credential claims ("hasCredential":
 * EducationalOccupationalCredential "7-Source Verification Framework", "7-Source Multi-Tracker
 * Cross-Verification Protocol", …) and reviewer claims. On every front-end HTML page this filter:
 *   - parses each <script type="application/ld+json"> block,
 *   - removes every "hasCredential" and "reviewedBy" key, at any depth,
 *   - sets every "author" to the Organization "Team IPO Bulletin" (url /about-us/),
 *   - re-serialises only blocks it changed; blocks that fail to parse are left exactly as they were.
 */

defined( 'ABSPATH' ) || exit;

function ipob_sf_schema_author() {
	return array(
		'@type' => 'Organization',
		'name'  => 'Team IPO Bulletin',
		'url'   => home_url( '/about-us/' ),
	);
}

/** Recursively cleans one decoded JSON-LD value. $changed is set when anything was removed or replaced. */
function ipob_sf_schema_clean_node( $node, &$changed ) {
	if ( ! is_array( $node ) ) {
		return $node;
	}
	foreach ( array( 'hasCredential', 'reviewedBy' ) as $drop ) {
		if ( array_key_exists( $drop, $node ) ) {
			unset( $node[ $drop ] );
			$changed = true;
		}
	}
	if ( array_key_exists( 'author', $node ) ) {
		$want = ipob_sf_schema_author();
		if ( $node['author'] !== $want ) {
			$node['author'] = $want;
			$changed        = true;
		}
	}
	foreach ( $node as $k => $v ) {
		if ( is_array( $v ) ) {
			$node[ $k ] = ipob_sf_schema_clean_node( $v, $changed );
		}
	}
	return $node;
}

/** Cleans every JSON-LD block in an HTML document. Unparseable or unchanged blocks are returned byte-for-byte. */
function ipob_sf_schema_clean_html( $html ) {
	if ( ! is_string( $html ) || false === stripos( $html, 'application/ld+json' ) ) {
		return $html;
	}
	return preg_replace_callback(
		'#(<script\b[^>]*\btype\s*=\s*["\']application/ld\+json["\'][^>]*>)(.*?)(</script>)#is',
		function ( $m ) {
			$data = json_decode( trim( $m[2] ), true );
			if ( null === $data || JSON_ERROR_NONE !== json_last_error() ) {
				return $m[0];
			}
			$changed = false;
			$clean   = ipob_sf_schema_clean_node( $data, $changed );
			if ( ! $changed ) {
				return $m[0];
			}
			$json = wp_json_encode( $clean, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG );
			return false === $json ? $m[0] : $m[1] . $json . $m[3];
		},
		$html
	);
}

// Front-end HTML pages only (not admin, feeds, REST, AJAX, cron or sitemaps' XML).
add_action( 'template_redirect', function () {
	if ( is_admin() || is_feed() || wp_doing_ajax() || wp_doing_cron() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}
	ob_start( 'ipob_sf_schema_clean_html' );
}, 0 );
