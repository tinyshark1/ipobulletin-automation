<?php
/**
 * IPOB Reader Accounts - Moderated Discussions & Anti-Spam Filtering
 * Enforces logged-in commenting, first-comment moderation, rate limits,
 * strict financial spam/pumping keyword filtering, unique reporter tracking,
 * DPDP data protection, and UGC schema.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Check if commenting is allowed for the current post/page context.
 * Comments only on IPO hubs, IPO articles and guides (not market posts) at launch.
 */
function ipob_accounts_is_commenting_allowed( $post_id = 0 ) {
	if ( ! $post_id ) {
		$post_id = get_the_ID();
	}
	if ( ! $post_id ) {
		return false;
	}

	// 1. Entity hubs allow comments
	if ( is_tax( 'ipo' ) || 'ipo' === get_post_type( $post_id ) ) {
		return true;
	}

	// 2. Check categories & tags for IPO articles / guides
	$categories = wp_get_post_categories( $post_id, array( 'fields' => 'slugs' ) );
	$tags       = wp_get_post_tags( $post_id, array( 'fields' => 'slugs' ) );

	$allowed_cats = array(
		'upcoming-ipos',
		'open-ipos',
		'listed-ipos',
		'ipo-news-analysis',
		'sme-ipo',
		'mainboard-ipo',
		'guides',
		'guide',
	);

	foreach ( $categories as $cat ) {
		if ( in_array( $cat, $allowed_cats, true ) ) {
			return true;
		}
	}

	// Market analysis pure posts are excluded at launch
	if ( in_array( 'market-analysis', $categories, true ) || in_array( 'market-news', $categories, true ) ) {
		return false;
	}

	// Living articles or posts with 'ipo' tag
	if ( in_array( 'ipo', $tags, true ) || get_post_meta( $post_id, '_ipob_living_article', true ) ) {
		return true;
	}

	return false;
}

/**
 * Filter: Preprocess comment.
 * Enforces: Logged-in readers only + Max 5 comments per hour per reader.
 */
add_filter( 'preprocess_comment', 'ipob_accounts_preprocess_comment' );

function ipob_accounts_preprocess_comment( $commentdata ) {
	// 1. Must be logged in
	if ( ! is_user_logged_in() ) {
		wp_die(
			esc_html__( 'Only logged-in readers can post comments. Please sign up or log in to participate.', 'ipob-accounts' ),
			esc_html__( 'Login Required', 'ipob-accounts' ),
			array( 'response' => 403, 'back_link' => true )
		);
	}

	$user_id = get_current_user_id();

	// 2. Check context restriction
	$post_id = intval( $commentdata['comment_post_ID'] ?? 0 );
	if ( ! ipob_accounts_is_commenting_allowed( $post_id ) && ! current_user_can( 'manage_options' ) ) {
		wp_die(
			esc_html__( 'Discussions are currently reserved for IPO filings, entity hubs, and guides.', 'ipob-accounts' ),
			esc_html__( 'Comments Closed', 'ipob-accounts' ),
			array( 'response' => 403, 'back_link' => true )
		);
	}

	// 3. Rate limit: Max 5 comments per hour per reader
	$hour_key = 'ipob_cmt_rl_' . $user_id . '_' . gmdate( 'YmdH' );
	$count    = intval( get_transient( $hour_key ) );
	if ( $count >= 5 && ! current_user_can( 'manage_options' ) ) {
		wp_die(
			esc_html__( 'You have reached the limit of 5 comments per hour. Please wait a short while.', 'ipob-accounts' ),
			esc_html__( 'Rate Limit Reached', 'ipob-accounts' ),
			array( 'response' => 429, 'back_link' => true )
		);
	}
	set_transient( $hour_key, $count + 1, 3600 );

	// 4. Overwrite author name with display name & sanitize
	$user = wp_get_current_user();
	$commentdata['comment_author']       = $user->display_name;
	$commentdata['comment_author_email'] = $user->user_email;
	$commentdata['comment_author_url']   = ''; // Never accept author website URL

	return $commentdata;
}

/**
 * Filter: Auto-moderation check.
 * Respects core spam/trash decisions, checks cached approved comment flag,
 * and holds comments containing pumping keywords, links, phone numbers,
 * social groups, or ALL CAPS.
 */
add_filter( 'pre_comment_approved', 'ipob_accounts_auto_moderation', 10, 2 );

function ipob_accounts_auto_moderation( $approved, $commentdata ) {
	// Respect core spam / trash / WP_Error decisions early
	if ( is_wp_error( $approved ) || 'spam' === $approved || 'trash' === $approved ) {
		return $approved;
	}

	// Administrators auto-approve
	if ( current_user_can( 'manage_options' ) ) {
		return 1;
	}

	$user_id = intval( $commentdata['user_id'] ?? 0 );
	$content = $commentdata['comment_content'] ?? '';

	// 1. First comment from each reader held for moderation (cached flag)
	if ( $user_id > 0 ) {
		$has_approved = get_user_meta( $user_id, '_ipob_has_approved_comment', true );
		if ( ! $has_approved ) {
			$approved_count = get_comments( array(
				'user_id' => $user_id,
				'status'  => 'approve',
				'count'   => true,
			) );
			if ( intval( $approved_count ) === 0 ) {
				return 0; // Hold for editorial moderation
			}
			update_user_meta( $user_id, '_ipob_has_approved_comment', 1 );
		}
	} else {
		return 0;
	}

	// 2. Auto-hold: Banned stock pumping/tipping keywords
	$banned_regex = '/\b(buy|sell|target|tip|tips|multibagger|sure[\-\s]?shot|guaranteed[\-\s]?returns?|pump|dump|call[\-\s]?put)\b/i';
	if ( preg_match( $banned_regex, $content ) ) {
		return 0; // Hold
	}

	// 3. Auto-hold: Any URLs / Links
	if ( preg_match( '/(https?:\/\/|www\.|\.com\b|\.in\b|\.org\b|\.net\b|\.co\b|\.xyz\b|\.io\b)/i', $content ) ) {
		return 0; // Hold
	}

	// 4. Auto-hold: Phone numbers (Indian 10-digit mobile or +91 format)
	if ( preg_match( '/\b(\+?91[\-\s]?)?[6-9]\d{9}\b/', $content ) ) {
		return 0; // Hold
	}

	// 5. Auto-hold: Telegram & WhatsApp groups/links/usernames
	if ( preg_match( '/(telegram|t\.me|whatsapp|wa\.me|join\s+group|dm\s+me)/i', $content ) ) {
		return 0; // Hold
	}

	// 6. Auto-hold: ALL CAPS (> 70% uppercase and length > 20)
	$letters_only = preg_replace( '/[^a-zA-Z]/', '', $content );
	if ( strlen( $letters_only ) > 20 ) {
		$uppercase_count = strlen( preg_replace( '/[^A-Z]/', '', $letters_only ) );
		if ( ( $uppercase_count / strlen( $letters_only ) ) > 0.70 ) {
			return 0; // Hold
		}
	}

	// 7. Auto-hold: Repeated words/phrases
	if ( preg_match( '/\b(\w+)\s+\1\s+\1\b/i', $content ) ) {
		return 0; // Hold
	}

	return 1; // Auto-approved!
}

/**
 * Cache '_ipob_has_approved_comment' when an editor approves a held comment.
 */
add_action( 'comment_unapproved_to_approved', 'ipob_accounts_on_comment_approved' );
add_action( 'transition_comment_status', 'ipob_accounts_on_comment_status_transition', 10, 3 );

function ipob_accounts_on_comment_approved( $comment ) {
	if ( $comment && ! empty( $comment->user_id ) ) {
		update_user_meta( $comment->user_id, '_ipob_has_approved_comment', 1 );
	}
}

function ipob_accounts_on_comment_status_transition( $new_status, $old_status, $comment ) {
	if ( 'approved' === $new_status && $comment && ! empty( $comment->user_id ) ) {
		update_user_meta( $comment->user_id, '_ipob_has_approved_comment', 1 );
	}
}

/**
 * AJAX: Report Comment for editorial moderation.
 * Tracks UNIQUE reporters per comment rather than raw click counter.
 */
add_action( 'wp_ajax_ipob_report_comment', 'ipob_accounts_handle_report_comment' );

function ipob_accounts_handle_report_comment() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Please log in to report a comment.' ) );
	}

	$comment_id = intval( $_POST['comment_id'] ?? 0 );
	if ( ! $comment_id ) {
		wp_send_json_error( array( 'message' => 'Invalid comment.' ) );
	}

	$comment = get_comment( $comment_id );
	if ( ! $comment ) {
		wp_send_json_error( array( 'message' => 'Comment not found.' ) );
	}

	$reporter_id = get_current_user_id();

	// 1. Self-report check
	if ( intval( $comment->user_id ) === $reporter_id ) {
		wp_send_json_error( array( 'message' => 'You cannot report your own comment.' ) );
	}

	// 2. Staff / Admin protection
	if ( user_can( $comment->user_id, 'edit_posts' ) || user_can( $comment->user_id, 'manage_options' ) ) {
		wp_send_json_error( array( 'message' => 'Staff and moderator comments cannot be reported.' ) );
	}

	// 3. Gating: Reporter must have at least one approved comment
	$reporter_approved = get_user_meta( $reporter_id, '_ipob_has_approved_comment', true );
	if ( ! $reporter_approved ) {
		$approved_count = get_comments( array(
			'user_id' => $reporter_id,
			'status'  => 'approve',
			'count'   => true,
		) );
		if ( intval( $approved_count ) > 0 ) {
			update_user_meta( $reporter_id, '_ipob_has_approved_comment', 1 );
			$reporter_approved = true;
		}
	}
	if ( ! $reporter_approved && ! user_can( $reporter_id, 'manage_options' ) ) {
		wp_send_json_error( array( 'message' => 'Only active commenters with an approved comment can report comments.' ) );
	}

	$reporters = get_comment_meta( $comment_id, '_ipob_unique_reporters', true );
	if ( ! is_array( $reporters ) ) {
		$reporters = array();
	}

	if ( ! in_array( $reporter_id, $reporters, true ) ) {
		$reporters[] = $reporter_id;
		update_comment_meta( $comment_id, '_ipob_unique_reporters', $reporters );
	}

	$unique_count = count( $reporters );
	update_comment_meta( $comment_id, '_ipob_report_count', $unique_count );

	// Auto-hold comment if 3 or more UNIQUE readers flag it
	if ( $unique_count >= 3 && '1' === strval( $comment->comment_approved ) ) {
		wp_set_comment_status( $comment_id, 'hold' );
	}

	wp_send_json_success( array(
		'message' => 'Thank you. This comment has been flagged for editorial review.',
		'reports' => $unique_count,
	) );
}

/**
 * Output UGC Comment Schema JSON-LD.
 */
function ipob_accounts_render_ugc_schema( $post_id ) {
	$comments = get_comments( array(
		'post_id' => $post_id,
		'status'  => 'approve',
		'number'  => 20,
	) );

	if ( empty( $comments ) ) {
		return;
	}

	$schema_items = array();
	foreach ( $comments as $c ) {
		$schema_items[] = array(
			'@type'         => 'Comment',
			'author'        => array(
				'@type' => 'Person',
				'name'  => esc_html( $c->comment_author ),
			),
			'datePublished' => esc_html( mysql2date( 'c', $c->comment_date ) ),
			'text'          => esc_html( wp_strip_all_tags( $c->comment_content ) ),
		);
	}

	$json_ld = array(
		'@context' => 'https://schema.org',
		'@type'    => 'DiscussionForumPosting',
		'@id'      => esc_url( get_permalink( $post_id ) ),
		'comment'  => $schema_items,
	);

	echo "\n<script type=\"application/ld+json\">" . wp_json_encode( $json_ld, JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT ) . "</script>\n";
}
