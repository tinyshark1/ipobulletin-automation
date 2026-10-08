<?php
/**
 * Sign-up of an address that is already known (ipob-mail 1.9.0).
 *
 * When the homepage form is submitted for an address that exists but is inactive, the sign-up makes it active again:
 *  - the theme's subscriber record (draft, trash, pending or private; WordPress restores trashed posts as Draft) is
 *    set back to "publish", and unsubscribed / bounced flags in its meta are removed;
 *  - our own unsubscribe, bounce and win-back pause entries for the address are cleared;
 *  - its welcome state is reset (first seen = today, nothing sent), so Day 0 goes out again, instantly from
 *    WordPress or from the hourly pipeline fallback.
 * An address that was active already is left alone (no second welcome).
 *
 * The theme is not part of this repo, so its subscriber post type is found by name (any post type whose slug contains
 * "subscri"); more types can be added with the "ipob_mail_subscriber_post_types" filter. Records match when the
 * post title or any meta value equals the address.
 *
 * The last sign-up outcome (no address: time, whether it was reactivated, welcome sent or why not) is kept in the
 * option ipob_mail_last_signup and shown at GET /wp-json/ipob/v1/mail-settings for checks.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_LAST_SIGNUP = 'ipob_mail_last_signup';
const IPOB_MAIL_INACTIVE_STATUSES = array( 'draft', 'trash', 'pending', 'private' );

/** Extra post types to treat as subscriber records (any type whose slug contains "subscri" is always included). */
function ipob_mail_subscriber_post_types() {
	return array_values( array_filter( array_map( 'strval', (array) apply_filters( 'ipob_mail_subscriber_post_types', array() ) ) ) );
}

/** Subscriber records (WP_Post[]) for one address, in any status. Matched by post type name in SQL, so it also works
 * before the theme has registered its post type (the request-start snapshot runs at init priority 2). */
function ipob_mail_subscriber_records( $email ) {
	if ( ! is_email( $email ) ) {
		return array();
	}
	global $wpdb;
	$extra = ipob_mail_subscriber_post_types();
	$in    = $extra ? ' OR p.post_type IN (' . implode( ',', array_fill( 0, count( $extra ), '%s' ) ) . ')' : '';
	$sql   = "SELECT DISTINCT p.ID FROM {$wpdb->posts} p LEFT JOIN {$wpdb->postmeta} m ON m.post_id = p.ID
		WHERE ( p.post_type LIKE %s{$in} ) AND ( LOWER(p.post_title) = %s OR LOWER(m.meta_value) = %s ) LIMIT 20";
	$args  = array_merge( array( '%' . $wpdb->esc_like( 'subscri' ) . '%' ), $extra, array( $email, $email ) );
	$ids   = $wpdb->get_col( $wpdb->prepare( $sql, $args ) ); // phpcs:ignore WordPress.DB.PreparedSQL.InterpolatedNotPrepared,WordPress.DB.DirectDatabaseQuery
	return array_values( array_filter( array_map( 'get_post', array_map( 'intval', (array) $ids ) ) ) );
}

/** $before_ids: subscriber record ids for the address when the request began (null = unknown). */
function ipob_mail_reactivate_on_signup( $email, $before_ids = null ) {
	$email   = ipob_mail_normalise( $email );
	$records = ipob_mail_subscriber_records( $email );
	$was_off = ipob_mail_inactive( $email );
	$revived = 0;
	foreach ( $records as $post ) {
		if ( ! in_array( $post->post_status, IPOB_MAIL_INACTIVE_STATUSES, true ) ) {
			continue;
		}
		if ( 'trash' === $post->post_status ) {
			wp_untrash_post( $post->ID );
		}
		wp_update_post( array( 'ID' => $post->ID, 'post_status' => 'publish' ) );
		foreach ( array_keys( (array) get_post_meta( $post->ID ) ) as $key ) {
			if ( preg_match( '/unsubscrib|bounce/i', (string) $key ) ) {
				delete_post_meta( $post->ID, $key );
			}
		}
		$revived++;
	}
	if ( $was_off ) {
		ipob_mail_set_suppressed( $email, false );        // also clears bounces and the win-back pause
	}
	$fresh = 0;                                           // records this sign-up created (none existed when the request began)
	if ( is_array( $before_ids ) ) {
		foreach ( $records as $post ) {
			$fresh += in_array( (int) $post->ID, $before_ids, true ) ? 0 : 1;
		}
	}
	$known       = isset( ipob_mail_welcome_state()['rows'][ ipob_mail_hash( $email ) ] );
	$reactivated = $was_off || $revived > 0 || ( $fresh > 0 && $known );
	if ( $reactivated ) {
		$w = ipob_mail_welcome_state();
		$w['rows'][ ipob_mail_hash( $email ) ] = array( 'first' => gmdate( 'Y-m-d', time() + 19800 ), 'sent' => array() );   // IST date
		update_option( IPOB_MAIL_OPT_WELCOME, array( 'seeded' => $w['seeded'], 'rows' => $w['rows'] ), false );
		delete_transient( 'ipob_wel_' . substr( ipob_mail_hash( $email ), 0, 32 ) );   // the 24 h limit is for repeat sign-ups of an active address
	}
	return array( 'reactivated' => $reactivated, 'records' => count( $records ) );
}

function ipob_mail_note_signup( $outcome ) {
	update_option( IPOB_MAIL_OPT_LAST_SIGNUP, array_merge( array( 'at' => gmdate( 'c' ) ), $outcome ), false );
}

function ipob_mail_last_signup() {
	$v = get_option( IPOB_MAIL_OPT_LAST_SIGNUP, array() );
	return is_array( $v ) ? $v : array();
}
