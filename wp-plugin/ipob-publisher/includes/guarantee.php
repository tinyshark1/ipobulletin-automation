<?php
/**
 * Publishing guarantee, layer L2 (1.4.0). Three independent publishers cover every hourly slot 07:00-23:00 IST:
 *   L1 GitHub Actions (publish.yml), L2 this WordPress observer, L3 Google Cloud Run (same Python pipeline).
 *
 * Shared by all layers (REST, manage_options via the application password):
 *   POST /wp-json/ipob-publisher/v1/slot-lock {slot, layer, ttl}      one layer per slot, ~15 min TTL; refused when
 *                                                                     the slot already has a post (no double posts)
 *   POST /wp-json/ipob-publisher/v1/outcome   {slot, layer, outcome, reason, posts}   why a layer did or didn't publish
 *   GET  /wp-json/ipob-publisher/v1/outcome?slot=...                  per-layer outcomes (admin page shows a table)
 *
 * The observer (WP cron, every 5 min) for the current slot, when it has no post and today is below the cap:
 *   from :25  re-dispatches L1 with the fix for L1's reported cause (model error -> model=backup, else recovery=true);
 *   from :40  (or at once when the dispatch fails: GitHub down, token invalid) publishes an evergreen IPO guide itself:
 *             Gemini API key from the plugin settings, topics only from data/evergreen-bank.json (synced from the
 *             repo), no dates, title and slug checked against existing posts, featured image from the media pool,
 *             category IPO Guides, 14-day repeat window, within the daily cap.
 * If a slot ends with no post after every layer, the owner gets one email per gap.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_PUBLISHER_LAYERS  = array( 'L1', 'L2', 'L3' );
const IPOB_PUBLISHER_OUTCOME = 'ipob_publisher_slot_outcomes';
const IPOB_PUBLISHER_L2STATE = 'ipob_publisher_l2_state';

/* ---------------------------------------------------------------- slots */

/** 'Y-m-d\TH' in IST, e.g. 2026-10-09T08. */
function ipob_publisher_slot_id( $dt = null ) {
	$dt = $dt ? clone $dt : ipob_publisher_get_ist_time();
	$dt->setTimezone( new DateTimeZone( 'Asia/Kolkata' ) );
	return $dt->format( 'Y-m-d\TH' );
}

function ipob_publisher_valid_slot( $slot ) {
	return is_string( $slot ) && preg_match( '/^\d{4}-\d{2}-\d{2}T\d{2}$/', $slot );
}

/** [start, end) of the slot as GMT 'Y-m-d H:i:s'. */
function ipob_publisher_slot_bounds( $slot ) {
	$start = new DateTime( str_replace( 'T', ' ', $slot ) . ':00:00', new DateTimeZone( 'Asia/Kolkata' ) );
	$start->setTimezone( new DateTimeZone( 'UTC' ) );
	$end = clone $start;
	$end->modify( '+1 hour' );
	return array( $start->format( 'Y-m-d H:i:s' ), $end->format( 'Y-m-d H:i:s' ) );
}

/** ID of the first post published in the slot, or 0. */
function ipob_publisher_slot_post( $slot ) {
	global $wpdb;
	list( $from, $to ) = ipob_publisher_slot_bounds( $slot );
	return (int) $wpdb->get_var( $wpdb->prepare(
		"SELECT ID FROM {$wpdb->posts} WHERE post_type = 'post' AND post_status = 'publish'
		 AND post_date_gmt >= %s AND post_date_gmt < %s ORDER BY post_date_gmt ASC LIMIT 1",
		$from, $to
	) );
}

/* ---------------------------------------------------------------- slot lock */

/**
 * array( granted, holder, reason ). add_option() is atomic on the unique option name, so two layers asking at the
 * same moment cannot both get the slot; an expired lock (TTL) is taken over.
 */
function ipob_publisher_slot_lock( $slot, $layer, $ttl = 900 ) {
	if ( ! ipob_publisher_valid_slot( $slot ) || ! in_array( $layer, IPOB_PUBLISHER_LAYERS, true ) ) {
		return array( false, '', 'invalid slot or layer' );
	}
	$post = ipob_publisher_slot_post( $slot );
	if ( $post ) {
		return array( false, '', sprintf( 'slot %s already has post #%d', $slot, $post ) );
	}
	$ttl  = max( 60, min( 3600, (int) $ttl ) );
	$name = 'ipob_slot_lock_' . str_replace( array( '-', 'T' ), '', $slot );
	$want = array( 'layer' => $layer, 'expires' => time() + $ttl );
	if ( add_option( $name, $want, '', 'no' ) ) {
		return array( true, $layer, sprintf( 'slot %s locked by %s', $slot, $layer ) );
	}
	wp_cache_delete( $name, 'options' );
	$cur = get_option( $name );
	if ( ! is_array( $cur ) || $cur['layer'] === $layer || (int) $cur['expires'] < time() ) {
		update_option( $name, $want, 'no' );
		return array( true, $layer, sprintf( 'slot %s locked by %s', $slot, $layer ) );
	}
	// A holder that reported a non-publishing outcome has given the slot up: the next layer may take
	// over at once instead of waiting for the TTL. Without this, L1 grabbing the lock and then failing
	// to generate blocked L2 for the whole hour (observed 14-15 Nov 2026: L2 = "held by L1", slot empty).
	$holder_outcome = ipob_publisher_outcomes( $slot )[ $cur['layer'] ]['outcome'] ?? '';
	if ( '' !== $holder_outcome && ! in_array( $holder_outcome, array( 'published', 'redispatched' ), true ) ) {
		update_option( $name, $want, 'no' );
		return array( true, $layer, sprintf( 'slot %s taken over from %s (%s)', $slot, $cur['layer'], $holder_outcome ) );
	}
	return array( false, $cur['layer'], sprintf( 'slot %s held by %s for %d more s', $slot, $cur['layer'], (int) $cur['expires'] - time() ) );
}

/** Deletes lock options older than two days. */
function ipob_publisher_cleanup_locks() {
	global $wpdb;
	$cut = gmdate( 'YmdH', time() + 19800 - 2 * DAY_IN_SECONDS );
	$rows = $wpdb->get_col( "SELECT option_name FROM {$wpdb->options} WHERE option_name LIKE 'ipob\\_slot\\_lock\\_%'" );
	foreach ( (array) $rows as $n ) {
		if ( substr( $n, 15 ) < $cut ) {
			delete_option( $n );
		}
	}
}

/* ---------------------------------------------------------------- outcomes */

function ipob_publisher_record_outcome( $slot, $layer, $outcome, $reason = '', $posts = array() ) {
	if ( ! ipob_publisher_valid_slot( $slot ) || ! in_array( $layer, IPOB_PUBLISHER_LAYERS, true ) ) {
		return false;
	}
	$all = get_option( IPOB_PUBLISHER_OUTCOME, array() );
	$all = is_array( $all ) ? $all : array();
	$all[ $slot ][ $layer ] = array(
		'outcome' => sanitize_key( $outcome ),
		'reason'  => substr( sanitize_text_field( (string) $reason ), 0, 300 ),
		'posts'   => array_map( 'intval', (array) $posts ),
		'at'      => ipob_publisher_get_ist_time()->format( 'Y-m-d H:i' ),
	);
	krsort( $all );
	update_option( IPOB_PUBLISHER_OUTCOME, array_slice( $all, 0, 72, true ), 'no' );
	return true;
}

function ipob_publisher_outcomes( $slot = '' ) {
	$all = get_option( IPOB_PUBLISHER_OUTCOME, array() );
	$all = is_array( $all ) ? $all : array();
	return $slot ? ( $all[ $slot ] ?? array() ) : $all;
}

/* ---------------------------------------------------------------- observer */

function ipob_publisher_observer_enabled() {
	return in_array( get_option( 'ipob_publisher_observer_enabled', '1' ), array( '1', 1, true, 'yes' ), true );
}

/**
 * Pure decision for the current slot: 'none' | 'dispatch_recovery' | 'dispatch_backup' | 'self_publish'.
 * $state: dispatched (bool), dispatch_failed (bool), self_tried (bool).
 */
function ipob_publisher_observer_decide( $minute, $has_post, $l1_outcome, $state ) {
	if ( $has_post || $minute < 25 ) {
		return 'none';
	}
	if ( empty( $state['dispatched'] ) && empty( $state['dispatch_failed'] ) && $minute < 40 ) {
		return 'api_error' === $l1_outcome ? 'dispatch_backup' : 'dispatch_recovery';
	}
	if ( ( $minute >= 40 || ! empty( $state['dispatch_failed'] ) ) && empty( $state['self_tried'] ) ) {
		return 'self_publish';
	}
	return 'none';
}

/** One observer pass; returns what it did (also stored for the admin page). $dry: decide only. */
function ipob_publisher_observe( $dry = false, $now = null ) {
	$now    = $now ? $now : ipob_publisher_get_ist_time();
	$hour   = (int) $now->format( 'G' );
	$minute = (int) $now->format( 'i' );
	$slot   = ipob_publisher_slot_id( $now );
	$out    = array( 'slot' => $slot, 'action' => 'none', 'detail' => '' );

	if ( ! $dry ) {
		ipob_publisher_alert_missed_slots( $now );
	}
	if ( ! ipob_publisher_observer_enabled() ) {
		$out['detail'] = 'observer disabled in settings';
		return $out;
	}
	if ( $hour < 7 || $hour > 23 || ( 23 === $hour && $minute > 40 ) ) {
		$out['detail'] = 'outside 07:00-23:40 IST';
		return $out;
	}
	$cap = (int) get_option( 'ipob_publisher_daily_cap', 21 );
	if ( ipob_publisher_get_today_count() >= $cap ) {
		$out['detail'] = 'daily cap reached';
		return $out;
	}
	// Cap fallback evergreen guides at maximum 2 per IST day
	$evergreen_today = (int) get_option( 'ipob_publisher_evergreen_today_count_' . $now->format( 'Y-m-d' ), 0 );
	if ( $evergreen_today >= 2 ) {
		$out['detail'] = 'maximum 2 fallback evergreen posts reached for today';
		return $out;
	}
	// Minimum 25 minutes gap since last published post
	$latest = ipob_publisher_get_latest_post();
	if ( $latest && ! empty( $latest['timestamp'] ) ) {
		$diff_min = ( $now->getTimestamp() - (int) $latest['timestamp'] ) / 60;
		if ( $diff_min < 25 ) {
			$out['detail'] = sprintf( 'cooldown: last post was %d min ago (min 25 min gap)', (int) $diff_min );
			return $out;
		}
	}
	$states = get_option( IPOB_PUBLISHER_L2STATE, array() );
	$states = is_array( $states ) ? $states : array();
	$state  = $states[ $slot ] ?? array();
	$l1     = ipob_publisher_outcomes( $slot )['L1']['outcome'] ?? '';
	$post   = ipob_publisher_slot_post( $slot );
	$action = ipob_publisher_observer_decide( $minute, (bool) $post, $l1, $state );
	$out['action'] = $action;
	$out['detail'] = $post ? sprintf( 'slot has post #%d', $post ) : ( $l1 ? "L1 reported: $l1" : 'no L1 outcome yet' );
	if ( $dry || 'none' === $action ) {
		return $out;
	}

	if ( 'dispatch_recovery' === $action || 'dispatch_backup' === $action ) {
		$inputs = 'dispatch_backup' === $action ? array( 'model' => 'backup', 'recovery' => 'true' ) : array( 'recovery' => 'true' );
		$res    = ipob_publisher_dispatch_github( '', false, $inputs + array( 'source' => 'wp-observer' ) );
		if ( is_wp_error( $res ) ) {
			$state['dispatch_failed'] = true;
			$out['detail']            = 'dispatch failed: ' . $res->get_error_message();
			ipob_publisher_record_outcome( $slot, 'L2', 'dispatch_failed', $out['detail'] );
			// GitHub can't be reached: publish now instead of waiting for :40.
			$states[ $slot ] = $state;
			update_option( IPOB_PUBLISHER_L2STATE, array_slice( $states, -24, null, true ), 'no' );
			return ipob_publisher_observe( false, $now );
		}
		$state['dispatched'] = true;
		$out['detail']       = 'L1 re-dispatched (' . http_build_query( $inputs, '', ', ' ) . ')';
		ipob_publisher_record_outcome( $slot, 'L2', 'redispatched', $out['detail'] );
	} else {
		$state['self_tried'] = true;
		$res = ipob_publisher_publish_evergreen( false, $slot );
		$out['detail'] = is_wp_error( $res ) ? 'self-publish failed: ' . $res->get_error_message()
			: sprintf( 'published evergreen guide #%d', $res['id'] );
	}
	$states[ $slot ] = $state;
	update_option( IPOB_PUBLISHER_L2STATE, array_slice( $states, -24, null, true ), 'no' );
	update_option( 'ipob_publisher_observer_last', $out + array( 'at' => $now->format( 'Y-m-d H:i' ) ), 'no' );
	return $out;
}

/* ---------------------------------------------------------------- evergreen generator */

function ipob_publisher_bank() {
	static $bank = null;
	if ( null === $bank ) {
		$file = IPOB_PUBLISHER_DIR . 'data/evergreen-bank.json';
		$bank = file_exists( $file ) ? json_decode( (string) file_get_contents( $file ), true ) : array();
		$bank = is_array( $bank ) ? $bank : array();
	}
	return $bank;
}

/** Distinctive words, same rule as research/evergreen_bank.py. */
function ipob_publisher_topic_words( $text ) {
	$generic = array( 'the', 'and', 'of', 'for', 'in', 'a', 'an', 'ipo', 'ipos', 'explained', 'basics', 'rules', 'how',
		'what', 'to', 'vs', 'with', 'your', 'is', 'on', 'by' );
	preg_match_all( '/[a-z0-9+]+/', strtolower( (string) $text ), $m );
	return array_values( array_unique( array_filter( $m[0], function ( $w ) use ( $generic ) {
		return strlen( $w ) > 2 && ! in_array( $w, $generic, true );
	} ) ) );
}

/** Next bank topic: not used in the 30-day window, no post with its slug, not covered by a recent title or duplicate cluster. */
function ipob_publisher_pick_topic() {
	$bank  = ipob_publisher_bank();
	$days  = 30; // strict 30-day repeat and near-duplicate window per Round 2 orders
	$used  = get_option( 'ipob_publisher_evergreen_used', array() );
	$used  = is_array( $used ) ? $used : array();
	$recent_posts = get_posts( array(
		'numberposts' => 400, 'post_status' => array( 'publish', 'draft', 'future' ), 'fields' => 'ids',
		'date_query'  => array( array( 'after' => $days . ' days ago' ) ),
	) );
	$titles = array_map( 'get_the_title', $recent_posts );
	$slugs  = array_map( function( $pid ) { $p = get_post( $pid ); return $p ? $p->post_name : ''; }, $recent_posts );
	$topics = (array) ( $bank['topics'] ?? array() );
	usort( $topics, function ( $a, $b ) use ( $used ) {
		return strcmp( $used[ $a['id'] ] ?? '0000-00-00', $used[ $b['id'] ] ?? '0000-00-00' );
	} );
	$today = ipob_publisher_get_ist_time()->format( 'Y-m-d' );
	foreach ( $topics as $t ) {
		if ( ! empty( $used[ $t['id'] ] ) && ( strtotime( $today ) - strtotime( $used[ $t['id'] ] ) ) < $days * DAY_IN_SECONDS ) {
			continue;
		}
		$target_slug = sanitize_title( $t['title'] );
		if ( in_array( $target_slug, $slugs, true ) || get_page_by_path( $target_slug, OBJECT, 'post' ) ) {
			continue;
		}
		$want    = ipob_publisher_topic_words( $t['topic'] );
		$covered = false;
		foreach ( $titles as $title ) {
			$have = ipob_publisher_topic_words( html_entity_decode( $title ) );
			if ( strtolower( trim( html_entity_decode( $title ) ) ) === strtolower( $t['title'] )
				|| ( $want && count( array_intersect( $want, $have ) ) >= 2 ) ) {
				$covered = true;
				break;
			}
		}
		if ( ! $covered ) {
			return $t;
		}
	}
	return null;
}

function ipob_publisher_gemini_key() {
	return defined( 'IPOB_GEMINI_KEY' ) ? IPOB_GEMINI_KEY : (string) get_option( 'ipob_publisher_gemini_key', '' );
}

/** array( excerpt, content_html ) from Gemini (2 models, 2 tries each on 429 / 5xx), or WP_Error. */
function ipob_publisher_gemini_article( $topic, $brief ) {
	$key = ipob_publisher_gemini_key();
	if ( '' === $key ) {
		return new WP_Error( 'no_key', 'No Gemini API key in IPO Publisher settings' );
	}
	$prompt = "Write an original investor-education article for ipobulletin.com.\nHeadline (fixed): {$topic['title']}\n"
		. "Topic: {$topic['topic']}\nBrief: {$brief}\n"
		. "Length 700-1000 words, plain English, Indian retail investors. HTML only: <h2>, <h3>, <p>, <ul>, <li>, <table>. "
		. "No calendar dates, no company names, no GMP or price figures for a real issue, no buy/sell advice. "
		. 'Return JSON: {"excerpt": "one or two sentences", "content_html": "..."}';
	$body = wp_json_encode( array(
		'contents'         => array( array( 'parts' => array( array( 'text' => $prompt ) ) ) ),
		'generationConfig' => array( 'temperature' => 0.4, 'responseMimeType' => 'application/json' ),
	) );
	$last = 'no response';
	foreach ( array( 'gemini-3.8-flash', 'gemini-3.5-flash' ) as $model ) {
		for ( $try = 0; $try < 2; $try++ ) {
			$res = wp_remote_post( "https://generativelanguage.googleapis.com/v1beta/models/{$model}:generateContent", array(
				'headers' => array( 'Content-Type' => 'application/json', 'x-goog-api-key' => $key ),
				'body'    => $body,
				'timeout' => 90,
			) );
			$code = is_wp_error( $res ) ? 0 : (int) wp_remote_retrieve_response_code( $res );
			if ( 200 === $code ) {
				$data = json_decode( wp_remote_retrieve_body( $res ), true );
				$text = $data['candidates'][0]['content']['parts'][0]['text'] ?? '';
				$art  = json_decode( preg_replace( '/^```(?:json)?|```$/m', '', trim( $text ) ), true );
				if ( is_array( $art ) && ! empty( $art['content_html'] ) ) {
					return array( (string) ( $art['excerpt'] ?? '' ), (string) $art['content_html'], $model );
				}
				$last = "$model returned no article";
				break;
			}
			$last = is_wp_error( $res ) ? $res->get_error_message() : "$model HTTP $code";
			if ( $code && ! in_array( $code, array( 429, 500, 502, 503, 504 ), true ) ) {
				break;
			}
			if ( ! defined( 'IPOB_PUBLISHER_NO_SLEEP' ) ) {
				sleep( 2 + 4 * $try );
			}
		}
	}
	return new WP_Error( 'gemini', 'Gemini: ' . $last );
}

/** '' when the article is fit to publish, else why not. */
function ipob_publisher_check_article( $html ) {
	$text  = trim( preg_replace( '/\s+/', ' ', wp_strip_all_tags( $html ) ) );
	$words = str_word_count( $text );
	if ( $words < 400 ) {
		return "only $words words";
	}
	$mon = '(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*';
	if ( preg_match( "/\\b\\d{1,2}(st|nd|rd|th)?\\s+(of\\s+)?$mon\\b|\\b$mon\\s+\\d{1,2}\\b|\\b20\\d\\d-\\d\\d-\\d\\d\\b/i", $text, $m ) ) {
		return 'states a calendar date ("' . $m[0] . '")';
	}
	return '';
}

/** Featured image: unique media flagged _ipob_evergreen_pool only. Never recycle another post's featured image. */
function ipob_publisher_pool_image() {
	$pool = get_posts( array( 'post_type' => 'attachment', 'post_mime_type' => 'image', 'post_status' => 'inherit',
		'numberposts' => 50, 'fields' => 'ids', 'meta_key' => '_ipob_evergreen_pool', 'meta_value' => '1' ) );
	if ( ! $pool ) {
		return 0; // Never fall back to recycling recent post thumbnails
	}
	$recent = array_map( 'intval', (array) get_option( 'ipob_publisher_pool_recent', array() ) );
	$fresh  = array_values( array_diff( array_unique( $pool ), $recent ) );
	$pick   = $fresh ? $fresh[ array_rand( $fresh ) ] : 0;
	if ( $pick ) {
		update_option( 'ipob_publisher_pool_recent', array_slice( array_merge( array( $pick ), $recent ), 0, 15 ), 'no' );
	}
	return (int) $pick;
}

/**
 * Writes and (unless $dry_run) publishes one evergreen guide for $slot. Returns array( id, title, ... ) or WP_Error.
 * Dry run: picks the topic, calls Gemini and checks the article, but creates nothing and takes no lock.
 */
function ipob_publisher_publish_evergreen( $dry_run = false, $slot = '' ) {
	$slot = $slot ? $slot : ipob_publisher_slot_id();
	$fail = function ( $why ) use ( $slot, $dry_run ) {
		if ( ! $dry_run ) {
			ipob_publisher_record_outcome( $slot, 'L2', 'failed', $why );
		}
		return new WP_Error( 'evergreen', $why );
	};
	if ( ipob_publisher_get_today_count() >= (int) get_option( 'ipob_publisher_daily_cap', 21 ) ) {
		return $fail( 'daily cap reached' );
	}
	if ( ! $dry_run ) {
		list( $granted, , $why ) = ipob_publisher_slot_lock( $slot, 'L2', 900 );
		if ( ! $granted ) {
			return $fail( $why );
		}
	}
	$topic = ipob_publisher_pick_topic();
	if ( ! $topic ) {
		return $fail( 'no unused evergreen topic' );
	}
	$art = ipob_publisher_gemini_article( $topic, (string) ( ipob_publisher_bank()['brief'] ?? '' ) );
	if ( is_wp_error( $art ) ) {
		return $fail( $art->get_error_message() );
	}
	list( $excerpt, $html, $model ) = $art;
	$html = wp_kses_post( $html );
	$bad  = ipob_publisher_check_article( $html );
	if ( $bad ) {
		return $fail( "article rejected: $bad" );
	}
	$html .= '<p><em>SEBI Compliance &amp; Statutory Disclaimer: this guide is for education only and is not '
		. 'investment advice. IPO Bulletin is not a SEBI-registered investment adviser. Rules referred to are set by '
		. 'SEBI, NSE and BSE; check the latest circulars before you apply.</em></p>';
	$result = array( 'id' => 0, 'title' => $topic['title'], 'topic' => $topic['id'], 'model' => $model,
		'words' => str_word_count( wp_strip_all_tags( $html ) ), 'dry_run' => (bool) $dry_run );
	if ( $dry_run ) {
		return $result;
	}
	$cat = get_cat_ID( 'IPO Guides' );
	if ( ! $cat ) {
		$t   = wp_insert_term( 'IPO Guides', 'category' );
		$cat = is_wp_error( $t ) ? 0 : (int) $t['term_id'];
	}
	$author = (int) get_option( 'ipob_publisher_author', 0 );
	if ( ! $author ) {
		$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
		$author = $admins ? (int) $admins[0] : 1;
	}
	$id = wp_insert_post( array(
		'post_title' => $topic['title'], 'post_name' => sanitize_title( $topic['title'] ), 'post_content' => $html,
		'post_excerpt' => sanitize_text_field( $excerpt ), 'post_status' => 'publish', 'post_author' => $author,
		'post_category' => $cat ? array( $cat ) : array(),
	), true );
	if ( is_wp_error( $id ) ) {
		return $fail( 'post not created: ' . $id->get_error_message() );
	}
	$img = ipob_publisher_pool_image();
	if ( $img ) {
		set_post_thumbnail( $id, $img );
	}
	update_post_meta( $id, '_ipob_layer', 'L2' );
	$used = get_option( 'ipob_publisher_evergreen_used', array() );
	$used = is_array( $used ) ? $used : array();
	$used[ $topic['id'] ] = ipob_publisher_get_ist_time()->format( 'Y-m-d' );
	update_option( 'ipob_publisher_evergreen_used', $used, 'no' );
	$today_str = ipob_publisher_get_ist_time()->format( 'Y-m-d' );
	$evergreen_today_key = 'ipob_publisher_evergreen_today_count_' . $today_str;
	update_option( $evergreen_today_key, (int) get_option( $evergreen_today_key, 0 ) + 1, 'no' );
	ipob_publisher_record_outcome( $slot, 'L2', 'published', $topic['title'], array( $id ) );
	return array_merge( $result, array( 'id' => (int) $id ) );
}

/* ---------------------------------------------------------------- alert: every layer missed */

/**
 * The previous slot inside the window ended with no post: email the owner once per gap (keyed by the newest post),
 * with what each layer reported.
 */
function ipob_publisher_alert_missed_slots( $now ) {
	$prev = clone $now;
	$prev->modify( '-1 hour' );
	$h = (int) $prev->format( 'G' );
	if ( $h < 7 || $h >= 23 || (int) $now->format( 'i' ) < 5 ) {
		return false;
	}
	$slot = ipob_publisher_slot_id( $prev );
	if ( ipob_publisher_slot_post( $slot ) || ipob_publisher_get_today_count() >= (int) get_option( 'ipob_publisher_daily_cap', 21 ) ) {
		return false;
	}
	$latest = ipob_publisher_get_latest_post();
	$gap    = $latest ? (string) $latest['id'] : 'none';
	if ( get_option( 'ipob_publisher_gap_alerted', '' ) === $gap ) {
		return false;
	}
	$lines = array( "No post was published in the $slot:00 IST slot by any publisher.", '' );
	foreach ( IPOB_PUBLISHER_LAYERS as $layer ) {
		$o = ipob_publisher_outcomes( $slot )[ $layer ] ?? null;
		$lines[] = $o ? sprintf( '%s: %s - %s (%s IST)', $layer, $o['outcome'], $o['reason'], $o['at'] ) : "$layer: no report";
	}
	if ( $latest ) {
		$lines[] = '';
		$lines[] = sprintf( 'Newest post: %s (%s %s IST)', $latest['url'], $latest['date_ist'], $latest['time_ist'] );
	}
	$lines[] = '';
	$lines[] = 'WordPress → IPO Publisher shows the per-layer table. You get one email per gap.';
	$to = sanitize_email( get_option( 'ipob_publisher_alert_email', get_option( 'admin_email' ) ) );
	update_option( 'ipob_publisher_gap_alerted', $gap, 'no' );
	return $to ? wp_mail( $to, 'IPO Bulletin: a publishing slot was missed by all publishers', implode( "\n", $lines ) ) : false;
}

/* ---------------------------------------------------------------- cron, REST, admin table */

add_filter( 'cron_schedules', function ( $s ) {
	$s['ipob_every_5_minutes'] = array( 'interval' => 300, 'display' => 'Every 5 Minutes (IPO observer)' );
	return $s;
} );
add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'ipob_publisher_observer_cron' ) ) {
		wp_schedule_event( time() + 60, 'ipob_every_5_minutes', 'ipob_publisher_observer_cron' );
	}
	if ( ! wp_next_scheduled( 'ipob_publisher_lock_cleanup' ) ) {
		wp_schedule_event( time() + 3600, 'daily', 'ipob_publisher_lock_cleanup' );
	}
} );
add_action( 'ipob_publisher_observer_cron', function () {
	ipob_publisher_observe();
} );
add_action( 'ipob_publisher_lock_cleanup', 'ipob_publisher_cleanup_locks' );

add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-publisher/v1', '/slot-lock', array(
		'methods'             => 'POST',
		'callback'            => function ( WP_REST_Request $r ) {
			list( $ok, $holder, $why ) = ipob_publisher_slot_lock( (string) $r['slot'], (string) $r['layer'], (int) ( $r['ttl'] ?: 900 ) );
			return new WP_REST_Response( array( 'granted' => $ok, 'holder' => $holder, 'reason' => $why ), $ok ? 200 : 409 );
		},
		'permission_callback' => 'ipob_publisher_admin_only',
	) );
	register_rest_route( 'ipob-publisher/v1', '/outcome', array(
		array(
			'methods'             => 'POST',
			'callback'            => function ( WP_REST_Request $r ) {
				$ok = ipob_publisher_record_outcome( (string) $r['slot'], (string) $r['layer'], (string) $r['outcome'],
					(string) $r['reason'], (array) $r['posts'] );
				return new WP_REST_Response( array( 'saved' => $ok ), $ok ? 200 : 400 );
			},
			'permission_callback' => 'ipob_publisher_admin_only',
		),
		array(
			'methods'             => 'GET',
			'callback'            => function ( WP_REST_Request $r ) {
				$slot = (string) $r['slot'];
				return rest_ensure_response( $slot ? array( $slot => ipob_publisher_outcomes( $slot ) ) : ipob_publisher_outcomes() );
			},
			'permission_callback' => 'ipob_publisher_admin_only',
		),
	) );
	register_rest_route( 'ipob-publisher/v1', '/observer', array(
		'methods'             => array( 'GET', 'POST' ),
		'callback'            => function ( WP_REST_Request $r ) {
			$run = 'POST' === $r->get_method() && '1' === (string) $r['run'];
			return rest_ensure_response( ipob_publisher_observe( ! $run ) );
		},
		'permission_callback' => 'ipob_publisher_admin_only',
	) );
	register_rest_route( 'ipob-publisher/v1', '/generate-evergreen', array(
		'methods'             => 'POST',
		'callback'            => function ( WP_REST_Request $r ) {
			$dry = '0' !== (string) ( $r['dry_run'] ?? '1' );                 // dry run unless dry_run=0
			$res = ipob_publisher_publish_evergreen( $dry );
			return is_wp_error( $res ) ? new WP_REST_Response( array( 'ok' => false, 'reason' => $res->get_error_message() ), 200 )
				: rest_ensure_response( array( 'ok' => true ) + $res );
		},
		'permission_callback' => 'ipob_publisher_admin_only',
	) );
} );

/** Per-layer status table for the last $n slots (admin page). */
function ipob_publisher_render_layers_table( $n = 8 ) {
	$all  = ipob_publisher_outcomes();
	$now  = ipob_publisher_get_ist_time();
	$rows = array();
	for ( $i = 0; $i < $n; $i++ ) {
		$dt = clone $now;
		$dt->modify( "-$i hour" );
		$h = (int) $dt->format( 'G' );
		if ( $h >= 7 && $h < 23 ) {
			$rows[] = ipob_publisher_slot_id( $dt );
		}
	}
	echo '<h2>Publishing layers (last slots)</h2><table class="widefat striped" style="max-width:960px"><thead><tr>'
		. '<th>Slot (IST)</th><th>Post</th><th>L1 GitHub</th><th>L2 WordPress</th><th>L3 Cloud Run</th></tr></thead><tbody>';
	foreach ( $rows as $slot ) {
		$post = ipob_publisher_slot_post( $slot );
		echo '<tr><td>' . esc_html( str_replace( 'T', ' ', $slot ) . ':00' ) . '</td><td>'
			. ( $post ? '<a href="' . esc_url( get_permalink( $post ) ) . '">#' . (int) $post . '</a>' : '&mdash;' ) . '</td>';
		foreach ( IPOB_PUBLISHER_LAYERS as $layer ) {
			$o = $all[ $slot ][ $layer ] ?? null;
			echo '<td>' . ( $o ? '<strong>' . esc_html( $o['outcome'] ) . '</strong><br><small>' . esc_html( $o['reason'] )
				. ' (' . esc_html( substr( $o['at'], 11 ) ) . ')</small>' : '&mdash;' ) . '</td>';
		}
		echo '</tr>';
	}
	echo '</tbody></table>';
	$last = get_option( 'ipob_publisher_observer_last', array() );
	if ( $last ) {
		echo '<p><small>Observer last acted ' . esc_html( $last['at'] ?? '' ) . ': ' . esc_html( $last['action'] ?? '' )
			. ' &mdash; ' . esc_html( $last['detail'] ?? '' ) . '</small></p>';
	}
}
