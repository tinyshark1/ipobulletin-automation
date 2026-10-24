<?php
require 'scratch/wordpress/wp-load.php';
$posts = get_posts( array( 'numberposts' => 10, 'post_status' => 'publish' ) );
foreach ( $posts as $p ) {
	$raw_len = strlen( $p->post_content );
	$filtered = apply_filters( 'the_content', $p->post_content );
	$filt_len = strlen( (string) $filtered );
	echo "Post {$p->ID}: Raw = {$raw_len} chars, Filtered = {$filt_len} chars" . PHP_EOL;
}
