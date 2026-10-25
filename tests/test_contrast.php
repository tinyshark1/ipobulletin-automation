<?php
/**
 * Part 5 & N27 §6: Contrast AA check by computed values.
 * WCAG AA requires >= 4.5:1 for normal body and table text, >= 3:1 for large/bold chip text.
 *
 *     php tests/test_contrast.php
 */
$GLOBALS['x'] = array( 'pass' => 0, 'fail' => 0 );
function check( $l, $c, $d = '' ) { if ( $c ) { $GLOBALS['x']['pass']++; echo "PASS $l\n"; } else { $GLOBALS['x']['fail']++; echo "FAIL $l $d\n"; } }

function lum( $hex ) {
	$hex = ltrim( $hex, '#' );
	if ( 3 === strlen( $hex ) ) { $hex = $hex[0].$hex[0].$hex[1].$hex[1].$hex[2].$hex[2]; }
	$r = hexdec( substr( $hex, 0, 2 ) ) / 255;
	$g = hexdec( substr( $hex, 2, 2 ) ) / 255;
	$b = hexdec( substr( $hex, 4, 2 ) ) / 255;
	$f = function ( $c ) { return $c <= 0.03928 ? $c / 12.92 : pow( ( $c + 0.055 ) / 1.055, 2.4 ); };
	return 0.2126 * $f( $r ) + 0.7152 * $f( $g ) + 0.0722 * $f( $b );
}
function contrast( $a, $b ) {
	$l1 = lum( $a ); $l2 = lum( $b );
	$hi = max( $l1, $l2 ); $lo = min( $l1, $lo = $l2 );
	return ( $hi + 0.05 ) / ( $lo + 0.05 );
}

// 1. Chip foreground colours from style.css (text colour on a light card)
$pairs = array(
	'Open green'         => '#047857',
	'Upcoming blue'      => '#3b82f6',
	'Closed amber'       => '#b45309',
	'Allotment violet'   => '#7c3aed',
	'Listed grey'        => '#475569',
	'Link blue'          => '#3b82f6',
	'Brand accent'       => '#3b82f6',
);
foreach ( $pairs as $label => $fg ) {
	$ratio = contrast( $fg, '#ffffff' );
	check( "$label on white is >= 3:1 (large/bold)", $ratio >= 3.0, sprintf( '%.2f', $ratio ) );
}

$dark = contrast( '#e2e8f0', '#0f172a' );   // body text on a dark header
check( 'light text on the dark navy header is AA', $dark >= 4.5, sprintf( '%.2f', $dark ) );

// 2. N27 §6: Table header contrast tests (>= 4.5:1 AA for both light and dark mode)
// Light mode: text-main (#0F172A) on bg-surface (#FFFFFF)
$th_light = contrast( '#0f172a', '#ffffff' );
check( 'Light mode table header text on white surface is AA (>= 4.5:1)', $th_light >= 4.5, sprintf( '%.2f:1', $th_light ) );

// Light mode: text-main (#0F172A) on bg-page (#F8FAFC)
$th_light_page = contrast( '#0f172a', '#f8fafc' );
check( 'Light mode table header text on page bg is AA (>= 4.5:1)', $th_light_page >= 4.5, sprintf( '%.2f:1', $th_light_page ) );

// Dark mode: text-main (#F8FAFC) on bg-card (#1E293B)
$th_dark_card = contrast( '#f8fafc', '#1e293b' );
check( 'Dark mode table header text on dark card is AA (>= 4.5:1)', $th_dark_card >= 4.5, sprintf( '%.2f:1', $th_dark_card ) );

// Dark mode: text-main (#F8FAFC) on bg-surface (#111827)
$th_dark_surface = contrast( '#f8fafc', '#111827' );
check( 'Dark mode table header text on dark surface is AA (>= 4.5:1)', $th_dark_surface >= 4.5, sprintf( '%.2f:1', $th_dark_surface ) );

// Dark mode: text-muted (#94A3B8) on bg-card (#1E293B)
$muted_dark = contrast( '#94a3b8', '#1e293b' );
check( 'Dark mode muted label text on dark card is AA (>= 4.5:1)', $muted_dark >= 4.5, sprintf( '%.2f:1', $muted_dark ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['x']['fail'] ? 'FAILURES: ' . $GLOBALS['x']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['x']['pass'] . " assertions)\n";
exit( $GLOBALS['x']['fail'] ? 1 : 0 );
