<?php
/**
 * IPOB Reader Accounts - Reader Profile & DPDP Compliance
 * Allows readers to update display name, toggle email alerts, and execute
 * self-service account deletion (right to erasure) under India's DPDP Act.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Shortcode [ipob_reader_profile]
 */
add_shortcode( 'ipob_reader_profile', 'ipob_accounts_render_profile_shortcode' );

function ipob_accounts_render_profile_shortcode() {
	if ( ! is_user_logged_in() ) {
		return '<div class="ipob-auth-card" style="text-align:center; padding:32px 20px;">
			<h2 style="margin-bottom:8px;">Sign in to IPO Bulletin</h2>
			<p style="color:var(--text-muted); margin-bottom:20px;">Please enter your email to access your reader profile, alerts, and discussions.</p>
			<button type="button" class="btn-primary" onclick="if(window.ipobOpenAuthModal) window.ipobOpenAuthModal(); else alert(\'Please click Log In in the header.\');">Log In or Sign Up</button>
		</div>';
	}

	$user = wp_get_current_user();
	$alerts_opt = get_user_meta( $user->ID, '_ipob_email_alerts', true );
	$is_alerts_on = ( 'no' !== $alerts_opt );

	$user_comments = get_comments( array(
		'user_id' => $user->ID,
		'count'   => true,
	) );

	ob_start();
	?>
	<div class="ipob-profile-container">
		<div class="profile-header-card">
			<div class="profile-avatar-large" style="padding:0; overflow:hidden; background:transparent;">
				<img id="profile-current-avatar-img" src="<?php echo esc_url( ipob_get_reader_avatar_url( $user->ID ) ); ?>" alt="Reader Avatar" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
			</div>
			<div class="profile-info-main">
				<h2 class="profile-name"><?php echo esc_html( $user->display_name ); ?></h2>
				<div class="profile-meta">
					<span>📧 <?php echo esc_html( $user->user_email ); ?></span>
					<span>💬 <?php echo intval( $user_comments ); ?> discussions</span>
					<span>🛡️ Signed-in reader</span>
				</div>
			</div>
			<div class="profile-actions-top">
				<a href="<?php echo esc_url( wp_logout_url( home_url( '/' ) ) ); ?>" class="btn-outline-danger">Sign Out</a>
			</div>
		</div>

		<!-- SETTINGS SECTION -->
		<div class="profile-sections-grid">
			<!-- AVATAR PICKER & PHOTO UPLOAD -->
			<div class="profile-card">
				<h3 class="profile-card-title">Profile Picture & Avatar</h3>
				<p class="profile-card-desc">Choose one of 10 official IPO Bulletin illustrated avatars, or upload your own photo (max 2 MB, converted to 256×256 WebP with EXIF stripped). Never uses third-party Gravatar tracking.</p>
				
				<div style="margin-bottom:18px;">
					<label class="form-label" style="font-size:13px; font-weight:600; display:block; margin-bottom:8px;">Select Built-In Avatar (Active Immediately)</label>
					<div class="ipob-avatar-grid" id="ipob-avatar-picker-grid">
						<?php
						$current_avatar_id = intval( get_user_meta( $user->ID, '_ipob_avatar_id', true ) );
						if ( $current_avatar_id < 1 || $current_avatar_id > 10 ) {
							$current_avatar_id = ipob_accounts_get_default_avatar_id( $user->ID );
						}
						$avatar_type = get_user_meta( $user->ID, '_ipob_avatar_type', true ) ?: 'builtin';
						
						for ( $i = 1; $i <= 10; $i++ ) :
							$svg_url = IPOB_ACCOUNTS_URL . 'assets/avatars/avatar-' . $i . '.svg';
							$is_selected = ( 'builtin' === $avatar_type && $current_avatar_id === $i );
						?>
							<button type="button" class="ipob-avatar-option-btn <?php echo $is_selected ? 'is-selected' : ''; ?>" data-avatar-id="<?php echo $i; ?>" title="Avatar <?php echo $i; ?>">
								<img src="<?php echo esc_url( $svg_url ); ?>" alt="Avatar <?php echo $i; ?>" style="width:48px; height:48px; border-radius:50%; display:block;">
							</button>
						<?php endfor; ?>
					</div>
					<div id="avatar-pick-feedback-msg" class="form-feedback-msg" style="display:none; margin-top:8px;"></div>
				</div>

				<div style="padding-top:16px; border-top:1px solid var(--border-color);">
					<label class="form-label" style="font-size:13px; font-weight:600; display:block; margin-bottom:6px;">Or Upload Your Own Photo</label>
					<form id="ipob-avatar-upload-form" enctype="multipart/form-data" class="profile-form" style="display:flex; flex-direction:column; gap:10px;">
						<div class="input-with-button">
							<input type="file" id="ipob-avatar-file-input" name="avatar_photo" accept="image/jpeg,image/png,image/webp" class="form-control" style="padding:8px 12px; font-size:13px;">
							<button type="submit" class="btn-primary" id="btn-upload-photo" style="padding:8px 18px; white-space:nowrap;">Upload Photo</button>
						</div>
						<p style="font-size:12px; color:var(--text-muted); margin:0;">
							Max 2 MB (JPG/PNG/WebP). To prevent spam, uploaded custom photos appear on public comments after your first comment is approved. Built-in avatars are active immediately. Max 3 changes/day.
						</p>
						<div id="upload-feedback-msg" class="form-feedback-msg" style="display:none;"></div>
					</form>
				</div>
			</div>

			<!-- DISPLAY NAME & IDENTITY -->
			<div class="profile-card">
				<h3 class="profile-card-title">Reader Identity</h3>
				<p class="profile-card-desc">Your display name appears beside your comments on IPO hubs and analysis articles. We never display your email publicly.</p>
				
				<form id="ipob-update-name-form" class="profile-form">
					<label for="ipob-display-name-input" class="form-label">Display Name</label>
					<div class="input-with-button">
						<input type="text" id="ipob-display-name-input" class="form-control" value="<?php echo esc_attr( $user->display_name ); ?>" required maxlength="50">
						<button type="submit" class="btn-primary" id="btn-save-name">Save Name</button>
					</div>
					<div id="name-feedback-msg" class="form-feedback-msg" style="display:none;"></div>
				</form>
			</div>

			<!-- PREFERENCES & ALERTS -->
			<div class="profile-card">
				<h3 class="profile-card-title">Email Notification Preferences</h3>
				<p class="profile-card-desc">Choose which updates you receive. You can modify these preferences or unsubscribe at any time.</p>
				
				<form id="ipob-alerts-pref-form" class="profile-form">
					<div class="toggle-row">
						<div>
							<div class="toggle-title">Primary Market & Allotment Alerts</div>
							<div class="toggle-desc">Receive notifications when new DRHP/RHP filings land or when allotment links go live.</div>
						</div>
						<label class="switch">
							<input type="checkbox" id="ipob-alerts-toggle" <?php checked( $is_alerts_on ); ?>>
							<span class="slider round"></span>
						</label>
					</div>
					<div id="alerts-feedback-msg" class="form-feedback-msg" style="display:none; margin-top:12px;"></div>
				</form>
			</div>

			<!-- PRIVACY & DPDP DATA RIGHTS -->
			<div class="profile-card danger-zone">
				<h3 class="profile-card-title text-danger">Data Rights & Account Deletion (DPDP Act)</h3>
				<p class="profile-card-desc">Under India's Digital Personal Data Protection (DPDP) Act 2023, you have the right to full erasure. Deleting your account will permanently remove your login credentials, email address, and personal metadata from our servers. Any published comments will be anonymized to "Former Reader" to preserve conversation continuity.</p>
				
				<button type="button" class="btn-danger" id="btn-open-delete-modal">Delete My Account Permanently</button>
			</div>
		</div>

		<!-- DELETE CONFIRMATION MODAL -->
		<div id="ipob-delete-modal" class="ipob-modal-backdrop" style="display:none;">
			<div class="ipob-modal-content">
				<h3 style="color:#DC2626; margin-bottom:12px;">Confirm Account Deletion</h3>
				<p style="font-size:14px; line-height:1.6; color:var(--text-muted); margin-bottom:16px;">
					Are you sure you want to permanently delete your account? This action is immediate and cannot be undone. All your personal data and session tokens will be completely purged from our servers.
				</p>
				<div style="margin-bottom:16px;">
					<label for="ipob-delete-confirm-input" style="display:block; font-size:13px; font-weight:600; margin-bottom:6px; color:var(--text-main);">Type <strong>DELETE</strong> below to confirm:</label>
					<input type="text" id="ipob-delete-confirm-input" class="form-input" placeholder="DELETE" style="width:100%; box-sizing:border-box; padding:10px 14px; border:1px solid var(--border-color); border-radius:6px;" autocomplete="off">
				</div>
				<div style="display:flex; justify-content:flex-end; gap:12px;">
					<button type="button" class="btn-secondary" id="btn-cancel-delete">Cancel</button>
					<button type="button" class="btn-danger" id="btn-confirm-delete">Yes, Delete Everything</button>
				</div>
			</div>
		</div>
	</div>
	<?php
	return ob_get_clean();
}

/**
 * AJAX: Update Display Name
 */
add_action( 'wp_ajax_ipob_update_display_name', 'ipob_accounts_handle_update_display_name' );

function ipob_accounts_handle_update_display_name() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Not authenticated.' ) );
	}

	$user_id      = get_current_user_id();
	$display_name = function_exists( 'ipob_accounts_sanitize_display_name' )
		? ipob_accounts_sanitize_display_name( $_POST['display_name'] ?? '' )
		: sanitize_text_field( wp_unslash( $_POST['display_name'] ?? '' ) );

	if ( empty( $display_name ) || mb_strlen( $display_name ) < 2 ) {
		wp_send_json_error( array( 'message' => 'Please provide a valid display name (2 to 40 characters; staff impersonation not allowed).' ) );
	}

	wp_update_user( array(
		'ID'           => $user_id,
		'display_name' => $display_name,
	) );

	wp_send_json_success( array(
		'message'      => 'Display name updated successfully!',
		'display_name' => $display_name,
	) );
}

/**
 * AJAX: Toggle Email Alerts
 */
add_action( 'wp_ajax_ipob_toggle_email_alerts', 'ipob_accounts_handle_toggle_email_alerts' );

function ipob_accounts_handle_toggle_email_alerts() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Not authenticated.' ) );
	}

	$user_id = get_current_user_id();
	$enabled = ! empty( $_POST['enabled'] ) ? 'yes' : 'no';

	update_user_meta( $user_id, '_ipob_email_alerts', $enabled );

	wp_send_json_success( array(
		'message' => ( 'yes' === $enabled ) ? 'Email alerts enabled.' : 'Email alerts turned off.',
		'enabled' => $enabled,
	) );
}

/**
 * AJAX: Delete Account (DPDP Act compliance)
 * Requires POST confirm=DELETE, anonymizes ALL comments (including spam/trash),
 * wipes comment_author_IP, comment_agent, and comment meta, unlinks uploaded avatar file,
 * and deletes user record.
 */
add_action( 'wp_ajax_ipob_delete_account', 'ipob_accounts_handle_delete_account' );

function ipob_accounts_handle_delete_account() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	if ( ! is_user_logged_in() ) {
		wp_send_json_error( array( 'message' => 'Not authenticated.' ) );
	}

	$user_id = get_current_user_id();

	// Strict server-side confirmation check
	$confirm = trim( sanitize_text_field( $_POST['confirm'] ?? '' ) );
	if ( 'DELETE' !== $confirm ) {
		wp_send_json_error( array( 'message' => 'Please confirm account deletion by typing DELETE.' ) );
	}

	// Never allow deletion of administrator accounts via reader endpoint
	if ( user_can( $user_id, 'manage_options' ) ) {
		wp_send_json_error( array( 'message' => 'Administrators cannot be deleted via reader tools.' ) );
	}

	// 1. Anonymize all comments authored by this user across ALL statuses (approve, hold, spam, trash)
	$comments = get_comments( array(
		'user_id' => $user_id,
		'status'  => 'any',
	) );

	foreach ( $comments as $c ) {
		wp_update_comment( array(
			'comment_ID'           => $c->comment_ID,
			'comment_author'       => 'Former Reader',
			'comment_author_email' => 'deleted@ipobulletin.com',
			'comment_author_url'   => '',
			'comment_author_IP'    => '0.0.0.0',
			'comment_agent'        => '',
			'user_id'              => 0,
		) );

		// Delete all comment meta to ensure zero residual PII
		$comment_meta = get_comment_meta( $c->comment_ID );
		if ( is_array( $comment_meta ) ) {
			foreach ( array_keys( $comment_meta ) as $meta_key ) {
				delete_comment_meta( $c->comment_ID, $meta_key );
			}
		}
	}

	// 1b. Delete reader questions submitted by this user (by user_id or email)
	$user       = get_userdata( $user_id );
	$user_email = $user ? $user->user_email : '';

	$questions = get_comments( array(
		'type'    => 'ipob_question',
		'status'  => 'all',
		'user_id' => $user_id,
	) );
	foreach ( $questions as $q ) {
		wp_delete_comment( $q->comment_ID, true );
	}

	if ( ! empty( $user_email ) ) {
		$questions_email = get_comments( array(
			'type'         => 'ipob_question',
			'status'       => 'all',
			'author_email' => $user_email,
		) );
		foreach ( $questions_email as $q ) {
			wp_delete_comment( $q->comment_ID, true );
		}
	}

	// 2. Unlink uploaded custom avatar photo from disk
	$custom_file = get_user_meta( $user_id, '_ipob_avatar_file', true );
	if ( ! empty( $custom_file ) && function_exists( 'ipob_accounts_get_avatar_dir' ) ) {
		$file_path = ipob_accounts_get_avatar_dir() . '/' . $custom_file;
		if ( file_exists( $file_path ) ) {
			@unlink( $file_path );
		}
	}

	// 3. Log deletion event before user removal (no PII logged)
	ipob_accounts_log_event( 'delete_account', 'user_' . $user_id, 'success', 'DPDP Account Erasure Executed (Full PII Purged)' );

	// 4. Delete WordPress user
	require_once ABSPATH . 'wp-admin/includes/user.php';
	wp_delete_user( $user_id );

	// 5. Terminate session
	wp_logout();

	wp_send_json_success( array(
		'message'      => 'Your account and personal data have been completely deleted.',
		'redirect_url' => home_url( '/?account_deleted=1' ),
	) );
}

/**
 * Ensure the /reader-profile/ page exists on activation.
 */
function ipob_accounts_create_profile_page() {
	$page = get_page_by_path( 'reader-profile' );
	if ( ! $page ) {
		wp_insert_post( array(
			'post_title'     => 'Reader Profile',
			'post_name'      => 'reader-profile',
			'post_content'    => '[ipob_reader_profile]',
			'post_status'    => 'publish',
			'post_type'      => 'page',
			'comment_status' => 'closed',
		) );
	}
}
