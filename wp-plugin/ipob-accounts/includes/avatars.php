<?php
/**
 * IPOB Reader Accounts - Avatars & Photo Uploads
 * Implements 10 bespoke SVG avatars, zero Gravatar leakage, secure 256x256 WebP
 * upload processing via wp_get_image_editor, EXIF stripping, daily rate limits,
 * avatar reporting, admin reset action, and first-comment gating.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Get upload directory for custom reader avatars.
 * Placed outside standard media library to avoid polluting public media feeds.
 */
function ipob_accounts_get_avatar_dir() {
	$upload_dir = wp_upload_dir();
	$avatar_dir = trailingslashit( $upload_dir['basedir'] ) . 'ipob-avatars';

	if ( ! file_exists( $avatar_dir ) ) {
		wp_mkdir_p( $avatar_dir );
		file_put_contents( $avatar_dir . '/index.php', '<?php // Silence is golden.' );
	}
	return $avatar_dir;
}

function ipob_accounts_get_avatar_base_url() {
	$upload_dir = wp_upload_dir();
	return trailingslashit( $upload_dir['baseurl'] ) . 'ipob-avatars/';
}

/**
 * Get deterministic default avatar ID (1 to 10) for any user ID or email.
 */
function ipob_accounts_get_default_avatar_id( $identifier ) {
	$hash = crc32( (string) $identifier );
	return ( abs( $hash ) % 10 ) + 1;
}

/**
 * Get reader avatar URL.
 * Never uses Gravatar.
 */
function ipob_get_reader_avatar_url( $user_id, $size = 256 ) {
	if ( ! $user_id ) {
		return IPOB_ACCOUNTS_URL . 'assets/avatars/avatar-1.svg';
	}

	$type      = get_user_meta( $user_id, '_ipob_avatar_type', true ) ?: 'builtin';
	$is_hidden = get_user_meta( $user_id, '_ipob_avatar_hidden', true );

	if ( 'custom' === $type && ! $is_hidden ) {
		$custom_file = get_user_meta( $user_id, '_ipob_avatar_file', true );
		$file_path   = ipob_accounts_get_avatar_dir() . '/' . $custom_file;

		if ( ! empty( $custom_file ) && file_exists( $file_path ) ) {
			// First-comment rule: Uploaded photos show publicly only after the reader's
			// first comment is approved (cached flag in user meta).
			$has_approved = get_user_meta( $user_id, '_ipob_has_approved_comment', true );
			if ( ! $has_approved ) {
				$approved_count = get_comments( array(
					'user_id' => $user_id,
					'status'  => 'approve',
					'count'   => true,
				) );
				if ( intval( $approved_count ) > 0 ) {
					update_user_meta( $user_id, '_ipob_has_approved_comment', 1 );
					$has_approved = true;
				}
			}

			if ( $has_approved || user_can( $user_id, 'manage_options' ) ) {
				return ipob_accounts_get_avatar_base_url() . $custom_file;
			}
		}
	}

	// Builtin avatar fallback
	$avatar_id = intval( get_user_meta( $user_id, '_ipob_avatar_id', true ) );
	if ( $avatar_id < 1 || $avatar_id > 10 ) {
		$avatar_id = ipob_accounts_get_default_avatar_id( $user_id );
	}

	return IPOB_ACCOUNTS_URL . 'assets/avatars/avatar-' . $avatar_id . '.svg';
}

/**
 * Disable Gravatar and serve local avatars across WordPress comments & themes.
 * Properly handles WP_Post ($id_or_email->post_author), WP_User, comment objects, emails, IDs.
 */
add_filter( 'pre_get_avatar_data', 'ipob_accounts_filter_avatar_data', 10, 2 );

function ipob_accounts_filter_avatar_data( $args, $id_or_email ) {
	$user_id = 0;

	if ( is_numeric( $id_or_email ) ) {
		$user_id = (int) $id_or_email;
	} elseif ( is_string( $id_or_email ) && is_email( $id_or_email ) ) {
		$user = get_user_by( 'email', $id_or_email );
		if ( $user ) {
			$user_id = $user->ID;
		}
	} elseif ( is_object( $id_or_email ) ) {
		if ( $id_or_email instanceof WP_Post ) {
			$user_id = (int) $id_or_email->post_author;
		} elseif ( $id_or_email instanceof WP_User ) {
			$user_id = (int) $id_or_email->ID;
		} elseif ( ! empty( $id_or_email->user_id ) ) {
			$user_id = (int) $id_or_email->user_id;
		} elseif ( ! empty( $id_or_email->ID ) ) {
			$user_id = (int) $id_or_email->ID;
		} elseif ( ! empty( $id_or_email->comment_author_email ) ) {
			$user = get_user_by( 'email', $id_or_email->comment_author_email );
			if ( $user ) {
				$user_id = $user->ID;
			}
		}
	}

	$avatar_url           = ipob_get_reader_avatar_url( $user_id, $args['size'] ?? 96 );
	$args['url']          = $avatar_url;
	$args['found_avatar'] = true;

	return $args;
}

/**
 * Check whether reader is within daily avatar change quota (max 3/day).
 * Does NOT increment quota (increments only after successful save).
 */
function ipob_accounts_can_change_avatar( $user_id ) {
	$today = gmdate( 'Ymd' );
	$meta  = get_user_meta( $user_id, '_ipob_avatar_changes_today', true );

	if ( ! is_array( $meta ) || ( $meta['date'] ?? '' ) !== $today ) {
		return true;
	}

	return intval( $meta['count'] ) < 3;
}

/**
 * Record a successful avatar change toward daily quota.
 */
function ipob_accounts_record_avatar_change( $user_id ) {
	$today = gmdate( 'Ymd' );
	$meta  = get_user_meta( $user_id, '_ipob_avatar_changes_today', true );

	if ( ! is_array( $meta ) || ( $meta['date'] ?? '' ) !== $today ) {
		update_user_meta( $user_id, '_ipob_avatar_changes_today', array( 'date' => $today, 'count' => 1 ) );
	} else {
		$meta['count'] = intval( $meta['count'] ) + 1;
		update_user_meta( $user_id, '_ipob_avatar_changes_today', $meta );
	}
}

/**
 * AJAX: Select Built-in Avatar (1 to 10)
 */
add_action( 'wp_ajax_ipob_select_builtin_avatar', 'ipob_accounts_handle_select_builtin_avatar' );

function ipob_accounts_handle_select_builtin_avatar() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Not authenticated.' ) );
	}

	$user_id   = get_current_user_id();
	$avatar_id = intval( $_POST['avatar_id'] ?? 0 );

	if ( $avatar_id < 1 || $avatar_id > 10 ) {
		wp_send_json_error( array( 'message' => 'Invalid avatar selection.' ) );
	}

	if ( ! ipob_accounts_can_change_avatar( $user_id ) ) {
		wp_send_json_error( array( 'message' => 'You can change your avatar a maximum of 3 times per day.' ) );
	}

	update_user_meta( $user_id, '_ipob_avatar_type', 'builtin' );
	update_user_meta( $user_id, '_ipob_avatar_id', $avatar_id );
	ipob_accounts_record_avatar_change( $user_id );

	$url = IPOB_ACCOUNTS_URL . 'assets/avatars/avatar-' . $avatar_id . '.svg';

	wp_send_json_success( array(
		'message'    => 'Avatar updated!',
		'avatar_url' => $url,
	) );
}

/**
 * AJAX: Upload Custom Photo
 * Validates real MIME type, max 2 MB, max 4000x4000 dimensions before decode,
 * uses wp_get_image_editor to crop and resize to 256x256 WebP, strips EXIF.
 * Counts daily quota ONLY after successful save.
 */
add_action( 'wp_ajax_ipob_upload_avatar', 'ipob_accounts_handle_upload_avatar' );

function ipob_accounts_handle_upload_avatar() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Not authenticated.' ) );
	}

	$user_id = get_current_user_id();

	if ( ! ipob_accounts_can_change_avatar( $user_id ) ) {
		wp_send_json_error( array( 'message' => 'You can change your avatar a maximum of 3 times per day.' ) );
	}

	if ( empty( $_FILES['avatar_photo'] ) || ! is_uploaded_file( $_FILES['avatar_photo']['tmp_name'] ) ) {
		wp_send_json_error( array( 'message' => 'Please choose an image file to upload.' ) );
	}

	$file = $_FILES['avatar_photo'];

	// 1. Max file size: 2 MB (2,097,152 bytes)
	if ( $file['size'] > 2097152 ) {
		wp_send_json_error( array( 'message' => 'Image exceeds 2 MB limit. Please select a smaller photo.' ) );
	}

	// 2. Validate dimensions and MIME type before full decode
	$image_info = @getimagesize( $file['tmp_name'] );
	if ( false === $image_info ) {
		wp_send_json_error( array( 'message' => 'Invalid image file. Only JPG, PNG, and WebP are accepted.' ) );
	}

	$width  = $image_info[0] ?? 0;
	$height = $image_info[1] ?? 0;
	if ( $width > 4000 || $height > 4000 ) {
		wp_send_json_error( array( 'message' => 'Image dimensions cannot exceed 4000x4000 pixels.' ) );
	}

	$mime          = $image_info['mime'] ?? '';
	$allowed_mimes = array( 'image/jpeg', 'image/png', 'image/webp' );
	if ( ! in_array( $mime, $allowed_mimes, true ) ) {
		wp_send_json_error( array( 'message' => 'File format not allowed. Please upload a JPG, PNG, or WebP photo.' ) );
	}

	// 3. Process via wp_get_image_editor (standard WordPress image processing)
	require_once ABSPATH . 'wp-admin/includes/image.php';
	$editor = wp_get_image_editor( $file['tmp_name'] );
	if ( is_wp_error( $editor ) ) {
		wp_send_json_error( array( 'message' => 'Image processing failed. Please try a different photo.' ) );
	}

	$size      = $editor->get_size();
	$crop_size = min( $size['width'], $size['height'] );
	$crop_x    = intval( ( $size['width'] - $crop_size ) / 2 );
	$crop_y    = intval( ( $size['height'] - $crop_size ) / 2 );

	// Crop square without dest size first (strips EXIF cleanly via Imagick/GD re-encode)
	$cropped = $editor->crop( $crop_x, $crop_y, $crop_size, $crop_size );
	if ( is_wp_error( $cropped ) ) {
		wp_send_json_error( array( 'message' => 'Image processing failed. Please try a different photo.' ) );
	}
	// Only downscale if image is larger than 256px (skip upscale for <=256px images)
	if ( $crop_size > 256 ) {
		$resized = $editor->resize( 256, 256, true );
		if ( is_wp_error( $resized ) ) {
			wp_send_json_error( array( 'message' => 'Image processing failed. Please try a different photo.' ) );
		}
	}

	// Generate unguessable random filename
	try {
		$random_name = bin2hex( random_bytes( 16 ) );
	} catch ( Exception $e ) {
		$random_name = md5( uniqid( (string) $user_id, true ) );
	}

	$avatar_dir  = ipob_accounts_get_avatar_dir();
	$filename    = 'reader_' . $random_name . '.webp';
	$target_path = $avatar_dir . '/' . $filename;

	$saved = $editor->save( $target_path, 'image/webp' );
	if ( is_wp_error( $saved ) ) {
		// Fallback to PNG if WebP writer unsupported
		$filename    = 'reader_' . $random_name . '.png';
		$target_path = $avatar_dir . '/' . $filename;
		$saved       = $editor->save( $target_path, 'image/png' );
		if ( is_wp_error( $saved ) ) {
			wp_send_json_error( array( 'message' => 'Could not save resized photo.' ) );
		}
	}

	// Successful save: NOW increment daily change quota
	ipob_accounts_record_avatar_change( $user_id );

	// Delete previous custom avatar file if present
	$old_file = get_user_meta( $user_id, '_ipob_avatar_file', true );
	if ( ! empty( $old_file ) && file_exists( $avatar_dir . '/' . $old_file ) ) {
		@unlink( $avatar_dir . '/' . $old_file );
	}

	// Update user meta
	update_user_meta( $user_id, '_ipob_avatar_type', 'custom' );
	update_user_meta( $user_id, '_ipob_avatar_file', $filename );

	// Clear previous report counters and flags on new photo upload
	delete_user_meta( $user_id, '_ipob_avatar_reporters' );
	delete_user_meta( $user_id, '_ipob_avatar_report_count' );
	delete_user_meta( $user_id, '_ipob_avatar_hidden' );
	delete_user_meta( $user_id, '_ipob_avatar_flagged' );

	// Check cached first comment approval status
	$has_approved = get_user_meta( $user_id, '_ipob_has_approved_comment', true );
	if ( ! $has_approved ) {
		$approved_count = get_comments( array(
			'user_id' => $user_id,
			'status'  => 'approve',
			'count'   => true,
		) );
		if ( intval( $approved_count ) > 0 ) {
			update_user_meta( $user_id, '_ipob_has_approved_comment', 1 );
			$has_approved = true;
		}
	}

	$is_approved = (bool) $has_approved || user_can( $user_id, 'manage_options' );
	$avatar_url  = ipob_accounts_get_avatar_base_url() . $filename;

	if ( $is_approved ) {
		$notice = 'Photo uploaded and active on your profile and discussions!';
	} else {
		$notice = 'Photo uploaded! To keep our discussions safe, your uploaded photo will display publicly once your first comment is approved.';
	}

	wp_send_json_success( array(
		'message'     => $notice,
		'avatar_url'  => $avatar_url,
		'is_approved' => $is_approved,
	) );
}

/**
 * AJAX: Report Avatar
 * Tracks unique readers reporting an offensive avatar; auto-resets if >= 3 reports.
 */
add_action( 'wp_ajax_ipob_report_avatar', 'ipob_accounts_handle_report_avatar' );

function ipob_accounts_handle_report_avatar() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Please log in to report an avatar.' ) );
	}

	$reporter_id = get_current_user_id();

	$target_user_id = intval( $_POST['target_user_id'] ?? 0 );
	$comment_id     = intval( $_POST['comment_id'] ?? 0 );

	if ( ! $target_user_id && $comment_id ) {
		$comment = get_comment( $comment_id );
		if ( $comment ) {
			$target_user_id = intval( $comment->user_id );
		}
	}

	if ( ! $target_user_id ) {
		wp_send_json_error( array( 'message' => 'User not found.' ) );
	}

	// 1. Self-report check
	if ( $reporter_id === $target_user_id ) {
		wp_send_json_error( array( 'message' => 'You cannot report your own avatar.' ) );
	}

	// 2. Staff / Admin protection
	if ( user_can( $target_user_id, 'edit_posts' ) || user_can( $target_user_id, 'manage_options' ) ) {
		wp_send_json_error( array( 'message' => 'Staff and moderator avatars cannot be reported.' ) );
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
	if ( ! $reporter_approved ) {
		wp_send_json_error( array( 'message' => 'Only active commenters with an approved comment can report avatars.' ) );
	}

	$reports = get_user_meta( $target_user_id, '_ipob_avatar_reporters', true );
	if ( ! is_array( $reports ) ) {
		$reports = array();
	}

	if ( ! in_array( $reporter_id, $reports, true ) ) {
		$reports[] = $reporter_id;
		update_user_meta( $target_user_id, '_ipob_avatar_reporters', $reports );
	}

	$unique_count = count( $reports );
	update_user_meta( $target_user_id, '_ipob_avatar_report_count', $unique_count );

	// 4. Safe Auto-Hide: at >= 3 unique reports, HIDE photo and flag for admin review (NEVER delete)
	if ( $unique_count >= 3 ) {
		update_user_meta( $target_user_id, '_ipob_avatar_hidden', 1 );
		update_user_meta( $target_user_id, '_ipob_avatar_flagged', 1 );
		if ( function_exists( 'ipob_accounts_log_event' ) ) {
			ipob_accounts_log_event( 'report_avatar', 'user_' . $target_user_id, 'flagged', "Avatar hidden and flagged for admin review ({$unique_count} reports)" );
		}
	}

	wp_send_json_success( array(
		'message' => 'Avatar reported to moderation desk. Thank you.',
		'reports' => $unique_count,
	) );
}

/**
 * AJAX: Admin Reset Avatar
 * Requires manage_options + nonce; removes custom avatar file and resets to default.
 */
add_action( 'wp_ajax_ipob_admin_reset_avatar', 'ipob_accounts_handle_admin_reset_avatar' );

function ipob_accounts_handle_admin_reset_avatar() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! current_user_can( 'manage_options' ) ) {
		wp_send_json_error( array( 'message' => 'Administrator privileges required.' ) );
	}

	$target_user_id = intval( $_POST['target_user_id'] ?? 0 );
	if ( ! $target_user_id ) {
		wp_send_json_error( array( 'message' => 'Invalid user ID.' ) );
	}

	$custom_file = get_user_meta( $target_user_id, '_ipob_avatar_file', true );
	if ( ! empty( $custom_file ) ) {
		$path = ipob_accounts_get_avatar_dir() . '/' . $custom_file;
		if ( file_exists( $path ) ) {
			@unlink( $path );
		}
	}

	update_user_meta( $target_user_id, '_ipob_avatar_type', 'builtin' );
	delete_user_meta( $target_user_id, '_ipob_avatar_file' );
	delete_user_meta( $target_user_id, '_ipob_avatar_reporters' );
	delete_user_meta( $target_user_id, '_ipob_avatar_report_count' );
	delete_user_meta( $target_user_id, '_ipob_avatar_hidden' );
	delete_user_meta( $target_user_id, '_ipob_avatar_flagged' );

	if ( function_exists( 'ipob_accounts_log_event' ) ) {
		$target_user = get_userdata( $target_user_id );
		$email       = $target_user ? $target_user->user_email : "user_{$target_user_id}";
		ipob_accounts_log_event( 'admin_reset_avatar', $email, 'success', "Admin reset avatar for user #{$target_user_id}" );
	}

	wp_send_json_success( array(
		'message'    => 'Avatar has been reset to default built-in avatar.',
		'avatar_url' => ipob_get_reader_avatar_url( $target_user_id ),
	) );
}

/**
 * Hook: Physically delete custom avatar file when user exercises DPDP right to erasure.
 */
add_action( 'delete_user', 'ipob_accounts_delete_avatar_on_account_deletion' );

function ipob_accounts_delete_avatar_on_account_deletion( $user_id ) {
	$custom_file = get_user_meta( $user_id, '_ipob_avatar_file', true );
	if ( ! empty( $custom_file ) ) {
		$file_path = ipob_accounts_get_avatar_dir() . '/' . $custom_file;
		if ( file_exists( $file_path ) ) {
			@unlink( $file_path );
		}
	}
}

/**
 * Hook: Clear _ipob_has_approved_comment if an approved comment is unapproved/trashed/spammed
 * and no other approved comments remain.
 */
add_action( 'transition_comment_status', 'ipob_accounts_sync_comment_approval_status', 10, 3 );

function ipob_accounts_sync_comment_approval_status( $new_status, $old_status, $comment ) {
	if ( 'approved' === $old_status && 'approved' !== $new_status ) {
		$user_id = intval( $comment->user_id );
		if ( $user_id ) {
			$remaining = get_comments( array(
				'user_id' => $user_id,
				'status'  => 'approve',
				'count'   => true,
			) );
			if ( intval( $remaining ) === 0 ) {
				delete_user_meta( $user_id, '_ipob_has_approved_comment' );
			}
		}
	}
}

/**
 * Admin: Users -> Reader Avatars page
 */
add_action( 'admin_menu', 'ipob_accounts_register_admin_avatars_page' );

function ipob_accounts_register_admin_avatars_page() {
	add_users_page(
		'Reader Avatars',
		'Reader Avatars',
		'manage_options',
		'ipob-reader-avatars',
		'ipob_accounts_render_admin_avatars_page'
	);
}

function ipob_accounts_render_admin_avatars_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( 'Unauthorized' );
	}

	// Handle Reset action from query parameter
	if ( isset( $_GET['action'] ) && 'reset' === $_GET['action'] && ! empty( $_GET['user_id'] ) ) {
		check_admin_referer( 'ipob_reset_avatar_' . intval( $_GET['user_id'] ) );
		$target_user_id = intval( $_GET['user_id'] );
		$custom_file    = get_user_meta( $target_user_id, '_ipob_avatar_file', true );
		if ( ! empty( $custom_file ) ) {
			$path = ipob_accounts_get_avatar_dir() . '/' . $custom_file;
			if ( file_exists( $path ) ) {
				@unlink( $path );
			}
		}
		update_user_meta( $target_user_id, '_ipob_avatar_type', 'builtin' );
		delete_user_meta( $target_user_id, '_ipob_avatar_file' );
		delete_user_meta( $target_user_id, '_ipob_avatar_reporters' );
		delete_user_meta( $target_user_id, '_ipob_avatar_report_count' );
		delete_user_meta( $target_user_id, '_ipob_avatar_hidden' );
		delete_user_meta( $target_user_id, '_ipob_avatar_flagged' );

		echo '<div class="notice notice-success is-dismissible"><p>Avatar for user #' . esc_html( $target_user_id ) . ' reset to built-in avatar.</p></div>';
	}

	// Query readers who have custom avatars or flagged avatars
	$users = get_users( array(
		'meta_query' => array(
			'relation' => 'OR',
			array(
				'key'     => '_ipob_avatar_type',
				'value'   => 'custom',
				'compare' => '=',
			),
			array(
				'key'     => '_ipob_avatar_flagged',
				'value'   => '1',
				'compare' => '=',
			),
		),
		'number'     => 50,
	) );
	?>
	<div class="wrap">
		<h1>Reader Avatars & Moderation</h1>
		<p>Review readers with custom uploaded avatar photos, report counts, and moderation flags.</p>

		<table class="wp-list-table widefat fixed striped">
			<thead>
				<tr>
					<th style="width:70px;">Avatar</th>
					<th>User</th>
					<th>Email</th>
					<th>Status</th>
					<th>Reports</th>
					<th>Actions</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( empty( $users ) ) : ?>
					<tr><td colspan="6">No custom or flagged reader avatars found.</td></tr>
				<?php else : ?>
					<?php foreach ( $users as $u ) :
						$is_flagged = (bool) get_user_meta( $u->ID, '_ipob_avatar_flagged', true );
						$is_hidden  = (bool) get_user_meta( $u->ID, '_ipob_avatar_hidden', true );
						$rep_count  = intval( get_user_meta( $u->ID, '_ipob_avatar_report_count', true ) );
						$avatar_url = ipob_get_reader_avatar_url( $u->ID );
						$reset_url  = wp_nonce_url( admin_url( 'users.php?page=ipob-reader-avatars&action=reset&user_id=' . $u->ID ), 'ipob_reset_avatar_' . $u->ID );
					?>
						<tr>
							<td>
								<img src="<?php echo esc_url( $avatar_url ); ?>" alt="Avatar" style="width:48px; height:48px; border-radius:50%; object-fit:cover;">
							</td>
							<td><strong><?php echo esc_html( $u->display_name ); ?></strong> (ID: <?php echo esc_html( $u->ID ); ?>)</td>
							<td><?php echo esc_html( $u->user_email ); ?></td>
							<td>
								<?php if ( $is_flagged || $is_hidden ) : ?>
									<span class="badge" style="background:#dc2626; color:#fff; padding:3px 8px; border-radius:4px; font-weight:600;">Flagged & Hidden</span>
								<?php else : ?>
									<span class="badge" style="background:#059669; color:#fff; padding:3px 8px; border-radius:4px; font-weight:600;">Active Custom</span>
								<?php endif; ?>
							</td>
							<td><?php echo esc_html( $rep_count ); ?></td>
							<td>
								<a href="<?php echo esc_url( $reset_url ); ?>" class="button button-secondary" onclick="return confirm('Reset this reader\'s avatar to built-in?');">Reset to Built-in</a>
							</td>
						</tr>
					<?php endforeach; ?>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
	<?php
}
