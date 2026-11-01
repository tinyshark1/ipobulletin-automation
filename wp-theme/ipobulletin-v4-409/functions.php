<?php
/**
 * IPO Bulletin v4 (Theme 4.0 Style 2: Modern Fintech)
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** ---------- Load feature modules ---------- */
require_once get_template_directory() . '/inc/class-ipo-data.php';
require_once get_template_directory() . '/inc/admin-settings.php';
require_once get_template_directory() . '/inc/market-pulse.php';
require_once get_template_directory() . '/inc/ipo-watch.php';
require_once get_template_directory() . '/inc/live-prices.php';
require_once get_template_directory() . '/inc/spotlight.php';
require_once get_template_directory() . '/inc/market-status.php';
require_once get_template_directory() . '/inc/live-indices.php';
require_once get_template_directory() . '/inc/market-movers.php';
require_once get_template_directory() . '/inc/ipo-performance.php';
require_once get_template_directory() . '/inc/ipo-core.php';
require_once get_template_directory() . '/inc/crypto.php';
require_once get_template_directory() . '/inc/ticker-news.php';
require_once get_template_directory() . '/inc/stock-action.php';
require_once get_template_directory() . '/inc/cron-refresh.php';
// Standalone analytics disabled: Google Site Kit manages primary GA4 (GT-T5JNTPMZ) to prevent double counting.

/** ---------- Theme setup ---------- */
function ipob_v4_setup() {
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'html5', array( 'search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script' ) );
	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'responsive-embeds' );

	register_nav_menus( array(
		'primary' => __( 'Primary Menu', 'ipobulletin' ),
		'footer'  => __( 'Footer Menu', 'ipobulletin' ),
	) );
}
add_action( 'after_setup_theme', 'ipob_v4_setup' );

/** ---------- Enqueue Assets ---------- */
function ipob_v4_assets() {
	// Google Fonts with display=swap (Core Web Vitals requirement)
	wp_enqueue_style(
		'ipob-v4-fonts',
		'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap',
		array(),
		null
	);

	$style_path = get_stylesheet_directory() . '/style.css';
	$style_ver  = file_exists( $style_path ) ? filemtime( $style_path ) : '4.0.0';
	wp_enqueue_style( 'ipob-v4-style', get_stylesheet_uri(), array(), $style_ver );

	$script_path = get_template_directory() . '/assets/js/main.js';
	$script_ver  = file_exists( $script_path ) ? filemtime( $script_path ) : '4.0.0';
	wp_enqueue_script( 'ipob-v4-main', get_template_directory_uri() . '/assets/js/main.js', array(), $script_ver, true );

	// Localize AJAX parameters for feedback widget
	wp_localize_script( 'ipob-v4-main', 'ipobSettings', array(
		'ajaxUrl' => admin_url( 'admin-ajax.php' ),
		'nonce'   => wp_create_nonce( 'ipob_feedback_nonce' ),
	) );
}
add_action( 'wp_enqueue_scripts', 'ipob_v4_assets' );

/** ---------- Chart.js Lazy Loader (Only on demand) ---------- */
function ipob_v4_enqueue_chart_js() {
	if ( is_front_page() || is_singular( 'post' ) || is_page( array( 'listing-performance', 'market-data' ) ) ) {
		// Enqueue chart.js dynamically via script tag with defer
		wp_enqueue_script(
			'chartjs-lazy',
			'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js',
			array(),
			'4.4.1',
			array( 'strategy' => 'defer', 'in_footer' => true )
		);
	}
}
add_action( 'wp_enqueue_scripts', 'ipob_v4_enqueue_chart_js' );

/** ---------- SEO Clean Head Tags: Defer to AIOSEO ---------- */
// Theme does not output its own meta description or canonical if AIOSEO or Rank Math is active.
add_filter( 'document_title_separator', function () { return '|'; } );

/** ---------- AJAX Handlers for Option B Feedback ---------- */
add_action( 'wp_ajax_ipob_article_feedback', 'ipob_handle_article_feedback' );
add_action( 'wp_ajax_nopriv_ipob_article_feedback', 'ipob_handle_article_feedback' );

function ipob_handle_article_feedback() {
	check_ajax_referer( 'ipob_feedback_nonce', 'nonce' );
	$post_id = intval( $_POST['post_id'] ?? 0 );
	$vote    = sanitize_text_field( $_POST['vote'] ?? '' );

	if ( $post_id <= 0 || ! in_array( $vote, array( 'yes', 'no' ), true ) || 'publish' !== get_post_status( $post_id ) ) {
		wp_send_json_error( array( 'message' => 'Invalid feedback submission.' ) );
	}

	$ip       = sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ?? '' ) );
	$ip_hash  = substr( md5( $ip ), 0, 16 );
	$vote_key = 'ipob_vote_' . $post_id . '_' . $ip_hash;

	if ( get_transient( $vote_key ) ) {
		wp_send_json_error( array( 'message' => 'You have already voted on this article today.' ) );
	}

	$meta_key = ( 'yes' === $vote ) ? '_ipob_helpful_yes' : '_ipob_helpful_no';
	$current  = intval( get_post_meta( $post_id, $meta_key, true ) );
	update_post_meta( $post_id, $meta_key, $current + 1 );
	set_transient( $vote_key, 1, DAY_IN_SECONDS );

	wp_send_json_success( array( 'message' => 'Thank you for your feedback!' ) );
}

add_action( 'wp_ajax_ipob_ask_question', 'ipob_handle_ask_question' );
add_action( 'wp_ajax_nopriv_ipob_ask_question', 'ipob_handle_ask_question' );

function ipob_handle_ask_question() {
	check_ajax_referer( 'ipob_feedback_nonce', 'nonce' );
	$post_id  = intval( $_POST['post_id'] ?? 0 );
	$email    = sanitize_email( $_POST['email'] ?? '' );
	$question = sanitize_textarea_field( $_POST['question'] ?? '' );

	if ( $post_id <= 0 || empty( $question ) || 'publish' !== get_post_status( $post_id ) ) {
		wp_send_json_error( array( 'message' => 'Please provide a valid question for a published article.' ) );
	}

	// Rate limit: 3 per IP-hash per hour (REMOTE_ADDR only, no XFF)
	$ip       = sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ?? '' ) );
	$ip_hash  = md5( $ip );
	$rate_key = 'ipob_q_limit_' . substr( $ip_hash, 0, 20 );

	$count = (int) get_transient( $rate_key );
	if ( $count >= 3 ) {
		wp_send_json_error( array( 'message' => 'Too many submissions. Please try again later.' ) );
	}

	// Cap at 1,000 characters
	if ( mb_strlen( $question ) > 1000 ) {
		$question = mb_substr( $question, 0, 1000 );
	}

	// Save as WP comment with comment_approved = 0 and comment_type = 'ipob_question'
	$current_user_id = get_current_user_id();
	$comment_data    = array(
		'comment_post_ID'      => $post_id,
		'comment_content'      => $question,
		'comment_type'         => 'ipob_question',
		'comment_author'       => ! empty( $email ) ? substr( $email, 0, strpos( $email, '@' ) ) : 'Reader',
		'comment_author_email' => $email,
		'comment_author_IP'    => $ip,
		'comment_approved'     => 0,
		'comment_agent'        => sanitize_text_field( wp_unslash( $_SERVER['HTTP_USER_AGENT'] ?? '' ) ),
		'comment_date'         => current_time( 'mysql' ),
		'comment_date_gmt'     => current_time( 'mysql', 1 ),
		'user_id'              => $current_user_id,
	);

	$comment_id = wp_insert_comment( $comment_data );
	if ( ! $comment_id ) {
		wp_send_json_error( array( 'message' => 'Failed to save question. Please try again.' ) );
	}

	set_transient( $rate_key, $count + 1, HOUR_IN_SECONDS );

	wp_send_json_success( array( 'message' => 'Thanks — we read every question; answers may appear in a future update.' ) );
}

// Ensure ipob_question comment types never appear in standard public comment lists
add_filter( 'comments_template_query_args', 'ipob_filter_comments_exclude_questions' );
function ipob_filter_comments_exclude_questions( $args ) {
	$not_in = isset( $args['type__not_in'] ) ? (array) $args['type__not_in'] : array();
	$args['type__not_in'] = array_unique( array_merge( $not_in, array( 'ipob_question' ) ) );
	return $args;
}

// Hook user deletion to purge any ipob_question comments for that user
add_action( 'deleted_user', 'ipob_purge_user_questions_on_delete' );
function ipob_purge_user_questions_on_delete( $user_id ) {
	$user = get_userdata( $user_id );
	$questions = get_comments( array(
		'type'    => 'ipob_question',
		'status'  => 'all',
		'user_id' => $user_id,
	) );
	foreach ( $questions as $q ) {
		wp_delete_comment( $q->comment_ID, true );
	}
	if ( $user && ! empty( $user->user_email ) ) {
		$questions_email = get_comments( array(
			'type'         => 'ipob_question',
			'status'       => 'all',
			'author_email' => $user->user_email,
		) );
		foreach ( $questions_email as $q ) {
			wp_delete_comment( $q->comment_ID, true );
		}
	}
}

/**
 * Format monetary amounts in crores consistently.
 * Converts "30213cr", "30213 Cr", "1450.00", "₹1450.00 Cr" to "₹30,213 Cr" or "₹1,450 Cr".
 */
function ipob_format_crore( $val ) {
	if ( empty( $val ) || '—' === $val || 'TBA' === $val || 'tba' === strtolower( (string) $val ) ) {
		return '—';
	}
	// Strip existing currency symbol, 'cr', 'crore', commas, spaces
	$clean = trim( str_ireplace( array( '₹', 'rs.', 'rs', 'cr.', 'crores', 'crore', 'cr', ',' ), '', (string) $val ) );
	if ( ! is_numeric( $clean ) ) {
		return trim( (string) $val );
	}
	$num = (float) $clean;
	if ( $num <= 0 ) {
		return '—';
	}
	if ( floor( $num ) == $num ) {
		return '₹' . number_format( $num ) . ' Cr';
	} else {
		$formatted = number_format( $num, 2 );
		$formatted = rtrim( rtrim( $formatted, '0' ), '.' );
		return '₹' . $formatted . ' Cr';
	}
}

/** ---------- Helper: IST Time Formatter (Single Source of Truth, A2) ---------- */
if ( ! function_exists( 'ipob_ist_format' ) ) {
	function ipob_ist_format( $ts_or_iso = null, $fmt = 'j M Y, H:i' ) {
		$tz = new DateTimeZone( 'Asia/Kolkata' );
		if ( empty( $ts_or_iso ) || 'now' === $ts_or_iso ) {
			$dt = new DateTimeImmutable( 'now', $tz );
		} elseif ( $ts_or_iso instanceof DateTimeInterface ) {
			$dt = DateTimeImmutable::createFromInterface( $ts_or_iso )->setTimezone( $tz );
		} elseif ( is_numeric( $ts_or_iso ) ) {
			$dt = ( new DateTimeImmutable( '@' . (int) $ts_or_iso ) )->setTimezone( $tz );
		} else {
			try {
				$str = trim( (string) $ts_or_iso );
				if ( stripos( $str, 'IST' ) !== false ) {
					$cleaned = trim( str_ireplace( 'IST', '', $str ) );
					$dt = new DateTimeImmutable( $cleaned, $tz );
				} elseif ( preg_match( '/(Z|[+-]\\d{2}(:?\\d{2})?)$/i', $str ) ) {
					$dt = ( new DateTimeImmutable( $str ) )->setTimezone( $tz );
				} else {
					$dt = ( new DateTimeImmutable( $str, new DateTimeZone( 'UTC' ) ) )->setTimezone( $tz );
				}
			} catch ( Exception $e ) {
				return '';
			}
		}
		return $dt->format( $fmt );
	}
}

/** ---------- Helper: Live Automated Current Time (IST) ---------- */
function ipob_get_current_ist_time() {
	return ipob_ist_format( 'now', 'j M Y, H:i' ) . ' IST';
}

/** ---------- Helper: Slug Alias Map for Company Pages (A5) ---------- */
if ( ! function_exists( 'ipob_get_slug_alias_map' ) ) {
	function ipob_get_slug_alias_map() {
		return array(
			'edelalts-ipo'                  => 'eaaa-india-alternatives',
			'edelalts'                      => 'eaaa-india-alternatives',
			'eaaa-india-alternatives-ipo'   => 'eaaa-india-alternatives',
			'tonbo-imaging-ipo'             => 'tonbo-imaging-india',
			'tonbo-imaging'                 => 'tonbo-imaging-india',
			'zetwerk-ipo'                   => 'zetwerk-manufacturing-businesses',
			'zetwerk'                       => 'zetwerk-manufacturing-businesses',
			'zetwerk-manufacturing-ipo'     => 'zetwerk-manufacturing-businesses',
			'paras-healthcare-ipo'          => 'paras-healthcare-open',
			'paras-healthcare'              => 'paras-healthcare-open',
			'sahajanand-medical-ipo'        => 'sahajanand-medical-technologies',
			'bonfiglioli-transmissions-ipo' => 'bonfiglioli-transmissions-closed',
			'jio-platforms-ipo'             => 'jio-platform',
			'jio-platforms'                 => 'jio-platform',
			'reliance-jio-platforms-ipo'    => 'jio-platform',
			'ravita-engg-ipo'               => 'ravita-engineering-services',
			'ravita-engg-nse-sme-ipo'       => 'ravita-engineering-services',
			'hd-fire-protect-ipo'           => 'hd-fire-protect-closed',
			'nse-ipo'                       => 'national-stock-exchange-of-india',
			'national-stock-exchange-ipo'   => 'national-stock-exchange-of-india',
		);
	}
}

if ( ! function_exists( 'ipob_resolve_api_slug' ) ) {
	function ipob_resolve_api_slug( $slug ) {
		$slug = trim( (string) $slug );
		$map  = ipob_get_slug_alias_map();
		if ( isset( $map[ $slug ] ) ) {
			return $map[ $slug ];
		}
		if ( substr( $slug, -4 ) === '-ipo' ) {
			$base = substr( $slug, 0, -4 );
			if ( isset( $map[ $base ] ) ) {
				return $map[ $base ];
			}
		}
		return $slug;
	}
}

/** ---------- N36-1: General Company Page API Resolver & Formatting Helpers ---------- */

if ( ! function_exists( 'ipob_normalize_company_name' ) ) {
	/**
	 * N36-1: Normalise company name for resolver matching.
	 * Lowercase, strip "limited/ltd/pvt/private/the/ipo/sme/india", collapse "and"/"&", remove punctuation.
	 */
	function ipob_normalize_company_name( $name ) {
		$s = strtolower( (string) $name );
		$s = str_replace( '&', ' and ', $s );
		$s = preg_replace( '/\b(limited|ltd|private|pvt|the|ipo|sme|india|and|of|for|in)\b/', ' ', $s );
		return preg_replace( '/[^a-z0-9]+/', '', $s );
	}
}

if ( ! function_exists( 'ipob_get_all_api_rows' ) ) {
	/**
	 * N36-1: Return all official API rows, querying ipob_data_get() first,
	 * merging gmp and ipo buckets per company, falling back to IPOB_Data::get_merged_snapshot().
	 */
	function ipob_get_all_api_rows() {
		static $memo = null;
		if ( null !== $memo ) {
			return $memo;
		}
		$rows = array();
		if ( function_exists( 'ipob_data_get' ) ) {
			$store = ipob_data_get();
			if ( ! empty( $store['data'] ) && is_array( $store['data'] ) ) {
				$by_key = array();
				foreach ( array( 'gmp', 'ipos' ) as $bucket ) {
					foreach ( (array) ( $store['data'][ $bucket ] ?? array() ) as $row ) {
						if ( ! is_array( $row ) || empty( $row['name'] ) ) {
							continue;
						}
						$k = ipob_normalize_company_name( $row['name'] );
						if ( '' === $k ) {
							$k = sanitize_title( $row['name'] );
						}
						$by_key[ $k ] = array_merge(
							$by_key[ $k ] ?? array(),
							array_filter( $row, function ( $v ) {
								return null !== $v && '' !== $v && 0 !== $v;
							} )
						);
					}
				}
				$rows = array_values( $by_key );
			}
		}
		if ( empty( $rows ) && class_exists( 'IPOB_Data' ) && method_exists( 'IPOB_Data', 'get_merged_snapshot' ) ) {
			$rows = (array) IPOB_Data::get_merged_snapshot();
		}
		return $memo = $rows;
	}
}

if ( ! function_exists( 'ipob_get_tracked_issues_count' ) ) {
	/**
	 * N36B / B4: Single source of truth for total tracked IPO issues.
	 * Definition: Number of valid IPO rows in the bridge ('ipo-data') excluding withdrawn/cancelled.
	 * Used by pulse block, hero, and all templates.
	 *
	 * @return int Total number of active/tracked issues in our database.
	 */
	function ipob_get_tracked_issues_count() {
		static $cached_count = null;
		if ( null !== $cached_count ) {
			return $cached_count;
		}
		$all = function_exists( 'ipob_get_all_api_rows' ) ? ipob_get_all_api_rows() : array();
		if ( empty( $all ) && function_exists( 'ipob_data_get' ) ) {
			$store = ipob_data_get();
			if ( ! empty( $store['data']['ipos'] ) && is_array( $store['data']['ipos'] ) ) {
				$all = $store['data']['ipos'];
			} elseif ( ! empty( $store['ipos'] ) && is_array( $store['ipos'] ) ) {
				$all = $store['ipos'];
			}
		}
		$count = 0;
		if ( ! empty( $all ) && is_array( $all ) ) {
			foreach ( $all as $row ) {
				if ( ! is_array( $row ) || empty( $row['name'] ) ) {
					continue;
				}
				$st = strtolower( trim( (string) ( $row['status'] ?? '' ) ) );
				if ( in_array( $st, array( 'withdrawn', 'cancelled', 'rejected' ), true ) ) {
					continue;
				}
				$count++;
			}
		}
		if ( 0 === $count && function_exists( 'wp_count_terms' ) ) {
			$t_count = wp_count_terms( array( 'taxonomy' => 'ipob_ipo', 'hide_empty' => false ) );
			if ( ! is_wp_error( $t_count ) && (int) $t_count > 0 ) {
				$count = (int) $t_count;
			}
		}
		$cached_count = $count;
		return $cached_count;
	}
}

if ( ! function_exists( 'ipob_resolve_company_api_row' ) ) {
	/**
	 * N36-1: General company page API row resolver.
	 * Precedence:
	 *   0) Cached post/term meta `_ipob_api_slug`
	 *   1) Exact slug match
	 *   2) Alias map match
	 *   3) Normalised company name match
	 *   4) Stored symbol or acronym match
	 * Caches the resolved slug in post/term meta `_ipob_api_slug`.
	 */
	function ipob_resolve_company_api_row( $term_name, $term_slug, $hub_id = 0, $hub_type = 'term' ) {
		$rows = ipob_get_all_api_rows();
		if ( empty( $rows ) ) {
			return array();
		}

		// 0) Check cached meta
		if ( $hub_id > 0 ) {
			$cached_slug = 'post' === $hub_type
				? get_post_meta( $hub_id, '_ipob_api_slug', true )
				: get_term_meta( $hub_id, '_ipob_api_slug', true );
			if ( ! empty( $cached_slug ) ) {
				foreach ( $rows as $row ) {
					if ( ( $row['slug'] ?? '' ) === $cached_slug ) {
						return $row;
					}
				}
			}
		}

		$term_slug = trim( (string) $term_slug );
		$base_slug = preg_replace( '/-ipo$/', '', $term_slug );
		$candidates = array_unique( array_filter( array( $term_slug, $base_slug ) ) );

		// 1) Exact slug match
		foreach ( $candidates as $cand ) {
			foreach ( $rows as $row ) {
				$r_slug = $row['slug'] ?? '';
				if ( '' !== $r_slug && ( $r_slug === $cand || preg_replace( '/-ipo$/', '', $r_slug ) === $cand ) ) {
					if ( $hub_id > 0 && ! empty( $row['slug'] ) ) {
						'post' === $hub_type
							? update_post_meta( $hub_id, '_ipob_api_slug', $row['slug'] )
							: update_term_meta( $hub_id, '_ipob_api_slug', $row['slug'] );
					}
					return $row;
				}
			}
		}

		// 2) Alias map match
		$map = ipob_get_slug_alias_map();
		$target_slug = '';
		foreach ( $candidates as $cand ) {
			if ( isset( $map[ $cand ] ) ) {
				$target_slug = $map[ $cand ];
				break;
			}
		}
		if ( $target_slug ) {
			foreach ( $rows as $row ) {
				if ( ( $row['slug'] ?? '' ) === $target_slug ) {
					if ( $hub_id > 0 && ! empty( $row['slug'] ) ) {
						'post' === $hub_type
							? update_post_meta( $hub_id, '_ipob_api_slug', $row['slug'] )
							: update_term_meta( $hub_id, '_ipob_api_slug', $row['slug'] );
					}
					return $row;
				}
			}
		}

		// 3) Normalised company name match
		$norm_term = ipob_normalize_company_name( $term_name );
		if ( '' !== $norm_term ) {
			foreach ( $rows as $row ) {
				$norm_row = ipob_normalize_company_name( $row['name'] ?? '' );
				if ( '' !== $norm_row && $norm_term === $norm_row ) {
					if ( $hub_id > 0 && ! empty( $row['slug'] ) ) {
						'post' === $hub_type
							? update_post_meta( $hub_id, '_ipob_api_slug', $row['slug'] )
							: update_term_meta( $hub_id, '_ipob_api_slug', $row['slug'] );
					}
					return $row;
				}
			}
		}

		// 4) Stored symbol or acronym match
		$stored_symbol = '';
		if ( $hub_id > 0 ) {
			$stored_symbol = 'post' === $hub_type
				? ( get_post_meta( $hub_id, '_ipob_nse_symbol', true ) ?: get_post_meta( $hub_id, 'nse_symbol', true ) )
				: ( get_term_meta( $hub_id, '_ipob_nse_symbol', true ) ?: get_term_meta( $hub_id, 'nse_symbol', true ) );
		}
		$slug_acronym = strtolower( $base_slug );

		foreach ( $rows as $row ) {
			$row_sym = strtolower( (string) ( $row['symbol'] ?? $row['nse_symbol'] ?? '' ) );
			if ( '' !== $row_sym && ( ( $stored_symbol && strtolower( $stored_symbol ) === $row_sym ) || $row_sym === $slug_acronym ) ) {
				if ( $hub_id > 0 && ! empty( $row['slug'] ) ) {
					'post' === $hub_type
						? update_post_meta( $hub_id, '_ipob_api_slug', $row['slug'] )
						: update_term_meta( $hub_id, '_ipob_api_slug', $row['slug'] );
				}
				return $row;
			}

			// Acronym check from row name: e.g. "Bombay Coated and Special Steels Limited" -> bcssl
			$words = preg_split( '/\s+/', trim( (string) ( $row['name'] ?? '' ) ) );
			$acro_full = '';
			$acro_clean = '';
			foreach ( $words as $w ) {
				$w_clean = preg_replace( '/[^a-z0-9]/i', '', $w );
				if ( ! empty( $w_clean ) ) {
					$first = strtolower( $w_clean[0] );
					$acro_full .= $first;
					if ( ! in_array( strtolower( $w_clean ), array( 'and', 'of', 'for', 'in', 'the', '&' ), true ) ) {
						$acro_clean .= $first;
					}
				}
			}
			if ( $slug_acronym && ( $slug_acronym === $acro_full || $slug_acronym === $acro_clean ) ) {
				if ( $hub_id > 0 && ! empty( $row['slug'] ) ) {
					'post' === $hub_type
						? update_post_meta( $hub_id, '_ipob_api_slug', $row['slug'] )
						: update_term_meta( $hub_id, '_ipob_api_slug', $row['slug'] );
				}
				return $row;
			}
		}

		return array();
	}
}

if ( ! function_exists( 'ipob_format_company_title' ) ) {
	/**
	 * N36-2 Item 2: Format company title keeping lowercase "and", "of", "for" inside name,
	 * and preserving acronyms in uppercase (EAAA, SMC, NSE, BSE, HGS, BLS).
	 */
	function ipob_format_company_title( $name ) {
		$name = trim( (string) $name );
		if ( '' === $name ) {
			return '';
		}
		$words = preg_split( '/\s+/', $name );
		$acronyms = array( 'EAAA', 'SMC', 'NSE', 'BSE', 'HGS', 'BLS', 'ASBA', 'SME', 'IPO' );
		$lower_words = array( 'and', 'of', 'for', 'in', 'the', 'at' );
		$total = count( $words );

		foreach ( $words as $i => &$w ) {
			$clean = strtoupper( preg_replace( '/[^A-Za-z0-9]/', '', $w ) );
			if ( in_array( $clean, $acronyms, true ) ) {
				$w = $clean;
				continue;
			}
			$w_lower = strtolower( $w );
			if ( $i > 0 && $i < $total - 1 && in_array( $w_lower, $lower_words, true ) ) {
				$w = $w_lower;
			} else {
				$w = ucfirst( $w_lower );
			}
		}
		return implode( ' ', $words );
	}
}

if ( ! function_exists( 'ipob_format_indian_currency' ) ) {
	/**
	 * N36-2 Item 7: Indian digit grouping: 208936 -> ₹2,08,936; 1014832 -> ₹10,14,832.
	 */
	function ipob_format_indian_currency( $num, $include_symbol = true ) {
		if ( null === $num || '' === $num ) {
			return $include_symbol ? '₹—' : '—';
		}
		$val = floatval( str_replace( array( ',', '₹', '$', ' ' ), '', (string) $num ) );
		$is_neg = $val < 0;
		$val = abs( $val );
		$parts = explode( '.', number_format( $val, 2, '.', '' ) );
		$int_part = $parts[0];
		$dec_part = $parts[1];

		if ( strlen( $int_part ) > 3 ) {
			$last3 = substr( $int_part, -3 );
			$rest = substr( $int_part, 0, -3 );
			$rest = preg_replace( '/\B(?=(\d{2})+(?!\d))/', ',', $rest );
			$formatted = $rest . ',' . $last3;
		} else {
			$formatted = $int_part;
		}
		if ( intval( $dec_part ) > 0 ) {
			$formatted .= '.' . rtrim( $dec_part, '0' );
		}
		$res = ( $is_neg ? '-' : '' ) . $formatted;
		return $include_symbol ? ( '₹' . $res ) : $res;
	}
}



/** ---------- Helper: Format Market Segment Label (A4) ---------- */
if ( ! function_exists( 'ipob_format_segment' ) ) {
	function ipob_format_segment( $board ) {
		$b = strtolower( trim( (string) $board ) );
		if ( false !== strpos( $b, 'sme' ) ) {
			return 'SME';
		}
		return 'Mainboard';
	}
}

/** ---------- Helper: Normalise Price Band Display (A4) ---------- */
if ( ! function_exists( 'ipob_format_price_band_display' ) ) {
	function ipob_format_price_band_display( $band ) {
		$band = trim( (string) $band );
		if ( '' === $band || '—' === $band || '-' === $band ) {
			return '—';
		}
		if ( preg_match_all( '/[\d,]+(?:\.\d+)?/', $band, $m ) ) {
			$nums = array_map( function( $v ) {
				return (float) str_replace( ',', '', $v );
			}, $m[0] );
			if ( count( $nums ) >= 2 ) {
				$min = $nums[0];
				$max = $nums[1];
				if ( $min === $max ) {
					return '₹' . number_format( $min ) . ' (fixed)';
				}
				return '₹' . number_format( $min ) . ' to ₹' . number_format( $max );
			} elseif ( count( $nums ) === 1 ) {
				return '₹' . number_format( $nums[0] ) . ' (fixed)';
			}
		}
		return $band;
	}
}

/** ---------- Helper: Live Market Data with Timestamp ---------- */
function ipob_get_live_market_status() {
	$indices = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();

	$source = ! empty( $indices['_source'] ) ? $indices['_source'] : 'IPO Bulletin';
	$timestamp = ! empty( $indices['_updated_at_ist'] ) ? $indices['_updated_at_ist'] : '';

	$is_open = function_exists( 'ipob_is_market_open' ) ? ipob_is_market_open( 'nse' ) : false;
	$status  = $is_open ? 'Open' : 'Closed';

	$close_ts   = ! empty( $indices['NIFTY 50']['time'] ) ? $indices['NIFTY 50']['time'] : ( ! empty( $indices['_cached_at'] ) ? $indices['_cached_at'] : null );
	$close_date = $close_ts ? ipob_ist_format( $close_ts, 'j M' ) : ( ! empty( $indices['_updated_at_ist'] ) ? ipob_ist_format( $indices['_updated_at_ist'], 'j M' ) : '30 Oct' );

	if ( ! $is_open ) {
		$status_text = 'Last close, ' . $close_date;
		$timestamp   = 'Last close, ' . ( $close_ts ? ( ipob_ist_format( $close_ts, 'j M, H:i' ) . ' IST' ) : $close_date );
	} else {
		$status_text = $indices['_status_text'] ?? 'Live';
		if ( empty( $timestamp ) ) {
			if ( ! empty( $indices['NIFTY 50']['as_of'] ) ) {
				$timestamp = $indices['NIFTY 50']['as_of'];
			} elseif ( ! empty( $indices['NIFTY 50']['time'] ) ) {
				$timestamp = ipob_ist_format( $indices['NIFTY 50']['time'], 'j M Y, H:i' ) . ' IST';
			} elseif ( ! empty( $indices['SENSEX']['time'] ) ) {
				$timestamp = ipob_ist_format( $indices['SENSEX']['time'], 'j M Y, H:i' ) . ' IST';
			} else {
				$timestamp = ipob_get_current_ist_time();
			}
		}
	}

	$format_val = function( $key ) use ( $indices ) {
		if ( isset( $indices[ $key ]['value'] ) && is_numeric( $indices[ $key ]['value'] ) ) {
			return number_format( (float) $indices[ $key ]['value'], 2 );
		}
		if ( isset( $indices[ $key ]['value'] ) && 'Data updating' === $indices[ $key ]['value'] ) {
			return 'Data updating';
		}
		return 'Data updating';
	};

	$nifty50_val = $format_val( 'NIFTY 50' );
	$nifty50_pct = ( isset( $indices['NIFTY 50']['change_pct'] ) && null !== $indices['NIFTY 50']['change_pct'] )
		? sprintf( '%+.2f%%', (float) $indices['NIFTY 50']['change_pct'] ) : '';

	$banknifty_val = $format_val( 'BANK NIFTY' );
	$banknifty_pct = ( isset( $indices['BANK NIFTY']['change_pct'] ) && null !== $indices['BANK NIFTY']['change_pct'] )
		? sprintf( '%+.2f%%', (float) $indices['BANK NIFTY']['change_pct'] ) : '';

	$sensex_val = $format_val( 'SENSEX' );
	$sensex_pct = ( isset( $indices['SENSEX']['change_pct'] ) && null !== $indices['SENSEX']['change_pct'] )
		? sprintf( '%+.2f%%', (float) $indices['SENSEX']['change_pct'] ) : '';

	$vix_val = $format_val( 'INDIA VIX' );
	$vix_pct = ( isset( $indices['INDIA VIX']['change_pct'] ) && null !== $indices['INDIA VIX']['change_pct'] )
		? sprintf( '%+.2f%%', (float) $indices['INDIA VIX']['change_pct'] ) : '';

	$gold_val = $format_val( 'GOLD' );
	$gold_pct_raw  = $indices['GOLD']['change_pct'] ?? null;
	$gold_pct      = ( null !== $gold_pct_raw && '—' !== $gold_pct_raw && 0.0 !== (float) $gold_pct_raw )
		? sprintf( '%+.2f%%', (float) $gold_pct_raw ) : '';

	$crude_val = $format_val( 'BRENT CRUDE' );
	$crude_pct_raw = $indices['BRENT CRUDE']['change_pct'] ?? null;
	$crude_pct     = ( null !== $crude_pct_raw && '—' !== $crude_pct_raw && 0.0 !== (float) $crude_pct_raw )
		? sprintf( '%+.2f%%', (float) $crude_pct_raw ) : '';

	$usdinr_val     = $format_val( 'USDINR' );
	$usdinr_pct_raw = $indices['USDINR']['change_pct'] ?? null;
	$usdinr_pct     = ( null !== $usdinr_pct_raw && '—' !== $usdinr_pct_raw && 0.0 !== (float) $usdinr_pct_raw )
		? sprintf( '%+.2f%%', (float) $usdinr_pct_raw ) : '';

	return array(
		'status'           => $status,
		'source'           => $source,
		'timestamp'        => $timestamp,
		'close_date'       => $close_date,
		'is_stale'         => ! empty( $indices['_is_stale'] ),
		'stale_age'        => $indices['_stale_age'] ?? '',
		'status_text'      => $status_text,
		'usdinr'           => $usdinr_val,
		'usdinr_chg'       => $usdinr_pct,
		'usdinr_asof'      => $indices['USDINR']['as_of'] ?? $timestamp,
		'usdinr_source'    => $indices['USDINR']['source'] ?? $source,
		'nifty50'          => $nifty50_val,
		'nifty_chg'        => $nifty50_pct,
		'nifty_asof'       => $indices['NIFTY 50']['as_of'] ?? $timestamp,
		'nifty_source'     => $indices['NIFTY 50']['source'] ?? $source,
		'banknifty'        => $banknifty_val,
		'banknifty_chg'    => $banknifty_pct,
		'banknifty_asof'   => $indices['BANK NIFTY']['as_of'] ?? $timestamp,
		'banknifty_source' => $indices['BANK NIFTY']['source'] ?? $source,
		'sensex'           => $sensex_val,
		'sensex_chg'       => $sensex_pct,
		'sensex_asof'      => $indices['SENSEX']['as_of'] ?? $timestamp,
		'sensex_source'    => $indices['SENSEX']['source'] ?? $source,
		'vix'              => $vix_val,
		'vix_chg'          => $vix_pct,
		'vix_asof'         => $indices['INDIA VIX']['as_of'] ?? $timestamp,
		'vix_source'       => $indices['INDIA VIX']['source'] ?? $source,
		'gold'             => $gold_val,
		'gold_chg'         => $gold_pct,
		'gold_asof'        => $indices['GOLD']['as_of'] ?? $timestamp,
		'gold_source'      => $indices['GOLD']['source'] ?? $source,
		'crude'            => $crude_val,
		'crude_chg'        => $crude_pct,
		'crude_asof'       => $indices['BRENT CRUDE']['as_of'] ?? $timestamp,
		'crude_source'     => $indices['BRENT CRUDE']['source'] ?? $source,
	);
}

/**
 * Clean up content hierarchy safely without regex-induced truncation (ORDERS_URGENT).
 * Duplicate inline byline cards, follow forms, and hub boxes are hidden purely via CSS.
 */
add_filter( 'the_content', function( $content ) {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) {
		return $content;
	}
	// Downgrade any accidental <h1> inside the body to <h2> to maintain strict single-H1 hierarchy
	if ( false !== stripos( $content, '<h1' ) ) {
		$new_content = preg_replace( '/<h1([^>]*)>(.*?)<\/h1>/is', '<h2$1>$2</h2>', $content );
		if ( null !== $new_content ) {
			$content = $new_content;
		}
	}
	return $content;
}, 99 );

/** ---------- Custom Comment Callback for Theme 4.0 ---------- */
function ipob_v4_comment_callback( $comment, $args, $depth ) {
	$tag = ( 'div' === $args['style'] ) ? 'div' : 'li';
	?>
	<<?php echo $tag; ?> id="comment-<?php comment_ID(); ?>" <?php comment_class( empty( $args['has_children'] ) ? '' : 'parent' ); ?>>
		<article id="div-comment-<?php comment_ID(); ?>" class="comment-card" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:8px; padding:16px; margin-bottom:12px;">
			<div class="comment-meta-row" style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
				<div style="display:flex; align-items:center; gap:8px;">
					<div class="author-avatar" style="width:28px; height:28px; padding:0; overflow:hidden; background:transparent;">
						<img src="<?php echo esc_url( function_exists( 'ipob_get_reader_avatar_url' ) ? ipob_get_reader_avatar_url( $comment->user_id ) : '' ); ?>" alt="<?php echo esc_attr( get_comment_author( $comment ) ); ?>" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
					</div>
					<strong style="font-size:13px; color:var(--text-main);"><?php echo esc_html( get_comment_author( $comment ) ); ?></strong>
					<span class="badge-teal" style="font-size:10px; padding:1px 5px;">Signed-in reader</span>
					<span style="font-size:12px; color:var(--text-muted);">• <?php printf( esc_html__( '%s ago', 'ipobulletin' ), human_time_diff( get_comment_time( 'U' ), current_time( 'timestamp' ) ) ); ?></span>
				</div>
				<div>
					<button type="button" class="ipob-report-btn js-ipob-report-comment" data-comment-id="<?php comment_ID(); ?>" title="Report this comment for spam or guidelines violation">Report</button>
				</div>
			</div>

			<?php if ( '0' == $comment->comment_approved ) : ?>
				<div class="ipob-notice ipob-notice-success" style="font-size:12px; margin-bottom:8px; padding:6px 10px;">
					<em>Your comment is awaiting editorial moderation before appearing publicly.</em>
				</div>
			<?php endif; ?>

			<div class="comment-body" style="font-size:14px; line-height:1.6; color:var(--text-main);">
				<?php comment_text(); ?>
			</div>

			<?php if ( $depth < 2 ) : ?>
				<div class="comment-reply" style="margin-top:8px;">
					<?php
					comment_reply_link( array_merge( $args, array(
						'depth'     => $depth,
						'max_depth' => 2,
						'reply_text' => 'Reply ↩',
					) ) );
					?>
				</div>
			<?php endif; ?>
		</article>
	<?php
}

/** ---------- Serve /llms.txt and /llms-full.txt ---------- */
add_action( 'parse_request', 'ipob_serve_llms_txt' );
function ipob_serve_llms_txt( $wp ) {
	$req_uri = $_SERVER['REQUEST_URI'] ?? '';
	$path    = trim( parse_url( $req_uri, PHP_URL_PATH ) ?: '', '/' );

	if ( 'llms.txt' === $path || 'llms-full.txt' === $path ) {
		$filename  = ( 'llms-full.txt' === $path ) ? 'llms-full.txt' : 'llms.txt';
		$file_path = get_template_directory() . '/assets/' . $filename;
		if ( file_exists( $file_path ) ) {
			status_header( 200 );
			header( 'Content-Type: text/plain; charset=utf-8' );
			header( 'X-Robots-Tag: index, follow' );
			readfile( $file_path );
			exit;
		}
	}
}

add_action( 'init', 'ipob_register_llms_rewrites' );
function ipob_register_llms_rewrites() {
	add_rewrite_rule( '^llms\.txt$', 'index.php?ipob_llms=1', 'top' );
	add_rewrite_rule( '^llms-full\.txt$', 'index.php?ipob_llms=2', 'top' );
}

add_filter( 'query_vars', function( $vars ) {
	$vars[] = 'ipob_llms';
	return $vars;
} );

add_action( 'after_switch_theme', function() {
	ipob_register_llms_rewrites();
	flush_rewrite_rules();
} );

/** ---------- Search Configuration & Pagination (10 per page) ---------- */
add_action( 'pre_get_posts', 'ipob_search_query_limit' );
function ipob_search_query_limit( $query ) {
	if ( ! is_admin() && $query->is_main_query() && $query->is_search() ) {
		$query->set( 'posts_per_page', 10 );
	}
}

/** ---------- Empty Search Title (N1-FIX) ---------- */
// An empty search (?s=) otherwise renders an empty title part, giving " - IPO Bulletin".
add_filter( 'document_title_parts', 'ipob_empty_search_title' );
function ipob_empty_search_title( $parts ) {
	if ( is_search() && ! is_admin() && '' === trim( (string) get_search_query( false ) ) ) {
		$parts['title'] = 'Search IPO Bulletin';
	}
	return $parts;
}

/**
 * Resolve a post's primary category (N1-FIX).
 * Order: AIOSEO primary term -> Yoast primary term -> first category by name,
 * skipping Uncategorized. Returns WP_Term or null.
 */
/**
 * The IPO data the pipeline pushed to the site (4.0.9), via the ipob-data plugin.
 * Degrades to an empty set when the plugin is missing or the option is empty, so no page can break.
 *
 * @return array{rows: array<string,array>, updated_at: string, stale: bool, has: bool}
 */
function ipob_ipoguru_rows() {
	static $cache = null;
	if ( null !== $cache ) {
		return $cache;
	}
	$cache = array( 'rows' => array(), 'updated_at' => '', 'stale' => true, 'has' => false );
	if ( ! function_exists( 'ipob_data_get' ) ) {
		return $cache;
	}
	$store = ipob_data_get();
	$rows  = array();
	foreach ( array( 'gmp', 'ipos' ) as $bucket ) {
		foreach ( (array) ( $store['data'][ $bucket ] ?? array() ) as $row ) {
			if ( ! is_array( $row ) || empty( $row['name'] ) ) {
				continue;
			}
			$key = ipob_match_key( $row['name'] );
			if ( '' === $key ) {
				continue;
			}
			$rows[ $key ] = array_merge( $rows[ $key ] ?? array(), array_filter( $row, function ( $v ) {
				return null !== $v && '' !== $v && 0 !== $v;
			} ) );
		}
	}
	$cache = array(
		'rows'       => $rows,
		'updated_at' => (string) ( $store['updated_at'] ?? '' ),
		'stale'      => (bool) ( $store['stale'] ?? true ),
		'has'        => ! empty( $rows ),
	);
	return $cache;
}

/** "Jio Platforms Limited" -> "jio platforms", so a name from one feed finds a row from another. */
function ipob_match_key( $name ) {
	$s = strtolower( (string) $name );
	$s = preg_replace( '/\b(limited|ltd|ipo|private|pvt|the|sme)\b/', ' ', $s );
	return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
}

/** The pushed row for an issue, or array(). */
function ipob_ipoguru_row( $name ) {
	$key = ipob_match_key( $name );
	$all = ipob_ipoguru_rows();
	return '' !== $key && isset( $all['rows'][ $key ] ) ? $all['rows'][ $key ] : array();
}

/**
 * The one link function (MASTER Part 0.2 / Part 2).
 *
 * Resolution order: exact term slug, normalised slug, alias option, name match - and if nothing exists, the hub
 * is CREATED on the spot. An IPO on this site always has somewhere to go; the list page is only the fallback for
 * a site where the taxonomy and the hub post type are both missing.
 */
function ipob_hub_url( $name, $slug = '' ) {
	static $memo = array();
	$name = (string) $name;
	$key  = ipob_match_key( $name ) . '|' . $slug;
	if ( isset( $memo[ $key ] ) ) {
		return $memo[ $key ];
	}

	if ( function_exists( 'ipob_data_ensure_hub' ) ) {
		$term_id = (int) ipob_data_ensure_hub( $name, $slug );
		if ( $term_id > 0 ) {
			$term = get_term( $term_id, function_exists( 'ipob_data_taxonomy' ) ? ipob_data_taxonomy() : 'ipob_ipo' );
			if ( $term && ! is_wp_error( $term ) ) {
				$link = get_term_link( $term );
				if ( ! is_wp_error( $link ) ) {
					return $memo[ $key ] = $link;
				}
			}
		}
	}

	// no plugin: the hub post type, if the theme is used without it
	if ( post_type_exists( 'ipob_hub' ) ) {
		$page = get_page_by_path( preg_replace( '/-ipo$/', '', sanitize_title( $name ) ) . '-ipo', OBJECT, 'ipob_hub' );
		if ( $page ) {
			return $memo[ $key ] = get_permalink( $page->ID );
		}
	}
	return $memo[ $key ] = home_url( '/open-ipos/' );
}

/**
 * ONE status truth (MASTER Part 2): Upcoming, Open, Recently closed, Allotment out, Listed / Recently listed.
 * Counters, rows, cards, menus and hubs all call this, so they cannot disagree.
 */
/**
 * N28 §10: Check if an entity is known to be already listed.
 * Listed companies must NEVER appear in Upcoming or with TBA dates.
 */
function ipob_is_known_listed( $name ) {
	$name = trim( (string) $name );
	if ( '' === $name ) {
		return false;
	}
	$key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $name ) : strtolower( $name );
	$known = array(
		'smc global',
		'smc global securities',
		'zetwerk',
		'zetwerk manufacturing',
		'zetwerk manufacturing businesses',
		'sahajanand medical',
		'sahajanand medical technologies',
	);
	foreach ( $known as $k ) {
		$k_key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $k ) : $k;
		if ( $key === $k_key || false !== strpos( $key, $k_key ) || false !== strpos( $k_key, $key ) ) {
			return true;
		}
	}
	static $reg_keys = null;
	if ( null === $reg_keys ) {
		$reg_keys = array();
		$path = dirname( dirname( __DIR__ ) ) . '/data/listed_register.json';
		if ( file_exists( $path ) ) {
			$raw = json_decode( file_get_contents( $path ), true );
			if ( is_array( $raw ) && ! empty( $raw['companies'] ) ) {
				foreach ( $raw['companies'] as $comp ) {
					$cn = $comp['name'] ?? '';
					if ( '' !== $cn ) {
						$ck = function_exists( 'ipob_match_key' ) ? ipob_match_key( $cn ) : strtolower( $cn );
						if ( '' !== $ck ) {
							$reg_keys[ $ck ] = true;
						}
					}
				}
			}
		}
	}
	return isset( $reg_keys[ $key ] );
}

function ipob_issue_status( $row ) {
	$today   = current_time( 'Y-m-d' );  // site timezone (Asia/Kolkata), not UTC
	$open    = substr( (string) ( $row['open_date'] ?? '' ), 0, 10 );
	$close   = substr( (string) ( $row['close_date'] ?? '' ), 0, 10 );
	$allot   = substr( (string) ( $row['allotment_date'] ?? '' ), 0, 10 );
	$listing = substr( (string) ( $row['listing_date'] ?? '' ), 0, 10 );
	$raw     = strtolower( (string) ( $row['status'] ?? '' ) );

	$name    = (string) ( $row['name'] ?? '' );
	$is_listed = ( 'listed' === $raw || ( '' !== $listing && $listing <= $today ) || ( function_exists( 'ipob_is_known_listed' ) && ipob_is_known_listed( $name ) ) );
	if ( $is_listed ) {
		if ( '' !== $listing && strtotime( $today ) - strtotime( $listing ) <= 30 * 86400 ) {
			return 'Recently listed';
		}
		return 'Listed';
	}
	if ( '' !== $allot && $allot <= $today ) {
		return 'Allotment out';
	}
	if ( '' !== $open && '' !== $close && $open <= $today && $today <= $close ) {
		return 'Open';
	}
	if ( '' !== $close && $close < $today ) {
		$days_closed = ( strtotime( $today ) - strtotime( $close ) ) / 86400;
		// N26: A closed issue with no listing date and close_date older than 10 days is Closed (excluded from Recently closed)
		if ( '' === $listing && $days_closed > 10 ) {
			return 'Closed';
		}
		return $days_closed <= 30 ? 'Recently closed' : 'Closed';
	}
	if ( '' !== $open && $open > $today ) {
		return 'Upcoming';
	}
	return 'Upcoming';
}

/** Is this issue in the "open now" bucket, by the one status function? */
function ipob_is_open_now( $row ) {
	return 'Open' === ipob_issue_status( $row );
}

/**
 * The one way a company name becomes a link (N14/MASTER Part 2).
 *
 * Every list - home cards, /open-ipos/, /upcoming-ipos/, /recently-closed-ipos/, /listed-ipos/, /ipo-calendar/,
 * /gmp-updates/ - goes through here, so an IPO is never plain text and never points at a generic page.
 */
function ipob_hub_link_html( $name, $slug = '', $text = null ) {
	$name = (string) $name;
	if ( '' === trim( $name ) ) {
		return '';
	}
	$url  = ipob_hub_url( $name, $slug );
	$text = null === $text ? $name : (string) $text;
	return '<a class="ipo-hub-link" href="' . esc_url( $url ) . '">' . esc_html( $text ) . '</a>';
}

/** "Part of: <Company> IPO" chip for a single post, when the post is attached to an IPO. */
function ipob_hub_chip_html( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	$name    = (string) get_post_meta( $post_id, '_ipob_ipo_name', true );
	$slug    = (string) get_post_meta( $post_id, '_ipob_ipo_slug', true );
	if ( '' === $name && '' === $slug ) {
		$terms = get_the_terms( $post_id, 'ipob_ipo' );
		if ( $terms && ! is_wp_error( $terms ) ) {
			$name = $terms[0]->name;
			$slug = $terms[0]->slug;
		}
	}
	if ( '' === $name && '' === $slug ) {
		return '';
	}
	$label = $name ? $name . ' IPO' : 'this IPO';
	return '<p class="ipo-hub-chip-wrap"><span class="badge-teal">Part of:</span> '
		. '<a class="ipo-hub-chip" href="' . esc_url( ipob_hub_url( $name, $slug ) ) . '">' . esc_html( $label ) . '</a></p>';
}

/** One source of truth for counts: the list that is printed is the list that is counted. */
function ipob_count( $rows ) {
	return is_array( $rows ) ? count( array_filter( $rows, function ( $r ) {
		return is_array( $r ) && ! empty( $r['name'] );
	} ) ) : 0;
}

/** Open-now rows, filtered by the one status function, so a counter can never contradict a row. */
function ipob_filter_open( $rows ) {
	return array_values( array_filter( (array) $rows, function ( $r ) {
		return is_array( $r ) && function_exists( 'ipob_is_open_now' ) ? ipob_is_open_now( $r ) : false;
	} ) );
}

/** Card pill: thin wrapper so every template shows the same words. */
function ipob_status_label( $row ) {
	$status = ipob_issue_status( $row );
	$map    = array(
		'Open'            => 'Open',
		'Upcoming'        => 'Upcoming',
		'Recently closed' => 'Recently closed',
		'Closed'          => 'Closed',
		'Allotment out'   => 'Allotment out',
		'Listed'          => 'Listed',
		'Recently listed' => 'Recently listed',
	);
	return $map[ $status ] ?? 'Upcoming';
}

/** "12 Oct 2026" from an ISO date, or '' - never "n/a". */
function ipob_short_date( $iso ) {
	$iso = trim( (string) $iso );
	if ( '' === $iso ) {
		return '';
	}
	$ts = strtotime( $iso );
	return $ts ? wp_date( 'j M Y', $ts ) : $iso;
}

/** Format a GMP-updated ISO timestamp as "24 Oct, 10:00 AM IST". (A2/A5) */
function ipob_format_gmp_time( $iso ) {
	$iso = trim( (string) $iso );
	if ( '' === $iso ) {
		return '';
	}
	$formatted = ipob_ist_format( $iso, 'j M, g:i A' );
	if ( empty( $formatted ) ) {
		return $iso;
	}
	return $formatted . ' IST';
}

/** Format a raw issue-size value as "₹54.82 Cr" regardless of input shape ("55cr", "550", 5482000000). */
function ipob_format_issue_size( $raw ) {
	$raw  = (string) $raw;
	if ( '' === trim( $raw ) ) {
		return '';
	}
	$has_cr = stripos( $raw, 'cr' ) !== false;
	$num    = preg_replace( '/[^0-9.]/', '', $raw );
	if ( '' === $num ) {
		return $raw;
	}
	$val = (float) $num;
	if ( $has_cr ) {
		$cr = $val;                  // already in crores
	} elseif ( $val > 100000 ) {
		$cr = $val / 10000000;       // rupees → crores (1 crore = 10 000 000)
	} else {
		$cr = $val;                  // assume already in crores
	}
	return '₹' . number_format_i18n( $cr, 2 ) . ' Cr';
}

/**
 * Live ticker switch (4.0.7).
 *
 * The old control `ipob_enable_live_ticker` was saved per theme folder, so activating a new version in
 * the folder `ipobulletin-v4` inherited rc15's saved value and the strip disappeared even though the
 * code that renders it is identical. This reads a NEW key that rc15 never wrote, so no stale value can
 * hide the ticker; a deliberate "off" in the new control still can.
 */
function ipob_ticker_visible() {
	return (bool) apply_filters( 'ipob_ticker_visible', (bool) get_theme_mod( 'ipob_ticker_visible', true ) );
}

/**
 * Guard printed AFTER the Customizer's Additional CSS (wp_head priority 101), so a leftover
 * `.ticker-bar{display:none}` saved against this folder cannot win.
 */
function ipob_ticker_guard() {
	if ( ! ipob_ticker_visible() ) {
		return;
	}
	echo '<style id="ipob-ticker-guard">.ticker-bar{display:block !important;visibility:visible !important;'
		. 'height:auto !important;overflow-x:auto !important}</style>' . "\n";
}
add_action( 'wp_head', 'ipob_ticker_guard', 999 );

/**
 * The one badge every template uses: the post's primary category, linked. Empty string when the post
 * has no category, unless a fallback label is given (then an unlinked span with that label).
 */
function ipob_primary_category_badge( $post_id = 0, $class = 'badge-teal', $fallback = '' ) {
	$post_id = $post_id ? (int) $post_id : get_the_ID();
	$cat     = ipob_get_primary_category( $post_id );

	if ( ! $cat || empty( $cat->term_id ) ) {
		if ( '' === (string) $fallback ) {
			return '';
		}
		return '<span class="' . esc_attr( $class ) . '">' . esc_html( $fallback ) . '</span>';
	}

	return '<a class="' . esc_attr( $class ) . '" href="' . esc_url( get_category_link( $cat->term_id ) ) . '">'
		. esc_html( $cat->name ) . '</a>';
}

/**
 * Card text for a lot size on an OPEN issue: "12 Shares", or "To be announced" when no feed has it.
 * Never "n/a" - the issue is open, so the size simply is not published yet.
 */
function ipob_lot_text( $lot ) {
	$v = trim( (string) $lot );
	if ( '' === $v || '—' === $v || 'TBA' === $v || 'To be announced' === $v ) {
		return 'To be announced';
	}
	return $v . ' Shares';
}

/** Card text for the grey-market premium: the number, or "To be announced" when no source has it. */
function ipob_gmp_text( $gmp ) {
	$v = trim( (string) $gmp );
	$low = strtolower( $v );
	$low = preg_replace( '/^gmp\s*/', '', $low );          // a legacy data layer sends 'GMP n/a'
	if ( '' === $low || '—' === $low || 'n/a' === $low || 'tba' === $low ) {
		return 'To be announced';
	}
	$cleaned = preg_replace( '/[^\d.-]/', '', $v );
	if ( is_numeric( $cleaned ) ) {
		$f = (float) $cleaned;
		if ( 0.0 === $f ) {
			return 'To be announced';
		}
		$rounded = round( $f, 2 );
		if ( floor( $rounded ) == $rounded ) {
			return (string) (int) $rounded;
		}
		$formatted = number_format( $rounded, 2 );
		return rtrim( rtrim( $formatted, '0' ), '.' );
	}
	return $v;
}

/** "Updated 23 Oct 2026, 6:00 PM IST" when the feed gives a time, else an empty string. */
function ipob_gmp_updated_label( $updated ) {
	$v = trim( (string) $updated );
	return '' === $v ? '' : 'Updated ' . $v;
}

/**
 * Full provenance label for GMP boxes, list pages, and the Core4 hub:
 * "Unofficial GMP, N sources, updated <IST time>"
 */
function ipob_gmp_provenance_label( $sources_n = 0, $updated = '' ) {
	$parts = array( 'Unofficial GMP' );
	$n = (int) $sources_n;
	if ( $n > 0 ) {
		$parts[] = $n . ( 1 === $n ? ' source' : ' sources' );
	}
	$time_str = function_exists( 'ipob_format_gmp_time' ) ? ipob_format_gmp_time( $updated ) : trim( (string) $updated );
	if ( '' !== $time_str ) {
		$parts[] = 'updated ' . $time_str;
	}
	return implode( ', ', $parts );
}

/** Formatted GMP value: "₹250", or "No quote yet" when zero/empty/missing (never ₹0, max 2 decimals). */
function ipob_gmp_display( $gmp ) {
	if ( null === $gmp ) {
		return 'No quote yet';
	}
	$s = trim( (string) $gmp );
	$cleaned = preg_replace( '/[^\d.-]/', '', $s );
	if ( '' === $s || '—' === $s || '0' === $s || '' === $cleaned || ! is_numeric( $cleaned ) || 0.0 === (float) $cleaned ) {
		return 'No quote yet';
	}
	$f = (float) $cleaned;
	$rounded = round( $f, 2 );
	if ( floor( $rounded ) == $rounded ) {
		return '₹' . number_format( $rounded, 0 );
	}
	$formatted = number_format( $rounded, 2 );
	$formatted = rtrim( rtrim( $formatted, '0' ), '.' );
	return '₹' . $formatted;
}

/**
 * Hub page GMP display: "₹250" / "₹2.13" when a value exists, "No quote yet" when null/empty/zero.
 * Formats GMP as integer or max 2 decimals, never with 3 decimals.
 */
function ipob_gmp_hub_text( $gmp ) {
	$v = trim( (string) $gmp );
	$low = preg_replace( '/^gmp\s*/i', '', strtolower( $v ) );
	if ( '' === $low || '0' === $low || '—' === $low || 'n/a' === $low || 'tba' === $low ) {
		return 'No quote yet';
	}
	$cleaned = preg_replace( '/[^\d.-]/', '', $v );
	if ( is_numeric( $cleaned ) ) {
		$f = (float) $cleaned;
		if ( 0.0 === $f ) {
			return 'No quote yet';
		}
		$rounded = round( $f, 2 );
	if ( floor( $rounded ) == $rounded ) {
			return '₹' . number_format( $rounded, 0 );
		}
		$formatted = number_format( $rounded, 2 );
		$formatted = rtrim( rtrim( $formatted, '0' ), '.' );
		return '₹' . $formatted;
	}
	return '₹' . $v;
}

/**
 * T+3 business-day estimation for missing SEBI milestone dates (Part 4.3).
 * Given close_date, fills in: allotment_date, refund_date, credit_date, listing_date.
 * Business days skip Saturday and Sunday.
 */
/**
 * NSE / BSE equity holiday list for 2026 — shared by date estimation and market-status.
 * Source: Zerodha holiday calendar. Weekends handled separately by add_business_days.
 */
if ( ! function_exists( 'ipob_nse_bse_holidays_2026' ) ) {
	function ipob_nse_bse_holidays_2026() {
		return array(
			'2026-01-15', '2026-01-26', '2026-03-03', '2026-03-26', '2026-03-31',
			'2026-04-03', '2026-04-14', '2026-05-01', '2026-05-28', '2026-06-26',
			'2026-09-14', '2026-10-02', '2026-10-20', '2026-11-10', '2026-11-24', '2026-12-25',
		);
	}
}

/**
 * Fill missing milestone dates from the close date using the T+1/T+2/T+2/T+3 rule
 * (allotment T+1, refund T+2, credit T+2, listing T+3 — business days only).
 * NSE/BSE holidays are skipped. A credit date is never set later than the listing date.
 * Existing real values are never overwritten.
 */
function ipob_estimate_dates( $row ) {
	$close = substr( (string) ( $row['close_date'] ?? '' ), 0, 10 );
	if ( '' === $close || ! strtotime( $close ) ) {
		return $row;
	}
	$dt = DateTime::createFromFormat( 'Y-m-d', $close );
	if ( ! $dt ) {
		return $row;
	}
	$holidays = function_exists( 'ipob_nse_bse_holidays_2026' )
		? array_flip( ipob_nse_bse_holidays_2026() ) : array();
	$add_business_days = function ( $start, $days ) use ( $holidays ) {
		$clone = clone $start;
		$added = 0;
		while ( $added < $days ) {
			$clone->modify( '+1 day' );
			if ( (int) $clone->format( 'N' ) >= 6 ) {
				continue; // skip Sat (6), Sun (7)
			}
			if ( isset( $holidays[ $clone->format( 'Y-m-d' ) ] ) ) {
				continue; // skip NSE/BSE holiday
			}
			$added++;
		}
		return $clone;
	};
	// T+1: allotment; T+2: refund + credit; T+3: listing.
	$t1 = $add_business_days( $dt, 1 );
	$t2 = $add_business_days( $dt, 2 );
	$t3 = $add_business_days( $dt, 3 );
	$est = array(
		'allotment_date' => $row['allotment_date'] ?? null,
		'refund_date'    => $row['refund_date'] ?? null,
		'credit_date'    => $row['credit_date'] ?? null,
		'listing_date'   => $row['listing_date'] ?? null,
	);
	$est['allotment_date'] = $est['allotment_date'] ?: $t1->format( 'Y-m-d' );
	$est['refund_date']    = $est['refund_date']    ?: $t2->format( 'Y-m-d' );
	$est['credit_date']    = $est['credit_date']    ?: $t2->format( 'Y-m-d' );
	$est['listing_date']   = $est['listing_date']   ?: $t3->format( 'Y-m-d' );
	// Credit can never post-date listing.
	if ( '' !== (string) $est['listing_date'] && ( null === $est['credit_date'] || $est['credit_date'] > $est['listing_date'] ) ) {
		$est['credit_date'] = $est['listing_date'];
	}
	foreach ( $est as $k => $v ) {
		$row[ $k ] = $v;
	}
	return $row;
}

/**
 * Verify the milestone date ordering: open <= close < allotment <= refund <= credit <= listing.
 * Any field that is empty or out of order fails the check. Returns true when the chain holds.
 */
function ipob_dates_valid( $row ) {
	$open    = substr( (string) ( $row['open_date'] ?? '' ), 0, 10 );
	$close   = substr( (string) ( $row['close_date'] ?? '' ), 0, 10 );
	$allot   = substr( (string) ( $row['allotment_date'] ?? '' ), 0, 10 );
	$refund  = substr( (string) ( $row['refund_date'] ?? '' ), 0, 10 );
	$credit  = substr( (string) ( $row['credit_date'] ?? '' ), 0, 10 );
	$listing = substr( (string) ( $row['listing_date'] ?? '' ), 0, 10 );
	if ( '' === $close || ! strtotime( $close ) ) {
		return true; // no close date — nothing to validate
	}
	if ( '' !== $open && '' !== $close && strtotime( $open ) > strtotime( $close ) ) {
		return false;
	}
	if ( '' !== $close && '' !== $allot && strtotime( $close ) > strtotime( $allot ) ) {
		return false;
	}
	if ( '' !== $allot && '' !== $refund && strtotime( $allot ) > strtotime( $refund ) ) {
		return false;
	}
	if ( '' !== $refund && '' !== $credit && strtotime( $refund ) > strtotime( $credit ) ) {
		return false;
	}
	if ( '' !== $credit && '' !== $listing && strtotime( $credit ) > strtotime( $listing ) ) {
		return false;
	}
	return true;
}

/**
 * Build FAQPage JSON-LD from an array of {q, a} pairs (Part 4.9).
 * @param array $faqs Each item: ['q' => string, 'a' => string]
 * @return string Valid application/ld+json script block, or empty string if no FAQs.
 */
function ipob_hub_faq_json_ld( $faqs ) {
	$faqs = array_values( array_filter( (array) $faqs, function ( $f ) {
		return is_array( $f ) && ! empty( $f['q'] ) && ! empty( $f['a'] );
	} ) );
	if ( empty( $faqs ) ) {
		return '';
	}
	$items = array();
	foreach ( $faqs as $f ) {
		$items[] = array(
			'@type'       => 'Question',
			'name'        => (string) $f['q'],
			'acceptedAnswer' => array(
				'@type' => 'Answer',
				'text'  => (string) $f['a'],
			),
		);
	}
	$schema = array(
		'@context' => 'https://schema.org',
		'@type'    => 'FAQPage',
		'mainEntity' => $items,
	);
	return '<script type="application/ld+json">' . ( function_exists( 'wp_json_encode' ) ? wp_json_encode( $schema ) : json_encode( $schema ) ) . '</script>';
}

/**
 * Generate hub page glossary chips: for each keyword found in the company name or
 * brief, emit a linked chip to the glossary term. Returns HTML string.
 * @param string $text The text to scan for glossary terms
 * @param array  $terms Glossary terms: ['term' => 'Definition', ...]
 * @return string HTML of linked chips
 */
function ipob_hub_glossary_chips( $text, $terms ) {
	$text = (string) $text;
	if ( '' === trim( $text ) || empty( $terms ) ) {
		return '';
	}
	$found = array();
	foreach ( $terms as $term => $def ) {
		if ( strlen( $term ) < 3 ) {
			continue; // skip short terms like "CE" to avoid false matches
		}
		if ( false !== stripos( $text, $term ) ) {
			$found[] = $term;
		}
	}
	$found = array_slice( $found, 0, 5 );
	if ( empty( $found ) ) {
		return '';
	}
	$out = '<div class="ipob-hub-glossary-chips" style="margin:12px 0;">';
	$out .= '<span class="badge-teal" style="font-size:12px;">Glossary:</span> ';
	foreach ( $found as $term ) {
		$slug = sanitize_title( $term );
		$out .= '<a class="ipob-glossary-chip" href="/glossary/' . esc_attr( $slug ) . '/" style="display:inline-block; margin:4px 6px 4px 0; padding:3px 10px; background:rgba(59,130,246,.1); border-radius:12px; font-size:12px;">'
			. esc_html( $term ) . '</a>';
	}
	$out .= '</div>';
	return $out;
}

/**
 * Build a 6-step milestone timeline for the hub page (Part 4.3).
 * Steps: Bidding Opens → Bidding Closes → Allotment → Refund → Credit → Listing.
 * Uses T+1/T+2/T+2/T+3 business-day estimation when real dates are missing (via ipob_estimate_dates).
 * Steps whose date would violate the ordering chain (open <= close < allotment <= refund <= credit <= listing)
 * are omitted so the timeline never shows an impossible date.
 * @param array $row The issue row (should already have been passed through ipob_estimate_dates)
 * @return string HTML timeline
 */
function ipob_milestone_timeline( $row ) {
	$row      = is_array( $row ) ? $row : array();
	$keys     = array( 'open_date', 'close_date', 'allotment_date', 'refund_date', 'credit_date', 'listing_date' );
	$steps    = array(
		array( 'label' => 'Bidding opens',     'key' => 'open_date' ),
		array( 'label' => 'Bidding closes',   'key' => 'close_date' ),
		array( 'label' => 'Allotment',        'key' => 'allotment_date' ),
		array( 'label' => 'Refund',           'key' => 'refund_date' ),
		array( 'label' => 'Credit to demat',  'key' => 'credit_date' ),
		array( 'label' => 'Listing',          'key' => 'listing_date' ),
	);
	// Pre-compute ISO strings and timestamps.
	$resolved       = array();
	$expected_flags = array();
	foreach ( $keys as $k ) {
		$val    = substr( (string) ( $row[ $k ] ?? '' ), 0, 10 );
		$is_exp = false;
		if ( ! $val && ! empty( $row[ $k . '_expected' ] ) ) {
			$val    = substr( (string) $row[ $k . '_expected' ], 0, 10 );
			$is_exp = true;
		}
		$resolved[ $k ]       = $val ? strtotime( $val ) : false;
		$expected_flags[ $k ] = $is_exp;
	}
	// If the chain is invalid (e.g. credit > listing), walk the steps in reverse
	// order and hide any step whose date is later than a step that comes after it.
	if ( ! ipob_dates_valid( $row ) ) {
		$prev_ts = PHP_INT_MAX;
		foreach ( array_reverse( $steps ) as $s ) {
			$ts = $resolved[ $s['key'] ];
			if ( $ts ) {
				if ( $ts > $prev_ts ) {
					$resolved[ $s['key'] ] = false; // out of order — hide step
				} else {
					$prev_ts = $ts;
				}
			}
		}
	}
	$out     = '<div class="ipob-milestone-timeline" style="margin:24px 0;"><ol style="display:flex; flex-wrap:wrap; gap:12px; list-style:none; margin:0; padding:0;">';
	$has_any = false;
	foreach ( $steps as $s ) {
		$ts = $resolved[ $s['key'] ];
		if ( ! $ts ) {
			continue;
		}
		$has_any = true;
		$val     = date( 'Y-m-d', $ts );
		$label   = function_exists( 'ipob_short_date' ) ? ipob_short_date( $val ) : date( 'j M Y', $ts );
		if ( ! empty( $expected_flags[ $s['key'] ] ) ) {
			$label .= ' (Expected)';
		}
		$out    .= '<li style="flex:1 1 140px; min-width:140px; background:var(--card); border:1px solid var(--border); border-radius:8px; padding:10px; text-align:center;">
			<div style="font-size:11px; font-weight:700; color:var(--muted-foreground); text-transform:uppercase;">' . esc_html( $s['label'] ) . '</div>
			<div style="font-size:14px; font-weight:600; margin-top:4px;">' . esc_html( $label ) . '</div>
		</li>';
	}
	if ( ! $has_any ) {
		$out .= '<li style="font-size:14px; color:var(--muted-foreground);">Dates will appear here once the company announces them.</li>';
	}
	$out .= '</ol></div>';
	return $out;
}

/**
 * The hero pill: "Top Market Story" unless the hero post is filed under IPO Guides, in which case the
 * primary-category badge (linked) takes its place. One helper, so the template carries no rule.
 */
function ipob_hero_badge( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : get_the_ID();
	$cat     = ipob_get_primary_category( $post_id );

	if ( $cat && ! empty( $cat->slug ) && 'ipo-guides' === $cat->slug ) {
		return ipob_primary_category_badge( $post_id, 'badge-teal', 'IPO Guides' );
	}

	// A7: Top IPO Story when category is IPO/SEBI/RHP/DRHP, Top Market Story for market-wide
	$is_ipo_topic = false;
	if ( $cat ) {
		$cat_name = strtolower( (string) $cat->name );
		$cat_slug = strtolower( (string) $cat->slug );
		if ( preg_match( '/\b(ipo|sebi|rhp|drhp)\b/', $cat_name ) || preg_match( '/(ipo|sebi|rhp|drhp)/', $cat_slug ) ) {
			$is_ipo_topic = true;
		}
	}
	if ( ! $is_ipo_topic ) {
		$post_cats = get_the_category( $post_id );
		if ( is_array( $post_cats ) ) {
			foreach ( $post_cats as $pc ) {
				$pc_name = strtolower( (string) $pc->name );
				$pc_slug = strtolower( (string) $pc->slug );
				if ( preg_match( '/\b(ipo|sebi|rhp|drhp)\b/', $pc_name ) || preg_match( '/(ipo|sebi|rhp|drhp)/', $pc_slug ) ) {
					$is_ipo_topic = true;
					break;
				}
			}
		}
	}

	if ( $is_ipo_topic ) {
		return '<span class="badge-teal">⭐ Top IPO Story</span>';
	}

	return '<span class="badge-teal">⭐ Top Market Story</span>';
}

/** Cards reserve a thumbnail slot; images stay off until this filter returns true (N9, 4.0.6). */
function ipob_card_images_enabled() {
	return (bool) apply_filters( 'ipob_show_card_images', true );   // 4.0.7: on by default
}

/**
 * The image a card shows (4.0.7): the featured image, else the FIRST usable <img> in the post content.
 * Cached in `_ipob_thumb_src` and cleared on save_post, so listing pages never parse content per view.
 *
 * Skipped: images under 100 px, `data:`/`blob:` URIs, SVG and GIF (usually emoji), and any URL on a
 * different host - third-party images are never hotlinked.
 *
 * @return array{url:string,width:int,height:int,alt:string,srcset:string,sizes:string,id:int}|null
 */
function ipob_card_thumbnail( $post_id = 0, $size = 'medium_large' ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	if ( ! $post_id ) {
		return null;
	}

	$cached = get_post_meta( $post_id, '_ipob_thumb_src', true );
	if ( is_array( $cached ) && ! empty( $cached['url'] ) ) {
		return $cached;
	}

	$thumb = null;

	$featured_id = (int) get_post_thumbnail_id( $post_id );
	if ( $featured_id ) {
		$thumb = ipob_thumb_from_attachment( $featured_id, $size, $post_id );
	}

	if ( ! $thumb ) {
		$post = get_post( $post_id );
		$src  = ( $post && ! empty( $post->post_content ) ) ? ipob_first_content_image( (string) $post->post_content ) : '';
		if ( '' !== $src ) {
			$attachment_id = (int) attachment_url_to_postid( $src );
			$thumb         = $attachment_id
				? ipob_thumb_from_attachment( $attachment_id, $size, $post_id )
				: array( 'url' => $src, 'width' => 0, 'height' => 0, 'alt' => '', 'srcset' => '', 'sizes' => '', 'id' => 0 );
		}
	}

	if ( $thumb ) {
		update_post_meta( $post_id, '_ipob_thumb_src', $thumb );
		return apply_filters( 'ipob_card_thumbnail', $thumb, $post_id );
	}

	return null;
}

/** Thumbnail array from an attachment, with srcset/sizes when WordPress can supply them. */
function ipob_thumb_from_attachment( $attachment_id, $size, $post_id ) {
	$src = wp_get_attachment_image_src( $attachment_id, $size );
	if ( ! $src || empty( $src[0] ) ) {
		return null;
	}
	$srcset = wp_get_attachment_image_srcset( $attachment_id, $size );
	$sizes  = wp_get_attachment_image_sizes( $attachment_id, $size );
	$alt    = (string) get_post_meta( $attachment_id, '_wp_attachment_image_alt', true );
	if ( '' === $alt ) {
		$alt = (string) get_the_title( $post_id );
	}
	return array(
		'url'    => (string) $src[0],
		'width'  => (int) ( $src[1] ?? 0 ),
		'height' => (int) ( $src[2] ?? 0 ),
		'alt'    => $alt,
		'srcset' => $srcset ? (string) $srcset : '',
		'sizes'  => $sizes ? (string) $sizes : '',
		'id'     => (int) $attachment_id,
	);
}

/** The first <img src> in a post body that passes the rules; '' when there is none. */
function ipob_first_content_image( $html ) {
	$html = (string) $html;
	if ( '' === trim( $html ) || false === stripos( $html, '<img' ) ) {
		return '';
	}

	if ( class_exists( 'DOMDocument' ) ) {
		$doc  = new DOMDocument();
		$prev = libxml_use_internal_errors( true );
		$doc->loadHTML( '<?xml encoding="utf-8" ?><div>' . $html . '</div>', LIBXML_NOWARNING | LIBXML_NOERROR );
		libxml_clear_errors();
		libxml_use_internal_errors( $prev );
		foreach ( $doc->getElementsByTagName( 'img' ) as $img ) {
			$candidate = ipob_usable_image_src(
				(string) $img->getAttribute( 'src' ),
				(string) $img->getAttribute( 'width' ),
				(string) $img->getAttribute( 'height' )
			);
			if ( '' !== $candidate ) {
				return $candidate;
			}
		}
		return '';
	}

	if ( preg_match_all( '/<img\b[^>]*>/i', $html, $m ) ) {
		foreach ( $m[0] as $tag ) {
			preg_match( '/\bsrc\s*=\s*["\']([^"\']+)["\']/i', $tag, $sm );
			preg_match( '/\bwidth\s*=\s*["\']?(\d+)/i', $tag, $wm );
			$candidate = ipob_usable_image_src( $sm[1] ?? '', $wm[1] ?? '', '' );
			if ( '' !== $candidate ) {
				return $candidate;
			}
		}
	}
	return '';
}

/** '' unless the URL is a real same-site image that is not a tracking pixel, SVG, GIF, data: URI or emoji. */
function ipob_usable_image_src( $src, $width = '', $height = '' ) {
	$src = trim( (string) $src );
	if ( '' === $src || 0 === stripos( $src, 'data:' ) || 0 === stripos( $src, 'blob:' ) ) {
		return '';
	}
	if ( '' !== (string) $width && (int) $width > 0 && (int) $width < 100 ) {
		return '';
	}
	if ( '' !== (string) $height && (int) $height > 0 && (int) $height < 100 ) {
		return '';
	}
	$path = strtolower( (string) wp_parse_url( $src, PHP_URL_PATH ) );
	if ( preg_match( '/\.(svg|gif)$/', $path ) ) {
		return '';
	}
	if ( preg_match( '/emoji|wp-smiley/i', $src ) ) {
		return '';
	}
	$host = strtolower( (string) wp_parse_url( $src, PHP_URL_HOST ) );
	if ( '' === $host ) {
		return $src;
	}
	$home = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	if ( '' !== $home && $host !== $home && 'www.' . $home !== $host && $home !== 'www.' . $host ) {
		return '';
	}
	return $src;
}

/**
 * Detect a generic/placeholder chart image (Part 6.3).
 * Returns true if the src or alt matches a known placeholder pattern.
 */
function ipob_is_placeholder_image( $src, $alt = '' ) {
	$src = (string) $src;
	$alt = (string) $alt;
	$text = strtolower( $src . ' ' . $alt );
	$patterns = array(
		'placeholder',
		'default-chart',
		'generic-chart',
		'chart-placeholder',
		'no-image',
		'stock-chart-default',
		'blank-chart',
		'dummy-chart',
		'default-image',
		'noimage',
	);
	foreach ( $patterns as $p ) {
		if ( false !== strpos( $text, $p ) ) {
			return true;
		}
	}
	return false;
}

/** Drop the cached thumbnail when a post changes, so a new first image is picked up. */
add_action( 'save_post', function ( $post_id ) {
	delete_post_meta( $post_id, '_ipob_thumb_src' );
}, 10, 1 );

/**
 * The media block at the top of a card: the image when there is one, and NOTHING when there is not -
 * an empty grey box is worse than no box.
 */
function ipob_card_media( $post_id = 0, $size = 'medium_large', $eager = false ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	if ( ! ipob_card_images_enabled() ) {
		return '';
	}

	$thumb = ipob_card_thumbnail( $post_id, $size );
	if ( ! $thumb ) {
		return '';
	}

	$attrs = ' class="card-media-img" loading="' . ( $eager ? 'eager' : 'lazy' ) . '" decoding="async"';
	if ( ! empty( $thumb['width'] ) && ! empty( $thumb['height'] ) ) {
		$attrs .= ' width="' . (int) $thumb['width'] . '" height="' . (int) $thumb['height'] . '"';
	}
	if ( ! empty( $thumb['srcset'] ) ) {
		$attrs .= ' srcset="' . esc_attr( $thumb['srcset'] ) . '"';
	}
	$attrs .= ' sizes="' . esc_attr( ! empty( $thumb['sizes'] ) ? $thumb['sizes'] : '(max-width: 640px) 100vw, 360px' ) . '"';
	$attrs .= ' alt="' . esc_attr( $thumb['alt'] ) . '"';

	return '<a class="card-media" href="' . esc_url( get_permalink( $post_id ) ) . '" tabindex="-1" aria-hidden="true">'
		. '<img src="' . esc_url( $thumb['url'] ) . '"' . $attrs . '>'
		. '</a>';
}

function ipob_get_primary_category( $post_id ) {
	$post_id = (int) $post_id;
	if ( $post_id <= 0 ) {
		return null;
	}

	// AIOSEO: primary term lives on aioseo()->standalone->primaryTerm (Pro feature;
	// the Lite class exists but always returns false). Verified in AIOSEO 5.0.4 source:
	// app/Common/Standalone/PrimaryTerm.php:56 and app/Common/Standalone/Standalone.php:126.
	// Guarded three ways so a plugin change can never fatal the home page.
	if ( function_exists( 'aioseo' ) ) {
		try {
			$aioseo = aioseo();
			if (
				$aioseo
				&& isset( $aioseo->standalone )
				&& isset( $aioseo->standalone->primaryTerm )
				&& method_exists( $aioseo->standalone->primaryTerm, 'getPrimaryTerm' )
			) {
				$term = $aioseo->standalone->primaryTerm->getPrimaryTerm( $post_id, 'category' );
				if ( $term && ! is_wp_error( $term ) && isset( $term->term_id ) ) {
					return $term;
				}
			}
		} catch ( \Throwable $e ) {
			// AIOSEO unavailable or its API changed - fall through to the next source.
			unset( $e );
		}
	}

	// Yoast: WPSEO_Primary_Term is a class, not a function.
	if ( class_exists( 'WPSEO_Primary_Term' ) ) {
		try {
			$primary = new WPSEO_Primary_Term( 'category', $post_id );
			$term_id = $primary->get_primary_term();
			if ( $term_id ) {
				$term = get_term( $term_id, 'category' );
				if ( $term && ! is_wp_error( $term ) && isset( $term->term_id ) ) {
					return $term;
				}
			}
		} catch ( \Throwable $e ) {
			unset( $e );
		}
	}

	$cats = get_the_category( $post_id );
	if ( empty( $cats ) || ! is_array( $cats ) ) {
		return null;
	}

	usort( $cats, function( $a, $b ) {
		return strcmp( $a->name, $b->name );
	} );

	foreach ( $cats as $cat ) {
		if ( 'uncategorized' === $cat->slug || 1 === (int) $cat->term_id ) {
			continue;
		}
		return $cat;
	}

	return null;
}

/** ---------- Search Robots: Noindex, Follow on Search Pages ---------- */
add_filter( 'wp_robots', 'ipob_search_robots_noindex' );
function ipob_search_robots_noindex( $robots ) {
	if ( is_search() ) {
		$robots['noindex'] = true;
		$robots['follow']  = true;
	}
	return $robots;
}

add_action( 'wp_head', 'ipob_search_meta_robots_tag', 1 );
function ipob_search_meta_robots_tag() {
	if ( is_search() ) {
		echo '<meta name="robots" content="noindex, follow" />' . "\n";
	}
}

/** ---------- 301 Redirects: Fix Legacy 404s and Consolidate Categories ---------- */
add_action( 'template_redirect', 'ipob_seo_redirects', 1 );
function ipob_seo_redirects() {
	if ( is_admin() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}

	$uri = isset( $_SERVER['REQUEST_URI'] ) ? untrailingslashit( strtok( $_SERVER['REQUEST_URI'], '?' ) ) : '';
	if ( empty( $uri ) ) {
		return;
	}

	$redirects = array(
		'/subscription'        => '/category/subscription-update/',
		'/listings'            => '/listed-ipos/',
		'/results'             => '/category/financial-results/',
		'/financial-results'   => '/category/financial-results/',
		'/about-us-2'          => '/about-us/',
		'/contact-us-2'        => '/contact-us/',
		'/category/gmp-update' => '/category/gmp-updates/',
	);

	if ( isset( $redirects[ $uri ] ) ) {
		wp_safe_redirect( home_url( $redirects[ $uri ] ), 301 );
		exit;
	}
}

/** ---------- Guaranteed Template Include Filter for Dedicated Pages & Aliases ---------- */
add_filter( 'template_include', 'ipob_v4_template_include' );
function ipob_v4_template_include( $template ) {
	if ( is_admin() ) {
		return $template;
	}

	if ( is_page( 'upcoming-ipos' ) ) {
		$tpl = locate_template( array( 'page-upcoming-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'ipo-calendar' ) ) {
		$tpl = locate_template( array( 'page-ipo-calendar.php', 'page-upcoming-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'open-ipos' ) ) {
		$tpl = locate_template( array( 'page-open-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'subscription-tracker' ) ) {
		$tpl = locate_template( array( 'page-subscription-tracker.php', 'page-open-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'listed-ipos' ) ) {
		$tpl = locate_template( array( 'page-listed-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'recently-closed-ipos' ) ) {
		$tpl = locate_template( array( 'page-recently-closed-ipos.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'gmp-updates' ) ) {
		$tpl = locate_template( array( 'page-gmp-updates.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'gmp-tracker' ) ) {
		$tpl = locate_template( array( 'page-gmp-tracker.php', 'page-gmp-updates.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'check-allotment' ) ) {
		$tpl = locate_template( array( 'page-check-allotment.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'listing-performance' ) ) {
		$tpl = locate_template( array( 'page-listing-performance.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'market-data' ) ) {
		$tpl = locate_template( array( 'page-market-data.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'indian-indices' ) ) {
		$tpl = locate_template( array( 'page-indian-indices.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'global-indices' ) ) {
		$tpl = locate_template( array( 'page-global-indices.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}
	if ( is_page( 'cryptocurrencies' ) ) {
		$tpl = locate_template( array( 'page-cryptocurrencies.php' ) );
		if ( ! empty( $tpl ) ) return $tpl;
	}

	return $template;
}

/** ---------- Auto-create detail pages on theme switch ---------- */
add_action( 'after_switch_theme', 'ipob_create_ipo_detail_pages' );
function ipob_create_ipo_detail_pages() {
	$pages = array(
		'upcoming-ipos'       => 'Upcoming IPOs',
		'open-ipos'           => 'Open IPOs',
		'gmp-updates'         => 'IPO GMP Updates',
		'listed-ipos'         => 'Recently Listed IPOs',
		'recently-closed-ipos' => 'Recently Closed IPOs',
		'listing-performance' => 'IPO Listing Performance & Post-Listing Returns',
		'global-indices'      => 'Global Indices',
		'cryptocurrencies'    => 'Cryptocurrencies',
		'market-data'         => 'Market Data',
		'check-allotment'     => 'Check Allotment Status',
		'indian-indices'      => 'Indian Indices',
	);
	foreach ( $pages as $slug => $title ) {
		if ( ! get_page_by_path( $slug ) ) {
			wp_insert_post( array(
				'post_type'    => 'page',
				'post_title'   => $title,
				'post_name'    => $slug,
				'post_content' => '',
				'post_status'  => 'publish',
			) );
		}
	}
}

/**
 * OpenGraph & Twitter Image Integration with SEO plugins (ORDERS_2330, rc12 Item 5).
 * When AIOSEO is active, hook aioseo_facebook_tags and aioseo_twitter_tags to supply
 * the featured image or category placeholder image if AIOSEO has not set one.
 * If an SEO plugin is present, the theme NEVER outputs its own meta tags to prevent duplicates.
 * Only if NO SEO plugin is detected does the wp_head fail-safe emit og:image and twitter:image.
 */
add_filter( 'aioseo_facebook_tags', function( $facebookTags ) {
	if ( ! is_array( $facebookTags ) ) {
		$facebookTags = array();
	}
	if ( empty( $facebookTags['og:image'] ) ) {
		$img = '';
		if ( is_singular() ) {
			// 4.0.7: featured image first, then the first image in the post - same helper as the cards.
			$thumb = ipob_card_thumbnail( get_the_ID(), 'large' );
			$img   = $thumb ? $thumb['url'] : '';
		}
		if ( empty( $img ) && is_singular() && function_exists( 'ipob_get_category_placeholder_url' ) ) {
			$img = ipob_get_category_placeholder_url( get_the_ID() );
		}
		if ( empty( $img ) ) {
			$img = get_template_directory_uri() . '/assets/logo-full.webp';
		}
		if ( ! empty( $img ) ) {
			$facebookTags['og:image']            = esc_url_raw( $img );
			$facebookTags['og:image:secure_url'] = esc_url_raw( $img );
			$facebookTags['og:image:width']      = '1200';
			$facebookTags['og:image:height']     = '675';
		}
	}
	return $facebookTags;
} );

add_filter( 'aioseo_twitter_tags', function( $twitterTags ) {
	if ( ! is_array( $twitterTags ) ) {
		$twitterTags = array();
	}
	if ( empty( $twitterTags['twitter:image'] ) ) {
		$img = '';
		if ( is_singular() ) {
			// 4.0.7: featured image first, then the first image in the post - same helper as the cards.
			$thumb = ipob_card_thumbnail( get_the_ID(), 'large' );
			$img   = $thumb ? $thumb['url'] : '';
		}
		if ( empty( $img ) && is_singular() && function_exists( 'ipob_get_category_placeholder_url' ) ) {
			$img = ipob_get_category_placeholder_url( get_the_ID() );
		}
		if ( empty( $img ) ) {
			$img = get_template_directory_uri() . '/assets/logo-full.webp';
		}
		if ( ! empty( $img ) ) {
			$twitterTags['twitter:image'] = esc_url_raw( $img );
			$twitterTags['twitter:card']  = 'summary_large_image';
		}
	}
	return $twitterTags;
} );

add_action( 'wp_head', function() {
	static $emitted = false;
	if ( $emitted ) {
		return;
	}
	// Do NOT output duplicate tags if any recognized SEO plugin is active.
	// AIOSEO, Yoast, Rank Math, SEOPress, Jetpack handle meta tags.
	if ( defined( 'AIOSEO_VERSION' ) || function_exists( 'aioseo' ) || defined( 'WPSEO_VERSION' ) || function_exists( 'rank_math' ) ) {
		return;
	}
	$og_img = '';
	if ( is_singular() ) {
		$thumb  = ipob_card_thumbnail( get_the_ID(), 'large' );
		$og_img = $thumb ? $thumb['url'] : '';
	}
	if ( empty( $og_img ) && is_singular() && function_exists( 'ipob_get_category_placeholder_url' ) ) {
		$og_img = ipob_get_category_placeholder_url( get_the_ID() );
	}
	if ( empty( $og_img ) ) {
		$og_img = get_template_directory_uri() . '/assets/logo-full.webp';
	}
	echo '<meta property="og:image" content="' . esc_url( $og_img ) . '" />' . "\n";
	echo '<meta name="twitter:image" content="' . esc_url( $og_img ) . '" />' . "\n";
	echo '<meta name="twitter:card" content="summary_large_image" />' . "\n";
	$emitted = true;
}, 99 );

/**
 * Return neutral category placeholder image URL based on post categories (rc12 Item 3).
 */
function ipob_get_category_placeholder_url( $post_id ) {
	$categories = get_the_category( $post_id );
	$slugs = '';
	if ( ! empty( $categories ) && is_array( $categories ) ) {
		foreach ( $categories as $cat ) {
			$slugs .= ' ' . strtolower( $cat->slug ) . ' ' . strtolower( $cat->name );
		}
	}
	$theme_url = get_template_directory_uri();

	if ( strpos( $slugs, 'guide' ) !== false || strpos( $slugs, 'education' ) !== false ) {
		return $theme_url . '/assets/images/category-guides.svg';
	}
	if ( strpos( $slugs, 'analysis' ) !== false || strpos( $slugs, 'market' ) !== false || strpos( $slugs, 'insight' ) !== false ) {
		return $theme_url . '/assets/images/category-market-analysis.svg';
	}
	if ( strpos( $slugs, 'upcoming' ) !== false || strpos( $slugs, 'mainboard' ) !== false || strpos( $slugs, 'sme' ) !== false ) {
		return $theme_url . '/assets/images/category-upcoming-ipos.svg';
	}
	if ( strpos( $slugs, 'gmp' ) !== false || strpos( $slugs, 'premium' ) !== false || strpos( $slugs, 'grey' ) !== false ) {
		return $theme_url . '/assets/images/category-gmp-updates.svg';
	}

	return $theme_url . '/assets/images/category-default.svg';
}

/**
 * Return neutral category placeholder image HTML element.
 */
function ipob_get_category_placeholder_html( $post_id, $class = 'post-card-thumb' ) {
	$placeholder_url = ipob_get_category_placeholder_url( $post_id );
	$title = esc_attr( get_the_title( $post_id ) );
	return sprintf(
		'<img src="%s" class="%s ipob-cat-placeholder" alt="%s" loading="lazy" width="600" height="338" />',
		esc_url( $placeholder_url ),
		esc_attr( $class ),
		$title
	);
}

/**
 * Safe post thumbnail retriever for Theme v4 (rc12).
 * Ensures company-labelled thumbnails are never rendered on unrelated posts.
 * If a post has no valid matching image or thumbnail, falls back to neutral category placeholder.
 */
function ipob_get_safe_post_thumbnail_html( $post_id, $size = 'medium_large', $class = 'post-card-thumb' ) {
	if ( ! has_post_thumbnail( $post_id ) ) {
		return ipob_get_category_placeholder_html( $post_id, $class );
	}

	$thumb_id = get_post_thumbnail_id( $post_id );
	if ( ! $thumb_id ) {
		return ipob_get_category_placeholder_html( $post_id, $class );
	}

	$post = get_post( $post_id );
	if ( ! $post ) {
		return ipob_get_category_placeholder_html( $post_id, $class );
	}

	$post_title = strtolower( $post->post_title );
	$post_slug  = strtolower( $post->post_name );

	// Retrieve image metadata and filename
	$attached_file = strtolower( (string) get_post_meta( $thumb_id, '_wp_attached_file', true ) );
	$thumb_post    = get_post( $thumb_id );
	$thumb_title   = $thumb_post ? strtolower( $thumb_post->post_title ) : '';
	$thumb_alt     = strtolower( (string) get_post_meta( $thumb_id, '_wp_attachment_image_alt', true ) );

	$company_rules = array(
		'black opal'        => 'black-opal',
		'cremica'           => 'cremica',
		'tata capital'      => 'tata-capital',
		'ather energy'      => 'ather',
		'ntpc green'        => 'ntpc',
		'swiggy'            => 'swiggy',
		'hyundai'           => 'hyundai',
		'bajaj housing'     => 'bajaj-housing',
		'waaree'            => 'waaree',
		'bonfiglioli'       => 'bonfiglioli',
		'zetwerk'           => 'zetwerk',
		'paras healthcare'  => 'paras',
		'coreweave'         => 'coreweave',
		'rainbow childrens' => 'rainbow',
	);

	foreach ( $company_rules as $company_name => $company_slug ) {
		$img_matches_company = ( strpos( $attached_file, $company_slug ) !== false || strpos( $thumb_title, $company_name ) !== false || strpos( $thumb_alt, $company_name ) !== false );
		if ( $img_matches_company ) {
			// This image is company-labelled. It MUST ONLY appear on posts about this company.
			$post_matches_company = ( strpos( $post_title, $company_name ) !== false || strpos( $post_title, $company_slug ) !== false || strpos( $post_slug, $company_slug ) !== false );
			if ( ! $post_matches_company ) {
				// Mismatch: reject company-labelled image on unrelated post, fall back to neutral category placeholder!
				return ipob_get_category_placeholder_html( $post_id, $class );
			}
		}
	}

	$html = get_the_post_thumbnail( $post_id, $size, array(
		'class'   => $class,
		'loading' => 'eager',
		'alt'     => esc_attr( get_the_title( $post_id ) ),
	) );

	if ( ! empty( $html ) ) {
		return $html;
	}

	return ipob_get_category_placeholder_html( $post_id, $class );
}

/**
 * Native contact form shortcode [ipob_contact_form] for Theme v4 (rc13).
 * Provides clean contact form with honeypot spam protection, nonce verification,
 * 5 submissions/hour rate limiting (REMOTE_ADDR hash), consent notice, and clean typography.
 */
function ipob_render_contact_form_shortcode() {
	ob_start();
	?>
	<div class="ipob-contact-card">
		<form class="ipob-contact-form" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>" method="post">
			<input type="hidden" name="action" value="ipob_contact_submit">
			<?php wp_nonce_field( 'ipob_contact_submit', 'ipob_contact_nonce' ); ?>
			<div style="position:absolute;left:-9999px;" aria-hidden="true">
				<label>Leave this field empty<input type="text" name="ipob_contact_website" tabindex="-1" autocomplete="off"></label>
			</div>
			<div class="ipob-form-row">
				<label for="ipob-contact-name"><?php esc_html_e( 'Name', 'ipobulletin' ); ?></label>
				<input type="text" id="ipob-contact-name" name="ipob_contact_name" class="ipob-input" placeholder="Your full name" required>
			</div>
			<div class="ipob-form-row">
				<label for="ipob-contact-email"><?php esc_html_e( 'Email', 'ipobulletin' ); ?></label>
				<input type="email" id="ipob-contact-email" name="ipob_contact_email" class="ipob-input" placeholder="name@example.com" required>
			</div>
			<div class="ipob-form-row">
				<label for="ipob-contact-message"><?php esc_html_e( 'Message', 'ipobulletin' ); ?></label>
				<textarea id="ipob-contact-message" name="ipob_contact_message" class="ipob-textarea" rows="5" placeholder="How can we help you?" required></textarea>
			</div>
			<div class="ipob-contact-consent">
				<p><?php printf( esc_html__( 'We use your details only to reply. See %s.', 'ipobulletin' ), '<a href="' . esc_url( home_url( '/privacy-policy/' ) ) . '" class="ipob-privacy-link">' . esc_html__( 'Privacy Policy', 'ipobulletin' ) . '</a>' ); ?></p>
			</div>
			<button type="submit" class="btn btn-primary ipob-contact-submit-btn"><?php esc_html_e( 'Send message', 'ipobulletin' ); ?></button>
			<?php if ( isset( $_GET['contact'] ) ) : ?>
				<?php if ( $_GET['contact'] === '1' ) : ?>
					<div class="ipob-contact-alert is-success" role="alert">
						<?php esc_html_e( 'Thanks — your message has been sent. We\'ll get back to you soon.', 'ipobulletin' ); ?>
					</div>
				<?php elseif ( $_GET['contact'] === 'rate_limit' ) : ?>
					<div class="ipob-contact-alert is-error" role="alert">
						<?php esc_html_e( 'Too many messages sent. Please wait an hour before submitting again.', 'ipobulletin' ); ?>
					</div>
				<?php else : ?>
					<div class="ipob-contact-alert is-error" role="alert">
						<?php esc_html_e( 'Something went wrong — please fill in all fields with a valid email.', 'ipobulletin' ); ?>
					</div>
				<?php endif; ?>
			<?php endif; ?>
		</form>
	</div>
	<?php
	return ob_get_clean();
}
add_shortcode( 'ipob_contact_form', 'ipob_render_contact_form_shortcode' );

/**
 * Handle contact form submission for Theme v4 (rc13).
 * Verifies nonce, checks honeypot, applies 5/hour rate limit per IP hash (REMOTE_ADDR),
 * and delivers email to editorial desk (contact@ipobulletin.com with Cc to profrajverma@gmail.com, raj@ipobulletin.com).
 */
function ipob_handle_contact_submit() {
	$redirect = wp_get_referer() ? wp_get_referer() : home_url( '/' );

	// Nonce & honeypot verification
	if (
		! isset( $_POST['ipob_contact_nonce'] ) || ! wp_verify_nonce( $_POST['ipob_contact_nonce'], 'ipob_contact_submit' )
		|| ! empty( $_POST['ipob_contact_website'] ) // honeypot tripped
	) {
		wp_safe_redirect( add_query_arg( 'contact', '0', $redirect ) );
		exit;
	}

	// Rate limiting: 5 submissions per IP-hash per hour (REMOTE_ADDR only)
	$ip = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
	$ip_hash = 'ipob_cf_' . md5( $ip );
	$rate_count = (int) get_transient( $ip_hash );
	if ( $rate_count >= 5 ) {
		wp_safe_redirect( add_query_arg( 'contact', 'rate_limit', $redirect ) );
		exit;
	}

	$name    = isset( $_POST['ipob_contact_name'] ) ? sanitize_text_field( wp_unslash( $_POST['ipob_contact_name'] ) ) : '';
	$email   = isset( $_POST['ipob_contact_email'] ) ? sanitize_email( wp_unslash( $_POST['ipob_contact_email'] ) ) : '';
	$message = isset( $_POST['ipob_contact_message'] ) ? sanitize_textarea_field( wp_unslash( $_POST['ipob_contact_message'] ) ) : '';

	if ( $name && is_email( $email ) && $message ) {
		// Increment rate limit counter (expires in 1 hour)
		set_transient( $ip_hash, $rate_count + 1, HOUR_IN_SECONDS );

		$to      = 'contact@ipobulletin.com';
		$subject = sprintf( '[%s] New contact form message from %s', get_bloginfo( 'name' ), $name );
		$body    = "Name: {$name}\nEmail: {$email}\n\nMessage:\n{$message}";
		$headers = array(
			'Reply-To: ' . $name . ' <' . $email . '>',
			'Cc: profrajverma@gmail.com, raj@ipobulletin.com',
		);
		wp_mail( $to, $subject, $body, $headers );
		wp_safe_redirect( add_query_arg( 'contact', '1', $redirect ) );
		exit;
	}

	wp_safe_redirect( add_query_arg( 'contact', '0', $redirect ) );
	exit;
}
add_action( 'admin_post_ipob_contact_submit', 'ipob_handle_contact_submit' );
add_action( 'admin_post_nopriv_ipob_contact_submit', 'ipob_handle_contact_submit' );

/**
 * A field is "filled" only when it carries real information: "", null, 0 and "0" are not filled (MASTER Part 0b).
 * A zero GMP with a fresh timestamp is still a real quote, which is why gmp_updated is checked separately.
 */
function ipob_field_filled( $value ) {
	if ( null === $value ) {
		return false;
	}
	if ( is_string( $value ) ) {
		$value = trim( $value );
		return '' !== $value && '0' !== $value;
	}
	return 0.0 !== (float) $value;
}

/**
 * Field-level merge (MASTER Part 0b): an empty value NEVER replaces a filled one, and the caller's order is the
 * per-field priority. Used by the snapshot, so cards, hubs, lists and emails all read the same winner.
 */
function ipob_merge_fields( $base, $incoming, $fields ) {
	foreach ( $fields as $field ) {
		$current = $base[ $field ] ?? null;
		$next    = $incoming[ $field ] ?? null;
		if ( 'gmp' === $field ) {
			// GMP is the one field where 0 is information: a zero quote with a timestamp means the premium is
			// gone, which is different from "no quote seen yet".
			$has_quote = array_key_exists( 'gmp', $incoming ) && null !== $next && '' !== $next
				&& ( 0.0 !== (float) $next || ! empty( $incoming['gmp_updated'] ) );
			if ( $has_quote && ! ipob_field_filled( $current ) ) {
				$base['gmp'] = $next;
			}
			continue;
		}
		if ( ! ipob_field_filled( $current ) && ipob_field_filled( $next ) ) {
			$base[ $field ] = $next;
		}
	}
	if ( isset( $incoming['gmp_updated'] ) && ipob_field_filled( $incoming['gmp_updated'] ) && empty( $base['gmp_updated'] ) ) {
		$base['gmp_updated'] = $incoming['gmp_updated'];
	}
	return $base;
}

/** GMP history for a hub, from our own stored rows (option ipob_gmp_history). */
function ipob_gmp_history( $slug, $limit = 30 ) {
	$all  = (array) get_option( 'ipob_gmp_history', array() );
	$key  = sanitize_title( preg_replace( '/-ipo$/', '', (string) $slug ) );
	$rows = (array) ( $all[ $key ] ?? array() );
	// N26: A zero with no real quote must not be a history row; hide zero/empty quotes
	$filtered = array_values( array_filter( $rows, function( $r ) {
		$val = is_array( $r ) ? ( $r['gmp'] ?? $r['price'] ?? null ) : $r;
		if ( null === $val || '' === $val ) {
			return false;
		}
		$clean = str_replace( array( '₹', ',', ' ' ), '', (string) $val );
		return (float) $clean > 0;
	} ) );
	return array_slice( $filtered, -$limit );
}

/** "What will it cost me?" - three applications from the lot size and the upper band. */
function ipob_lot_costs( $lot, $band ) {
	$lot = (int) $lot;
	if ( $lot <= 0 || ! preg_match( '/(\d+(?:\.\d+)?)\s*$/', str_replace( ',', '', (string) $band ), $m ) ) {
		return array();
	}
	$price = (float) $m[1];
	$out   = array( array( 'Retail (1 lot)', 1 ) );
	// SEBI ICDR: sNII applies above Rs 2 lakh, bNII above Rs 10 lakh - show the smallest whole number of lots
	foreach ( array( 'S-HNI (Rs 2 lakh+)' => 200000, 'B-HNI (Rs 10 lakh+)' => 1000000 ) as $label => $floor ) {
		$lots = (int) ceil( $floor / ( $lot * $price ) );
		$out[] = array( $label, max( 2, $lots ) );
	}
	$rows = array();
	foreach ( $out as $r ) {
		$shares = $r[1] * $lot;
		$rows[] = array( 'label' => $r[0], 'lots' => $r[1], 'shares' => $shares, 'amount' => $shares * $price );
	}
	return $rows;
}

/** Inline SVG sparkline for GMP history - no JS, no library, no third-party request. */
function ipob_gmp_sparkline( $history, $width = 320, $height = 60 ) {
	$values = array();
	foreach ( $history as $row ) {
		if ( isset( $row['gmp'] ) && '' !== (string) $row['gmp'] ) {
			$values[] = (float) $row['gmp'];
		}
	}
	if ( count( $values ) < 2 ) {
		return '';
	}
	$min = min( $values );
	$max = max( $values );
	$span = ( $max - $min ) ?: 1;
	$step = $width / ( count( $values ) - 1 );
	$pts  = array();
	foreach ( $values as $i => $v ) {
		$pts[] = round( $i * $step, 1 ) . ',' . round( $height - ( ( $v - $min ) / $span ) * ( $height - 8 ) - 4, 1 );
	}
	return '<svg viewBox="0 0 ' . $width . ' ' . $height . '" width="100%" height="' . $height . '" role="img" aria-label="GMP history, ' . count( $values ) . ' days" style="max-width:100%;">'
		. '<polyline fill="none" stroke="var(--brand-accent, #3b82f6)" stroke-width="2" points="' . esc_attr( implode( ' ', $pts ) ) . '"></polyline></svg>';
}

/**
 * Pages the new IA needs, created once and never overwriting an existing page (Part 4).
 */
add_action( 'init', function () {
	if ( get_option( 'ipob_pages_version' ) === '2026-10-24-1' ) {
		return;
	}
	$pages = array(
		'recently-closed-ipos' => array( 'Recently Closed IPOs', 'IPOs that closed in the last 30 days, with allotment and listing dates.' ),
	);
	foreach ( $pages as $slug => $meta ) {
		if ( get_page_by_path( $slug ) ) {
			continue;
		}
		wp_insert_post( array(
			'post_type'   => 'page',
			'post_status' => 'publish',
			'post_name'   => $slug,
			'post_title'  => $meta[0],
			'post_excerpt'=> $meta[1],
		) );
	}
	update_option( 'ipob_pages_version', '2026-10-24-1', false );
}, 20 );

/**
 * ONE list for every issue page (Part R2 / Z1 / Z2). The merged snapshot plus the pushed bridge rows, deduped by
 * normalised name, each carrying a hub URL and a status from the single status function. No page table may come
 * from anywhere else, so the counter can never disagree with the rows.
 */
function ipob_all_issues() {
	$rows = array();
	if ( class_exists( 'IPOB_Data' ) && method_exists( 'IPOB_Data', 'get_merged_snapshot' ) ) {
		$rows = (array) IPOB_Data::get_merged_snapshot();
	}
	// the bridge rows the snapshot did not carry (a source the snapshot can miss)
	if ( function_exists( 'ipob_ipoguru_rows' ) ) {
		$push = ipob_ipoguru_rows();
		foreach ( (array) $push['rows'] as $row ) {
			$rows[] = $row;
		}
	}
	$by_key = array();
	foreach ( $rows as $row ) {
		if ( ! is_array( $row ) || empty( $row['name'] ) ) {
			continue;
		}
		$key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $row['name'] ) : strtolower( (string) $row['name'] );
		$by_key[ $key ] = isset( $by_key[ $key ] )
			? ipob_merge_fields( $by_key[ $key ], $row, array( 'open_date', 'close_date', 'allotment_date', 'allotment_date_expected', 'listing_date', 'listing_date_expected', 'issue_size', 'price_band', 'lot_size', 'subscription', 'gmp', 'gmp_updated', 'board', 'status', 'slug', 'source', 'sources_n', 'issue_price', 'listing_open', 'listing_close', 'listing_price', 'listing_gain_pct', 'exchange' ) )
			: $row;
	}
	$out = array();
	foreach ( $by_key as $row ) {
		$row['hub_url']      = function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $row['name'] ?? '', $row['slug'] ?? '' ) : '';
		$row['status_label'] = function_exists( 'ipob_status_label' ) ? ipob_status_label( $row ) : '';
		$out[] = $row;
	}
	return $out;
}

/**
 * The page templates must never echo a table or stale automation from the editor: the live table is the source of truth.
 * This returns the page's own words with any <table>, builder containers, placeholder blocks,
 * and stale static counts/dates ("Active bidding today", "Confirmed ... schedule", "opening next") removed at render time.
 */
function ipob_editor_intro( $content ) {
	$content = (string) $content;
	if ( '' === trim( $content ) ) {
		return '';
	}

	// 1. Strip <style> tags and all their contents.
	$content = preg_replace( '#<style(?:\s[^>]*|)>.*?</style>#is', '', $content );

	// 2. Strip full table elements.
	$content = preg_replace( '#<table(?:\s[^>]*|)>.*?</table>#is', '', $content );

	// 3. Strip placeholder tags ("Opening Soon", "DRHP queue", "RHP TBA").
	$content = preg_replace( '#<[^>]+>[^<]*(?:Opening Soon|Opening soon|DRHP queue|RHP TBA)[^<]*</[^>]+>#is', '', $content );

	// 4. Strip DOM elements with known automation classes (handles deeply nested divs).
	if ( class_exists( 'DOMDocument' ) ) {
		$dom = new DOMDocument();
		$prev = libxml_use_internal_errors( true );
		$loaded = $dom->loadHTML( '<?xml encoding="utf-8" ?><root>' . $content . '</root>', LIBXML_HTML_NOIMPLIED | LIBXML_HTML_NODEFDTD );
		libxml_clear_errors();
		libxml_use_internal_errors( $prev );
		if ( $loaded ) {
			$xpath = new DOMXPath( $dom );
			$classes = array(
				'ipob-kpi-grid',
				'ipob-kpi-card',
				'table-responsive-wrapper',
				'ipob-upcoming-ipos-container',
				'ipob-open-ipos-container',
				'ipob-data-asof',
			);
			$query_parts = array();
			foreach ( $classes as $c ) {
				$query_parts[] = "contains(@class, '$c')";
			}
			$nodes = $xpath->query( "//*[" . implode( ' or ', $query_parts ) . "]" );
			$to_remove = array();
			foreach ( $nodes as $node ) {
				$to_remove[] = $node;
			}
			foreach ( $to_remove as $node ) {
				if ( $node->parentNode ) {
					$node->parentNode->removeChild( $node );
				}
			}
			$root = $dom->getElementsByTagName( 'root' )->item( 0 );
			if ( $root ) {
				$content = '';
				foreach ( $root->childNodes as $child ) {
					$content .= $dom->saveHTML( $child );
				}
			}
		}
	}

	// 5. Fallback regex in case DOMDocument is not loaded or for remaining wrappers.
	for ( $i = 0; $i < 4; $i++ ) {
		$content = preg_replace( '#<div[^>]*class="[^"]*(?:ipob-kpi-grid|ipob-kpi-card|table-responsive-wrapper|ipob-(?:open|upcoming)-ipos-container|ipob-data-asof)[^"]*"[^>]*>.*?</div>#is', '', $content );
	}

	// 6. Strip automated builder section headers (e.g. "1. Currently Open...", "2. Opening Next...", etc.).
	$content = preg_replace( '#<h[1-6][^>]*>(?:(?!<\/h[1-6]>).)*(?:Currently Open|Opening Next|Opening Soon|Confirmed Upcoming|SEBI DRHP|Subscription So Far|Final Subscription|Recent Listings|Pipeline).*?<\/h[1-6]>#is', '', $content );

	// 7. Strip paragraphs, divs, sections, list items, or spans that embed static issue counts, rendered dates, or stale tracker leads.
	$patterns = array(
		'#<(?:p|div|section|li|span)[^>]*>(?:(?!<\/(?:p|div|section|li|span)>).)*(?:Active bidding today|active\s*(?:<[^>]+>)*\s*bidding window|bidding window\s*(?:<[^>]+>)*\s*today|Currently open\s*\d*\s*Issues?|No IPOs have an active).*?<\/(?:p|div|section|li|span)>#is',
		'#<(?:p|div|section|li|span)[^>]*>(?:(?!<\/(?:p|div|section|li|span)>).)*(?:confirmed issues opening next|opening next\s*[,—]|Confirmed Upcoming).*?<\/(?:p|div|section|li|span)>#is',
		'#<(?:p|div|section|li|span)[^>]*>(?:(?!<\/(?:p|div|section|li|span)>).)*\b\d+\s+(?:Issues?|issues?)\b.*?</(?:p|div|section|li|span)>#is',
		'#<(?:p|div|section|li|span)[^>]*>(?:(?!<\/(?:p|div|section|li|span)>).)*Confirmed\s+[A-Za-z]+\s+\d{4}\s+schedule.*?</(?:p|div|section|li|span)>#is',
	);
	$content = preg_replace( $patterns, '', $content );

	// 8. Strip callout box for bidding window info (border-left: 4px solid #38bdf8).
	$content = preg_replace( '~<div[^>]*style="[^"]*border-left:\s*4px solid #38bdf8[^"]*"[^>]*>.*?</div>~is', '', $content );

	// 9. Strip any remaining bare occurrences of stale phrases if not enclosed in block elements.
	$bare_phrases = array(
		'#Active bidding today(?:\s*\([^)]*\))?(?:\s*\d+\s+Issues?)?(?:\s*Confirmed\s+[A-Za-z]+\s+\d{4}\s+schedule)?#is',
		'#confirmed issues\s*(?:<strong>)?\s*opening next\s*(?:<\/strong>)?\s*[,.]?#is',
		'#\b\d+\s+(?:Issues?|issues?)\s+Confirmed\b#is',
	);
	$content = preg_replace( $bare_phrases, '', $content );

	// 10. Remove every hard-coded date string from the stored body.
	// Full date: 25 Oct 2026, 25 October 2026
	$content = preg_replace( '#\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b#i', '', $content );
	// Month ranges: October – December 2026
	$content = preg_replace( '#\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s*[-–—]\s*(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b#i', '', $content );
	// Standalone Month and Year: October 2026
	$content = preg_replace( '#\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b#i', '', $content );
	// Clean up empty parentheses left behind: "()", "( )"
	$content = preg_replace( '#\(\s*\)#', '', $content );

	// 11. N26 sentence rewrites on /open-ipos/ so it reads smoothly
	$content = preg_replace(
		'#Live tracker for\s*(?:<strong>)?\s*Currently Open Indian IPOs\s*(?:<\/strong>)?(?:[^.]*?across NSE and BSE\s*(?:\([^\)]*\))?)\.\s*Automatically updated as bidding windows open and close\.#is',
		'Live tracker for <strong>Currently Open Indian IPOs</strong> across NSE and BSE (Mainboard &amp; SME). Automatically updated as bidding windows open and close.',
		$content
	);
	$content = preg_replace( '#,\s*and the\s*(?:<strong>)?\s*upcoming IPO pipeline[^.]*?\.\s*#is', '. ', $content );
	$content = preg_replace( '#,\s*confirmed issues\s*(?:<strong>)?\s*opening next\s*(?:<\/strong>)?\s*,?#is', '', $content );
	$content = preg_replace( '#,\s*\.#', '.', $content );
	$content = preg_replace( '#,\s*,#', ',', $content );

	// 12. Clean up empty wrapper tags and extra whitespace left behind.
	$content = preg_replace( '#<(?:p|div|section|span)[^>]*>\s*<\/(?:p|div|section|span)>#is', '', $content );
	$content = preg_replace( '#[ \t]*\n[ \t]*\n+#', "\n\n", $content );
	return trim( $content );
}

/**
 * Render-time fallback: when the merged snapshot has no closed or listed rows,
 * build them from the ipob_ipo hub term meta (dates, price band, lot size).
 * Ensures Recently Closed and Listed pages are never empty. (Part 3.3)
 */
function ipob_fallback_closed_listed( $issues ) {
	$issues = is_array( $issues ) ? $issues : array();

	// Only act if we have no closed/listed rows at all.
	$has_closed = false;
	$has_listed = false;
	foreach ( $issues as $row ) {
		$lbl = strtolower( isset( $row['status_label'] ) ? $row['status_label'] : '' );
		if ( 'recently closed' === $lbl ) $has_closed = true;
		if ( 'listed' === $lbl ) $has_listed = true;
	}
	if ( $has_closed && $has_listed ) return $issues;

	$today = current_time( 'Y-m-d' );
	$terms = get_terms( array(
		'taxonomy'   => 'ipob_ipo',
		'hide_empty' => false,
		'number'     => 50,
	) );
	if ( ! $terms || is_wp_error( $terms ) ) return $issues;

	foreach ( $terms as $term ) {
		$meta = (array) get_term_meta( $term->term_id );
		$close_date   = $meta['close_date'][0] ?? '';
		$listing_date = $meta['listing_date'][0] ?? '';
		$price_band   = $meta['price_band'][0] ?? '';
		$lot_size     = $meta['lot_size'][0] ?? '';
		$name         = $term->name;

		$close_ts    = $close_date ? strtotime( $close_date ) : false;
		$listing_ts  = $listing_date ? strtotime( $listing_date ) : false;
		$closed_30   = $close_ts && $close_ts >= strtotime( '-30 days', strtotime( $today ) ) && $close_ts <= strtotime( $today );
		$listed_90   = $listing_ts && $listing_ts >= strtotime( '-90 days', strtotime( $today ) ) && $listing_ts <= strtotime( $today );

		if ( $closed_30 && ! $has_closed ) {
			$issues[] = array(
				'name'         => $name,
				'symbol'       => $meta['symbol'][0] ?? '',
				'slug'         => $term->slug,
				'board'        => $meta['board'][0] ?? 'mainboard',
				'status'       => 'closed',
				'price_band'   => $price_band,
				'issue_size'   => $meta['issue_size'][0] ?? '',
				'close_date'   => $close_date,
				'listing_date' => $listing_date,
				'lot_size'     => $lot_size ? (int) $lot_size : 0,
				'gmp'          => $meta['gmp'][0] ?? null,
				'subscription' => $meta['subscription'][0] ?? null,
				'hub_url'      => function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $name ) : '',
				'status_label' => 'Recently closed',
			);
		}
		if ( $listed_90 && ! $has_listed ) {
			$issues[] = array(
				'name'         => $name,
				'symbol'       => $meta['symbol'][0] ?? '',
				'slug'         => $term->slug,
				'board'        => $meta['board'][0] ?? 'mainboard',
				'status'       => 'listed',
				'price_band'   => $price_band,
				'issue_size'   => $meta['issue_size'][0] ?? '',
				'close_date'   => $close_date,
				'listing_date' => $listing_date,
				'lot_size'     => $lot_size ? (int) $lot_size : 0,
				'gmp'          => $meta['gmp'][0] ?? null,
				'subscription' => $meta['subscription'][0] ?? null,
				'hub_url'      => function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $name ) : '',
				'status_label' => 'Listed',
			);
		}
	}

	return $issues;
}

/**
 * Purge LiteSpeed cache for list pages + home when the feed refreshes. (Part 3.4)
 */
function ipob_purge_cache_on_feed_refresh() {
	if ( function_exists( 'do_action' ) ) {
		do_action( 'litespeed_purge_post', 0 );
	}
	// Hard-coded page IDs: 11 (about), 14 (upcoming), 15 (open), 1693 (calendar), 1694 (gmp), 1695 (subscription), 17 (listed), plus the recently-closed page.
	foreach ( array( 0, 11, 14, 15, 1693, 1694, 1695, 17 ) as $pid ) {
		if ( function_exists( 'do_action' ) ) {
			do_action( 'litespeed_purge_post', $pid );
		}
	}
	if ( function_exists( 'do_action' ) ) {
		do_action( 'litespeed_purge_all' );
	}
}
add_action( 'ipob_feed_refreshed', 'ipob_purge_cache_on_feed_refresh' );

/**
 * 15-minute max cache age for list pages and home feed pages. (Part 3.4)
 */
function ipob_cache_headers() {
	if ( is_page( array( 'open-ipos', 'upcoming-ipos', 'listed-ipos', 'recently-closed-ipos', 'ipo-calendar', 'gmp-tracker', 'subscription-tracker' ) ) || is_home() || is_front_page() ) {
		if ( ! headers_sent() ) {
			header( 'Cache-Control: public, max-age=600, stale-while-revalidate=60' );
		}
	}
}
add_action( 'send_headers', 'ipob_cache_headers' );




/**
 * N27 §1: Coloured category tile fallback for cards with no thumbnail.
 * Never displays an empty grey box.
 */
function ipob_category_media_tile( $post_id, $cat_name = 'IPO Research', $cat_slug = 'market-analysis' ) {
	$media = function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id, 'medium' ) : '';
	if ( '' !== $media ) {
		return $media;
	}
	$gradients = array(
		'market-analysis' => 'linear-gradient(135deg, #1E3A8A, #0D9488)',
		'ipo-analysis'    => 'linear-gradient(135deg, #1E3A8A, #2563EB)',
		'ipo-news'        => 'linear-gradient(135deg, #0F766E, #059669)',
		'ipo-guides'      => 'linear-gradient(135deg, #4338CA, #7C3AED)',
		'gmp'             => 'linear-gradient(135deg, #B45309, #D97706)',
		'gmp-updates'     => 'linear-gradient(135deg, #B45309, #D97706)',
	);
	$bg = $gradients[ strtolower( (string) $cat_slug ) ] ?? 'linear-gradient(135deg, #1E293B, #334155)';
	$permalink = function_exists( 'get_permalink' ) ? get_permalink( $post_id ) : '#';
	return '<a class="card-media card-media-tile" href="' . esc_url( $permalink ) . '" tabindex="-1" aria-hidden="true">'
		. '<div class="card-category-tile" style="background:' . esc_attr( $bg ) . '; width:100%; height:100%; display:flex; align-items:center; justify-content:center; color:#ffffff; font-weight:700; font-size:12px; letter-spacing:0.04em; text-transform:uppercase; padding:6px; text-align:center;"><span>' . esc_html( $cat_name ) . '</span></div>'
		. '</a>';
}


/**
 * N27 §2: Render-time exclusion list loader and matcher.
 */
function ipob_get_exclusions() {
	static $exclusions = null;
	if ( null !== $exclusions ) {
		return $exclusions;
	}
	$exclusions = array(
		'National Stock Exchange of India Limited',
		'Rays of Belief Limited- For Profit Social Enterprise (FPSE)',
		'Acme Universal Safezone 9',
	);
	$file = dirname( dirname( __DIR__ ) ) . '/n25/exclusions.json';
	if ( file_exists( $file ) ) {
		$raw = json_decode( file_get_contents( $file ), true );
		if ( is_array( $raw ) ) {
			$exclusions = array_unique( array_merge( $exclusions, array_filter( array_map( 'trim', $raw ) ) ) );
		}
	}
	return $exclusions;
}

function ipob_is_excluded( $name ) {
	$name = trim( (string) $name );
	if ( '' === $name ) {
		return true;
	}
	$name_lower = strtolower( $name );
	$key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $name ) : $name_lower;
	foreach ( ipob_get_exclusions() as $ex ) {
		$ex_lower = strtolower( trim( $ex ) );
		$ex_key   = function_exists( 'ipob_match_key' ) ? ipob_match_key( $ex ) : $ex_lower;
		if ( $key === $ex_key || false !== strpos( $name_lower, $ex_lower ) || false !== strpos( $ex_lower, $name_lower ) ) {
			return true;
		}
	}
	return false;
}

/**
 * N28 §13: Enforce 12 posts per page for standard archive queries (archives, search, home).
 *
 * @param WP_Query $query The main WP_Query instance.
 */
function ipob_archive_posts_per_page( $query ) {
	if ( ! is_admin() && $query->is_main_query() ) {
		if ( $query->is_archive() || $query->is_search() || $query->is_home() ) {
			$query->set( 'posts_per_page', 12 );
		}
	}
}
add_action( 'pre_get_posts', 'ipob_archive_posts_per_page' );
