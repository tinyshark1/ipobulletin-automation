<?php
/**
 * IPOB Reader Accounts - Custom Roles & Permissions
 * Role: 'reader' (No wp-admin access, no admin bar, read-only permissions).
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Register 'reader' role on activation and enforce caps on every init.
 */
function ipob_accounts_register_role() {
	ipob_accounts_ensure_reader_role();
}

add_action( 'init', 'ipob_accounts_ensure_reader_role' );

function ipob_accounts_ensure_reader_role() {
	$role = get_role( 'reader' );
	if ( ! $role ) {
		add_role(
			'reader',
			__( 'Reader', 'ipob-accounts' ),
			array(
				'read'         => true,
				'edit_posts'   => false,
				'delete_posts' => false,
				'upload_files' => false,
			)
		);
	} else {
		$role->add_cap( 'read' );
		$role->remove_cap( 'edit_posts' );
		$role->remove_cap( 'delete_posts' );
		$role->remove_cap( 'upload_files' );
	}
}

/**
 * Disable WordPress admin bar for reader role on frontend.
 */
function ipob_accounts_disable_admin_bar() {
	if ( is_user_logged_in() && current_user_can( 'reader' ) && ! current_user_can( 'manage_options' ) ) {
		show_admin_bar( false );
	}
}
add_action( 'after_setup_theme', 'ipob_accounts_disable_admin_bar' );

/**
 * Block wp-admin access for reader role.
 * Any direct request to wp-admin is redirected to frontend profile or home.
 */
function ipob_accounts_block_admin_access() {
	if ( defined( 'DOING_AJAX' ) && DOING_AJAX ) {
		return;
	}
	if ( is_user_logged_in() && current_user_can( 'reader' ) && ! current_user_can( 'manage_options' ) ) {
		// Only block actual wp-admin pages, not admin-ajax.php
		$request_uri = $_SERVER['REQUEST_URI'] ?? '';
		if ( false !== strpos( $request_uri, 'wp-admin' ) && false === strpos( $request_uri, 'admin-ajax.php' ) ) {
			wp_safe_redirect( home_url( '/reader-profile/' ) );
			exit;
		}
	}
}
add_action( 'admin_init', 'ipob_accounts_block_admin_access' );
