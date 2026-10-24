<?php
require 'scratch/wordpress/wp-load.php';
$posts = get_posts( array( 'numberposts' => 1 ) );
if ( ! empty( $posts ) ) {
	$p = $posts[0];
	echo "post_date: " . $p->post_date . PHP_EOL;
	$clean_date = str_replace( 'T', ' ', $p->post_date );
	$time_val = date( 'H:i', strtotime( $clean_date ) );
	echo "date('H:i'): " . $time_val . PHP_EOL;
}
