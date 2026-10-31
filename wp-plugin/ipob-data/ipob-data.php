<?php
/**
 * Plugin Name: IPO Bulletin Data Bridge
 * Description: Receives the pipeline's IPO data (cache over REST), stores it in one non-autoloaded option, exposes a public read-only feed, and keeps one hub page per IPO up to date. No HTML is ever stored.
 * Version: 1.2.4
 * Requires at least: 6.2
 * Requires PHP: 7.4
 * Author: Team IPO Bulletin
 * License: GPL-2.0-or-later
 * Text Domain: ipob-data
 *
 * wp-config.php: nothing. The POST is authenticated with an application password and the publish_posts
 * capability (filter ipob_data_capability); tools/push_ipo_data.py sends it with the credentials the mailer
 * already uses (WORDPRESS_URL / WORDPRESS_USERNAME / WORDPRESS_APP_PASSWORD).
 */

defined( 'ABSPATH' ) || exit;

require_once __DIR__ . '/includes/hub-routes.php';

const IPOB_DATA_OPTION      = 'ipob_ipo_data';          // { updated_at, gmp: [...], ipos: [...], subscriptions: {...} }
const IPOB_DATA_VERSION     = '1.2.4';
const IPOB_DATA_MAX_BYTES   = 524288;                    // 512 KB is far above a full day of IPO Guru rows
const IPOB_DATA_HUB_CPT     = 'ipob_hub';                // only used when the ipob_ipo taxonomy is absent
const IPOB_DATA_TAXONOMY    = 'ipob_ipo';
const IPOB_DATA_MANUAL_META = '_ipob_hub_manual';        // set on a hub a human edited: the sync never touches it

/** The stored payload, with its age. Never throws, never returns HTML. */
function ipob_data_get() {
	$data = get_option( IPOB_DATA_OPTION, array() );
	if ( ! is_array( $data ) ) {
		return array(
			'data'         => array(),
			'updated_at'   => '',
			'generated_at' => '',
			'age'          => null,
			'stale'        => true,
			'source_note'  => '',
			'track_record' => array(),
		);
	}
	$updated   = isset( $data['updated_at'] ) ? (string) $data['updated_at'] : '';
	$generated = isset( $data['generated_at'] ) ? (string) $data['generated_at'] : '';
	$ref_time  = '' !== $generated ? $generated : $updated;
	$age       = '' !== $ref_time ? max( 0, time() - (int) strtotime( $ref_time ) ) : null;
	return array(
		'data'         => $data,
		'updated_at'   => $updated,
		'generated_at' => $generated,
		'age'          => $age,
		// The GMP feed refreshes every 2 hours; after 6 h we call it stale and say so on the page.
		'stale'        => ( null === $age ) || ( $age > 6 * HOUR_IN_SECONDS ),
		'source_note'  => isset( $data['source_note'] ) ? (string) $data['source_note'] : '',
		'track_record' => isset( $data['track_record'] ) && is_array( $data['track_record'] ) ? $data['track_record'] : array(),
	);
}

/** Public shape only: no keys, no internal fields, no HTML. */
function ipob_data_public_row( $ipo ) {
	$ipo = is_array( $ipo ) ? $ipo : array();
	return array(
		'name'           => sanitize_text_field( (string) ( $ipo['name'] ?? '' ) ),
		'slug'           => sanitize_title( (string) ( $ipo['slug'] ?? '' ) ),
		'board'          => sanitize_text_field( (string) ( $ipo['board'] ?? $ipo['type'] ?? '' ) ),
		'status'         => sanitize_text_field( (string) ( $ipo['status'] ?? '' ) ),
		'price_band'     => sanitize_text_field( (string) ( $ipo['price_band'] ?? '' ) ),
		'issue_size'     => sanitize_text_field( (string) ( $ipo['issue_size'] ?? '' ) ),
		'lot_size'       => (int) ( $ipo['lot_size'] ?? 0 ),
		'open_date'      => sanitize_text_field( (string) ( $ipo['open_date'] ?? '' ) ),
		'close_date'     => sanitize_text_field( (string) ( $ipo['close_date'] ?? '' ) ),
		'allotment_date'          => sanitize_text_field( (string) ( $ipo['allotment_date'] ?? '' ) ),
		'allotment_date_expected' => sanitize_text_field( (string) ( $ipo['allotment_date_expected'] ?? '' ) ),
		'listing_date'            => sanitize_text_field( (string) ( $ipo['listing_date'] ?? '' ) ),
		'listing_date_expected'   => sanitize_text_field( (string) ( $ipo['listing_date_expected'] ?? '' ) ),
		'issue_price'      => null === ( $ipo['issue_price'] ?? null ) ? null : (float) $ipo['issue_price'],
		'listing_open'     => null === ( $ipo['listing_open'] ?? null ) ? null : (float) $ipo['listing_open'],
		'listing_close'    => null === ( $ipo['listing_close'] ?? ( $ipo['listing_price'] ?? null ) ) ? null : (float) ( $ipo['listing_close'] ?? $ipo['listing_price'] ),
		'listing_gain_pct' => null === ( $ipo['listing_gain_pct'] ?? ( $ipo['gain_pct'] ?? null ) ) ? null : (float) ( $ipo['listing_gain_pct'] ?? $ipo['gain_pct'] ),
		'exchange'         => sanitize_text_field( (string) ( $ipo['exchange'] ?? '' ) ),
		'gmp'              => null === ( $ipo['gmp'] ?? null ) ? null : (float) $ipo['gmp'],
		'gmp_percent'    => null === ( $ipo['gmp_percent'] ?? null ) ? null : (float) $ipo['gmp_percent'],
		'gmp_updated'    => sanitize_text_field( (string) ( $ipo['gmp_updated'] ?? $ipo['gmp_label'] ?? '' ) ),
		'sources_n'      => (int) ( $ipo['sources_n'] ?? 0 ),
		'source'         => sanitize_text_field( (string) ( $ipo['source'] ?? '' ) ),
		'subscription'   => null === ( $ipo['subscription'] ?? null ) ? null : (float) $ipo['subscription'],
		'unofficial'     => true,
	);
}

/** Validate an incoming payload. Returns array( ok, error, clean ). */
function ipob_data_validate( $payload ) {
	if ( ! is_array( $payload ) ) {
		return array( false, 'payload must be a JSON object', array() );
	}
	$raw = wp_json_encode( $payload );
	if ( strlen( (string) $raw ) > IPOB_DATA_MAX_BYTES ) {
		return array( false, 'payload larger than ' . IPOB_DATA_MAX_BYTES . ' bytes (received ' . strlen( (string) $raw ) . ')', array() );
	}
	foreach ( array( 'gmp', 'ipos' ) as $key ) {
		if ( isset( $payload[ $key ] ) && ! is_array( $payload[ $key ] ) ) {
			return array( false, $key . ' must be an array', array() );
		}
	}
	if ( empty( $payload['gmp'] ) && empty( $payload['ipos'] ) ) {
		return array( false, 'both gmp and ipos are empty - refusing to replace good data', array() );
	}
	$clean = array(
		'gmp'           => array(),
		'ipos'          => array(),
		'subscriptions' => array(),
		'track_record'  => array(),
		'source_note'   => '',
		'generated_at'  => '',
	);
	if ( isset( $payload['source_note'] ) && is_scalar( $payload['source_note'] ) ) {
		$clean['source_note'] = sanitize_text_field( (string) $payload['source_note'] );
	}
	if ( isset( $payload['generated_at'] ) && is_scalar( $payload['generated_at'] ) ) {
		$clean['generated_at'] = sanitize_text_field( (string) $payload['generated_at'] );
	}
	if ( isset( $payload['track_record'] ) && is_array( $payload['track_record'] ) ) {
		$tr = $payload['track_record'];
		$clean['track_record'] = array(
			'ipos_measured'   => isset( $tr['ipos_measured'] ) && is_numeric( $tr['ipos_measured'] ) ? (int) $tr['ipos_measured'] : null,
			'within_5_pct'    => isset( $tr['within_5_pct'] ) && is_numeric( $tr['within_5_pct'] ) ? (float) $tr['within_5_pct'] : null,
			'within_10_pct'   => isset( $tr['within_10_pct'] ) && is_numeric( $tr['within_10_pct'] ) ? (float) $tr['within_10_pct'] : null,
			'within_10_count' => isset( $tr['within_10_count'] ) && is_numeric( $tr['within_10_count'] ) ? (int) $tr['within_10_count'] : null,
		);
	}
	foreach ( (array) ( $payload['gmp'] ?? array() ) as $i => $row ) {
		if ( ! is_array( $row ) ) {
			return array( false, 'gmp row at index ' . $i . ' must be an object', array() );
		}
		$public = ipob_data_public_row( $row );
		if ( '' === $public['name'] ) {
			return array( false, 'gmp row at index ' . $i . ' has empty name', array() );
		}
		if ( empty( $public['slug'] ) ) {
			$public['slug'] = sanitize_title( $public['name'] );
		}
		$clean['gmp'][] = $public;
	}
	foreach ( (array) ( $payload['ipos'] ?? array() ) as $i => $row ) {
		if ( ! is_array( $row ) ) {
			return array( false, 'ipos row at index ' . $i . ' must be an object', array() );
		}
		$public = ipob_data_public_row( $row );
		if ( '' === $public['name'] ) {
			return array( false, 'ipos row at index ' . $i . ' has empty name', array() );
		}
		if ( empty( $public['slug'] ) ) {
			$public['slug'] = sanitize_title( $public['name'] );
		}
		$clean['ipos'][] = $public;
	}
	if ( isset( $payload['subscriptions'] ) && is_array( $payload['subscriptions'] ) ) {
		foreach ( $payload['subscriptions'] as $slug => $row ) {
			if ( ! is_array( $row ) ) {
				return array( false, 'subscription row ' . $slug . ' must be an object', array() );
			}
			$clean['subscriptions'][ sanitize_title( (string) $slug ) ] = ipob_data_public_row( $row );
		}
	}
	return array( true, '', $clean );
}

// --------------------------------------------------------------------------------- REST
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/ipo-data', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',      // public read: nothing here is private
			'callback'            => function () {
					$store = ipob_data_get();
					$out   = array(
						'updated_at'   => $store['updated_at'],
						'generated_at' => $store['generated_at'],
						'stale'        => $store['stale'],
						'source_note'  => $store['source_note'],
						'track_record' => $store['track_record'],
						'gmp'          => array(),
						'ipos'         => array(),
						'rows'         => array(),
					);
					$by_key = array();
					foreach ( array( 'gmp', 'ipos' ) as $bucket ) {
						foreach ( (array) ( $store['data'][ $bucket ] ?? array() ) as $row ) {
							$public = ipob_data_public_row( $row );
							$out[ $bucket ][] = $public;
							$key = ipob_data_match_key( $public['name'] );
							if ( '' === $key ) {
								continue;
							}
							// Merge gmp-row and ipos-row per company: prefer non-empty values,
							// so a GMP-only row with empty dates gets dates from the ipos row.
							$by_key[ $key ] = array_merge(
								$by_key[ $key ] ?? array(),
								array_filter( $public, function ( $v ) {
									return null !== $v && '' !== $v && 0 !== $v;
								} )
							);
						}
					}
					$out['rows'] = array_values( $by_key );
					return new WP_REST_Response( $out, 200 );
				},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => function () {
				$cap = apply_filters( 'ipob_data_capability', 'publish_posts' );
				// Application passwords only: a browser cookie session must not be able to write this.
				return function_exists( 'rest_get_authenticated_app_password' )
					&& rest_get_authenticated_app_password()
					&& current_user_can( $cap );
			},
			'callback'            => function ( WP_REST_Request $request ) {
				$payload = $request->get_json_params();
				list( $ok, $error, $clean ) = ipob_data_validate( $payload );
				if ( ! $ok ) {
					return new WP_REST_Response( array( 'ok' => false, 'error' => $error ), 400 );
				}
				$clean['updated_at'] = gmdate( 'c' );
				update_option( IPOB_DATA_OPTION, $clean, false );   // non-autoloaded
				$stored = get_option( IPOB_DATA_OPTION, array() );
				$stored_ipos = isset( $stored['ipos'] ) && is_array( $stored['ipos'] ) ? count( $stored['ipos'] ) : 0;
				$stored_gmp  = isset( $stored['gmp'] ) && is_array( $stored['gmp'] ) ? count( $stored['gmp'] ) : 0;
				if ( $stored_ipos !== count( $clean['ipos'] ) || $stored_gmp !== count( $clean['gmp'] ) ) {
					return new WP_REST_Response( array(
						'ok'    => false,
						'error' => 'Storage verification failed: stored ' . $stored_ipos . ' ipos, ' . $stored_gmp . ' gmp (expected ' . count( $clean['ipos'] ) . ', ' . count( $clean['gmp'] ) . ')',
					), 500 );
				}
				ipob_data_append_gmp_history( $clean );                // day-wise GMP history for the hub charts
				ipob_data_sync_hubs( $clean );                       // hubs refresh with the data

				// N28 §10: Purge page cache after data push so stale dates and counts are never served
				do_action( 'ipob_data_pushed', $clean );
				if ( function_exists( 'do_action' ) ) {
					do_action( 'litespeed_purge_all' );
					$cache_pages = array( '/', '/open-ipos/', '/upcoming-ipos/', '/ipo-calendar/', '/listed-ipos/', '/recently-closed-ipos/' );
					foreach ( $cache_pages as $cp ) {
						$url = function_exists( 'home_url' ) ? home_url( $cp ) : $cp;
						do_action( 'litespeed_purge_url', $url );
					}
				}
				return new WP_REST_Response( array(
					'ok'          => true,
					'gmp'         => count( $clean['gmp'] ),
					'ipos'        => count( $clean['ipos'] ),
					'stored_gmp'  => $stored_gmp,
					'stored_ipos' => $stored_ipos,
					'hubs'        => (int) get_option( 'ipob_data_hubs_synced', 0 ),
				), 200 );
			},
		),
	) );
} );


/**
 * Part 3: keep a day-wise GMP history per hub, from our own rows only, capped at 120 days.
 * One entry per calendar day per company; a later push on the same day replaces that day's value.
 */
function ipob_data_append_gmp_history( $data ) {
	$history = (array) get_option( 'ipob_gmp_history', array() );
	$today   = gmdate( 'Y-m-d' );
	foreach ( (array) ( $data['gmp'] ?? array() ) as $row ) {
		if ( ! is_array( $row ) || empty( $row['name'] ) ) {
			continue;
		}
		if ( ! isset( $row['gmp'] ) || null === $row['gmp'] || '' === $row['gmp'] ) {
			continue;                                  // no quote seen: nothing to record
		}
		$key = sanitize_title( preg_replace( '/-ipo$/', '', (string) ( $row['slug'] ?? $row['name'] ) ) );
		$history[ $key ] = array_values( array_filter( (array) ( $history[ $key ] ?? array() ), function ( $e ) use ( $today ) {
			return ( $e['date'] ?? '' ) !== $today;
		} ) );
		$history[ $key ][] = array( 'date' => $today, 'gmp' => (string) $row['gmp'] );
		$history[ $key ]   = array_slice( $history[ $key ], -120 );
	}
	update_option( 'ipob_gmp_history', $history, false );
}

// --------------------------------------------------------------------------------- hubs
/** Match key shared with the pipeline: case, punctuation, Limited/Ltd/IPO/SME removed. */
function ipob_data_match_key( $name ) {
	$s = strtolower( (string) $name );
	$s = preg_replace( '/\b(limited|ltd|ipo|private|pvt|the|sme)\b/', ' ', $s );
	return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
}

/** Stable slug for an IPO hub: <company-slug>-ipo. */
function ipob_data_hub_slug( $name, $slug = '' ) {
	$base = '' !== (string) $slug ? (string) $slug : sanitize_title( (string) $name );
	$base = preg_replace( '/-ipo$/', '', $base );
	return sanitize_title( $base . '-ipo' );
}

/**
 * One hub per IPO, idempotent.
 *
 * A term in the ipob_ipo taxonomy when that taxonomy exists (the live site's IPO Publisher provides it),
 * else a post of our own ipob_hub type. An existing hub is never overwritten when it carries the manual
 * marker; we only fill the fields we own.
 */
function ipob_data_sync_hubs( $data = null ) {
	$data = is_array( $data ) ? $data : ipob_data_get()['data'];
	$rows = array_merge( (array) ( $data['gmp'] ?? array() ), (array) ( $data['ipos'] ?? array() ) );
	if ( ! $rows ) {
		return 0;
	}

	$by_key = array();
	foreach ( $rows as $row ) {
		$key = ipob_data_match_key( $row['name'] ?? '' );
		if ( '' === $key ) {
			continue;
		}
		// GMP rows carry the quote; the calendar rows carry the dates. Merge them per IPO.
		$by_key[ $key ] = array_merge( $by_key[ $key ] ?? array(), array_filter( $row, function ( $v ) {
			return null !== $v && '' !== $v;
		} ) );
	}

	$done = 0;
	$seen = array();
	foreach ( $by_key as $key => $row ) {
		$slug = ipob_data_hub_slug( $row['name'] ?? '', $row['slug'] ?? '' );
		$hub  = ipob_data_find_or_create_hub( $row['name'], $slug );
		if ( ! $hub ) {
			continue;
		}
		if ( ! empty( $hub['manual'] ) ) {
			continue;                                   // Raj edited this hub: leave it alone
		}
		ipob_data_write_hub_fields( $hub, $row );
		if ( 'term' === $hub['type'] ) {
			update_term_meta( $hub['id'], '_ipob_hub_synced_at_ts', time() );
			$seen[ (int) $hub['id'] ] = time();
		}
		$done++;
	}
	if ( $seen ) {
		do_action( 'ipob_data_hubs_synced', $seen );
	}
	update_option( 'ipob_data_hubs_synced', $done, false );
	update_option( 'ipob_data_hubs_synced_at', gmdate( 'c' ), false );
	return $done;
}

/** Find a hub by slug or normalised name; create it when missing. Returns array( type, id, manual ). */
function ipob_data_find_or_create_hub( $name, $slug ) {
	$taxonomy = taxonomy_exists( IPOB_DATA_TAXONOMY );
	$cpt      = post_type_exists( IPOB_DATA_HUB_CPT );

	if ( $taxonomy ) {
		$term = get_term_by( 'slug', $slug, IPOB_DATA_TAXONOMY );
		if ( ! $term ) {
			$siblings = get_terms( array( 'taxonomy' => IPOB_DATA_TAXONOMY, 'hide_empty' => false, 'number' => 0 ) );
			if ( ! is_wp_error( $siblings ) ) {
				foreach ( $siblings as $candidate ) {
					if ( ipob_data_match_key( $candidate->name ) === ipob_data_match_key( $name ) ) {
						$term = $candidate;
						break;
					}
				}
			}
		}
		if ( ! $term ) {
			$created = wp_insert_term( $name, IPOB_DATA_TAXONOMY, array( 'slug' => $slug ) );
			if ( is_wp_error( $created ) ) {
				return null;
			}
			$term = get_term( (int) $created['term_id'], IPOB_DATA_TAXONOMY );
		}
		if ( ! $term || is_wp_error( $term ) ) {
			return null;
		}
		return array( 'type' => 'term', 'id' => (int) $term->term_id, 'manual' => (bool) get_term_meta( $term->term_id, IPOB_DATA_MANUAL_META, true ) );
	}

	if ( ! $cpt ) {
		return null;                                    // nothing to attach hubs to
	}
	$page = get_page_by_path( $slug, OBJECT, IPOB_DATA_HUB_CPT );
	if ( ! $page ) {
		$existing = get_posts( array( 'post_type' => IPOB_DATA_HUB_CPT, 'numberposts' => 0, 'post_status' => 'any' ) );
		foreach ( $existing as $candidate ) {
			if ( ipob_data_match_key( get_post_meta( $candidate->ID, '_ipob_hub_name', true ) ) === ipob_data_match_key( $name ) ) {
				$page = $candidate;
				break;
			}
		}
	}
	if ( ! $page ) {
		$id = wp_insert_post( array(
			'post_type'   => IPOB_DATA_HUB_CPT,
			'post_status' => 'publish',
			'post_name'   => $slug,
			'post_title'  => $name . ' IPO',
		), true );
		if ( is_wp_error( $id ) || ! $id ) {
			return null;
		}
		update_post_meta( $id, '_ipob_hub_name', $name );
		$page = get_post( $id );
	}
	return array( 'type' => 'post', 'id' => (int) $page->ID, 'manual' => (bool) get_post_meta( $page->ID, IPOB_DATA_MANUAL_META, true ) );
}

/** Write the fields the sync owns. Everything is escaped-by-typing: numbers, dates, short strings. */
function ipob_data_write_hub_fields( $hub, $row ) {
	$fields = array(
		'status'       => sanitize_text_field( (string) ( $row['status'] ?? '' ) ),
		'board'        => sanitize_text_field( (string) ( $row['board'] ?? '' ) ),
		'price_band'   => sanitize_text_field( (string) ( $row['price_band'] ?? '' ) ),
		'issue_size'   => sanitize_text_field( (string) ( $row['issue_size'] ?? '' ) ),
		'lot_size'     => (int) ( $row['lot_size'] ?? 0 ),
		'open_date'    => sanitize_text_field( (string) ( $row['open_date'] ?? '' ) ),
		'close_date'   => sanitize_text_field( (string) ( $row['close_date'] ?? '' ) ),
		'listing_date'            => sanitize_text_field( (string) ( $row['listing_date'] ?? '' ) ),
		'allotment_date_expected' => sanitize_text_field( (string) ( $row['allotment_date_expected'] ?? '' ) ),
		'listing_date_expected'   => sanitize_text_field( (string) ( $row['listing_date_expected'] ?? '' ) ),
		'gmp'          => null === ( $row['gmp'] ?? null ) ? '' : (float) $row['gmp'],
		'gmp_updated'  => sanitize_text_field( (string) ( $row['gmp_updated'] ?? '' ) ),
		'sources_n'    => (int) ( $row['sources_n'] ?? 0 ),
		'source'       => sanitize_text_field( (string) ( $row['source'] ?? '' ) ),
		'subscription' => null === ( $row['subscription'] ?? null ) ? '' : (float) $row['subscription'],
		'slug'         => sanitize_title( (string) ( $row['slug'] ?? '' ) ),
	);

	foreach ( $fields as $key => $value ) {
		if ( 'term' === $hub['type'] ) {
			// Never blank a value we already have: a GMP-only payload must not erase the dates.
			if ( ( '' === $value || 0 === $value ) && get_term_meta( $hub['id'], $key, true ) ) {
				continue;
			}
			update_term_meta( $hub['id'], $key, $value );
		} else {
			if ( ( '' === $value || 0 === $value ) && get_post_meta( $hub['id'], '_ipob_' . $key, true ) ) {
				continue;
			}
			update_post_meta( $hub['id'], '_ipob_' . $key, $value );
		}
	}
	if ( 'term' === $hub['type'] ) {
		update_term_meta( $hub['id'], '_ipob_hub_synced_at', gmdate( 'c' ) );
	} else {
		update_post_meta( $hub['id'], '_ipob_hub_synced_at', gmdate( 'c' ) );
	}
}

/** Field reader that works for both hub kinds, so the templates do not care which one is used. */
function ipob_data_hub_meta( $hub_type, $hub_id, $key, $default = '' ) {
	$value = 'term' === $hub_type
		? get_term_meta( (int) $hub_id, $key, true )
		: get_post_meta( (int) $hub_id, '_ipob_' . $key, true );
	return ( '' === $value || null === $value ) ? $default : $value;
}

// --------------------------------------------------------------------------------- cron
add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'ipob_data_sync_hubs' ) ) {
		wp_schedule_event( time() + 300, 'hourly', 'ipob_data_sync_hubs' );
	}
} );
add_action( 'ipob_data_sync_hubs', function () {
	ipob_data_sync_hubs();
	if ( class_exists( 'IPOB_Data' ) && method_exists( 'IPOB_Data', 'get_merged_snapshot' ) ) {
		// Anything the cards show must have somewhere to click to (N14 part B).
		$rows = array();
		foreach ( (array) IPOB_Data::get_merged_snapshot() as $row ) {
			if ( ! empty( $row['name'] ) ) {
				$rows[] = array( 'name' => $row['name'], 'slug' => $row['slug'] ?? '' );
			}
		}
		if ( $rows ) {
			ipob_data_sync_hubs( array( 'ipos' => $rows ) );
		}
	}
} );
register_deactivation_hook( __FILE__, function () {
	wp_clear_scheduled_hook( 'ipob_data_sync_hubs' );
} );

// --------------------------------------------------------------------------------- the hub post type (only when needed)
add_action( 'init', function () {
	if ( taxonomy_exists( IPOB_DATA_TAXONOMY ) || post_type_exists( IPOB_DATA_HUB_CPT ) ) {
		return;                                          // the live site's own IPO type wins
	}
	register_post_type( IPOB_DATA_HUB_CPT, array(
		'label'       => 'IPO hubs',
		'public'      => true,
		'has_archive' => false,
		'rewrite'     => array( 'slug' => 'ipo', 'with_front' => false ),
		'supports'    => array( 'title', 'editor', 'excerpt', 'thumbnail', 'custom-fields' ),
		'show_in_rest' => false,
		'menu_icon'   => 'dashicons-chart-line',
	) );
}, 5 );

// --------------------------------------------------------------------------------- admin notice (so a silent failure is visible)
add_action( 'admin_notices', function () {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$store = ipob_data_get();
	if ( empty( $store['data'] ) ) {
		echo '<div class="notice notice-warning"><p><strong>IPO data bridge:</strong> no data has arrived yet. '
			. 'Run <code>python tools/push_ipo_data.py</code> after the IPO Guru sync.</p></div>';
		return;
	}
	if ( $store['stale'] ) {
		echo '<div class="notice notice-warning"><p><strong>IPO data bridge:</strong> the last payload is '
			. esc_html( $store['updated_at'] ) . ' UTC (older than 6 hours). Cards will say "To be announced" where the feed is silent.</p></div>';
	}
}, 10 );
