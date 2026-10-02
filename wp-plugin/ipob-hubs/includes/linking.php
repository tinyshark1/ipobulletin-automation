<?php
/**
 * Internal links between articles and hubs (1.2.0):
 *  - every post tagged with an IPO hub (ipob_ipo) ends with a "Full IPO details" link to /ipo/<company>-ipo/;
 *  - the first mention of a stock or index that has a hub (ipob_stock / ipob_index term with at least one post)
 *    links to /stock/<symbol>/ or /index/<slug>/. Only plain text is linked: never inside an existing link,
 *    heading, script, style, code, table header or caption; each hub at most once, at most
 *    IPOB_HUBS_MAX_MENTION_LINKS per post. Matching is case-sensitive on the term name (and the name without
 *    "Ltd" / "Limited"), whole words only.
 * Applied on the single-post view only (not feeds, REST or archives), so stored post content never changes.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_MAX_MENTION_LINKS = 5;
const IPOB_HUBS_MENTION_TAXES     = array( 'ipob_stock', 'ipob_index' );
const IPOB_HUBS_SKIP_TAGS         = array( 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'script', 'style', 'code', 'pre', 'th', 'figcaption', 'button', 'textarea', 'select' );

/** "Acme Smart Rings Ltd" -> array( "Acme Smart Rings Ltd", "Acme Smart Rings" ). */
function ipob_hubs_mention_names( $name ) {
	$name  = trim( wp_specialchars_decode( (string) $name, ENT_QUOTES ) );
	$names = array( $name );
	$short = trim( preg_replace( '/[\s,.]+(ltd\.?|limited)$/i', '', $name ) );
	if ( $short !== $name && strlen( $short ) >= 4 ) {
		$names[] = $short;
	}
	return array_values( array_filter( $names, function ( $n ) {
		return strlen( $n ) >= 3;
	} ) );
}

/** name => hub URL for stock and index hubs with posts (cached until terms or posts change). */
function ipob_hubs_mention_map() {
	$key = 'ipob_hubs_mentions_' . md5( wp_cache_get_last_changed( 'terms' ) . wp_cache_get_last_changed( 'posts' ) );
	$map = get_transient( $key );
	if ( is_array( $map ) ) {
		return $map;
	}
	$map = array();
	foreach ( IPOB_HUBS_MENTION_TAXES as $tax ) {
		$terms = get_terms( array( 'taxonomy' => $tax, 'hide_empty' => true, 'number' => 2000 ) );
		if ( is_wp_error( $terms ) ) {
			continue;
		}
		foreach ( $terms as $t ) {
			$url = get_term_link( $t );
			if ( is_wp_error( $url ) ) {
				continue;
			}
			foreach ( ipob_hubs_mention_names( $t->name ) as $n ) {
				if ( ! isset( $map[ $n ] ) ) {
					$map[ $n ] = $url;
				}
			}
		}
	}
	set_transient( $key, $map, DAY_IN_SECONDS );
	return $map;
}

/** Links the first plain-text mention of each name in $html. $map: name => URL. */
function ipob_hubs_link_mentions( $html, $map, $max = IPOB_HUBS_MAX_MENTION_LINKS ) {
	if ( ! $map || '' === trim( (string) $html ) || $max < 1 ) {
		return $html;
	}
	$names = array_keys( $map );
	usort( $names, function ( $a, $b ) {
		return strlen( $b ) - strlen( $a );                  // longest first: "Bank Nifty" before "Nifty"
	} );
	$done = array();                                          // URLs already linked (incl. links already in the post)
	if ( preg_match_all( '/<a\s[^>]*href=["\']([^"\']+)["\']/i', $html, $m ) ) {
		foreach ( $m[1] as $u ) {
			$done[ untrailingslashit( html_entity_decode( $u ) ) ] = true;
		}
	}
	$added = 0;
	$parts = preg_split( '/(<[^>]+>)/', $html, -1, PREG_SPLIT_DELIM_CAPTURE );
	$skip  = array();
	foreach ( $parts as $i => $part ) {
		if ( '' === $part ) {
			continue;
		}
		if ( '<' === $part[0] ) {
			if ( preg_match( '#^<(/?)([a-z0-9]+)#i', $part, $t ) ) {
				$tag = strtolower( $t[2] );
				if ( in_array( $tag, IPOB_HUBS_SKIP_TAGS, true ) && '/' !== substr( rtrim( $part, '>' ), -1 ) ) {
					if ( $t[1] ) {
						$skip[ $tag ] = max( 0, ( $skip[ $tag ] ?? 0 ) - 1 );
					} else {
						$skip[ $tag ] = ( $skip[ $tag ] ?? 0 ) + 1;
					}
				}
			}
			continue;
		}
		if ( array_sum( $skip ) > 0 || $added >= $max ) {
			continue;
		}
		foreach ( array_chunk( $names, 300 ) as $chunk ) {
			$alts = implode( '|', array_map( function ( $n ) {
				return preg_quote( esc_html( $n ), '/' );
			}, $chunk ) );
			$part = preg_replace_callback( '/(?<![\w&])(' . $alts . ')(?![\w])/u', function ( $mm ) use ( $map, &$done, &$added, $max ) {
				$url = $map[ wp_specialchars_decode( $mm[1], ENT_QUOTES ) ] ?? '';
				$k   = untrailingslashit( $url );
				if ( ! $url || isset( $done[ $k ] ) || $added >= $max ) {
					return $mm[0];
				}
				$done[ $k ] = true;
				$added++;
				return '<a class="ipob-hub-mention" href="' . esc_url( $url ) . '">' . $mm[1] . '</a>';
			}, $part );
		}
		$parts[ $i ] = $part;
	}
	return implode( '', $parts );
}

/** "Full IPO details" box for the post's IPO hub(s); '' when the post has none. */
function ipob_hubs_ipo_details_link( $post_id ) {
	$terms = get_the_terms( $post_id, 'ipob_ipo' );
	if ( ! $terms || is_wp_error( $terms ) ) {
		return '';
	}
	$out = '';
	foreach ( $terms as $t ) {
		$url = get_term_link( $t );
		if ( is_wp_error( $url ) ) {
			continue;
		}
		$out .= sprintf(
			'<p class="ipob-hub-details"><a href="%1$s">Full IPO details: %2$s</a> <span aria-hidden="true">→</span><br><small>Dates, price band, GMP, subscription and every update in one place.</small></p>',
			esc_url( $url ),
			esc_html( $t->name )
		);
	}
	return $out ? '<aside class="ipob-hub-details-box" aria-label="IPO details">' . $out . '</aside>' : '';
}

add_filter( 'the_content', function ( $content ) {
	if ( is_admin() || is_feed() || ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) {
		return $content;
	}
	$content = ipob_hubs_link_mentions( $content, ipob_hubs_mention_map() );
	return $content . ipob_hubs_ipo_details_link( get_the_ID() );
}, 20 );

add_action( 'wp_head', function () {
	if ( is_singular( 'post' ) ) {
		echo '<style id="ipob-hub-details-css">.ipob-hub-details-box{margin:28px 0 8px;padding:14px 16px;border:1px solid rgba(127,127,127,.35);border-radius:8px}.ipob-hub-details{margin:0}.ipob-hub-details+.ipob-hub-details{margin-top:10px}.ipob-hub-details a{font-weight:600}</style>' . "\n";
	}
} );
