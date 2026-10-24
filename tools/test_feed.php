<?php
require 'scratch/wordpress/wp-load.php';
$posts = get_posts( array( 'numberposts' => 7, 'post_status' => 'publish' ) );
$feed = array_slice( $posts, 1 );
foreach ( $feed as $p ) {
	$thumb = ipob_get_safe_post_thumbnail_html( $p->ID );
	echo $p->ID . " | " . $p->post_title . " -> " . ( empty( $thumb ) ? "EMPTY (COLLAPSED)" : "HAS_THUMB" ) . PHP_EOL;
}
