<?php
/**
 * Part 11: the same line for any PHP email template. Pure: given rows and an optional "today", it returns the
 * one line the site and the email share. Does not touch ipob-mail send logic.
 */
function ipob_open_line( $rows, $today = '' ) {
	$today_d = '' !== $today ? date_create( substr( $today, 0, 10 ) ) : date_create( 'today' );
	$open = array();
	$soon = array();
	foreach ( (array) $rows as $r ) {
		if ( ! is_array( $r ) || empty( $r['name'] ) ) {
			continue;
		}
		$close = '' !== (string) ( $r['close_date'] ?? '' ) ? date_create( substr( (string) $r['close_date'], 0, 10 ) ) : false;
		if ( ! $close ) {
			continue;
		}
		$days = (int) date_diff( $today_d, $close )->format( '%r%a' );
		$name = trim( (string) $r['name'] );
		if ( $days <= 0 ) {
			$open[] = $name;
		} elseif ( $days <= 3 ) {
			$soon[] = $name . ' (' . date_format( $close, 'd M' ) . ')';
		}
	}
	$parts = array();
	if ( $open ) {
		$parts[] = 'Open today: ' . implode( ', ', $open );
	}
	if ( $soon ) {
		$parts[] = 'Closing soon: ' . implode( ', ', $soon );
	}
	return implode( ' · ', $parts );
}
