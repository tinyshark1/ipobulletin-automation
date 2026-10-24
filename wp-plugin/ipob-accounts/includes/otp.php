<?php
/**
 * IPOB Reader Accounts - Passwordless Email OTP Authentication
 * Handles cryptographic 6-digit OTP generation, HMAC-SHA256 hashing, rate limiting,
 * lockout, Cloudflare CIDR range verification, Cloudflare Turnstile validation,
 * and WordPress session issuance.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Check if an IP address belongs to a CIDR range (IPv4 or IPv6).
 */
function ipob_accounts_ip_in_cidr( $ip, $cidr ) {
	if ( strpos( $cidr, '/' ) === false ) {
		return $ip === $cidr;
	}
	list( $subnet, $mask ) = explode( '/', $cidr );
	if ( filter_var( $ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4 ) && filter_var( $subnet, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4 ) ) {
		$ip_long     = ip2long( $ip );
		$subnet_long = ip2long( $subnet );
		$mask_long   = -1 << ( 32 - (int) $mask );
		$subnet_long &= $mask_long;
		return ( $ip_long & $mask_long ) === $subnet_long;
	} elseif ( filter_var( $ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV6 ) && filter_var( $subnet, FILTER_VALIDATE_IP, FILTER_FLAG_IPV6 ) ) {
		$ip_bin     = inet_pton( $ip );
		$subnet_bin = inet_pton( $subnet );
		if ( false === $ip_bin || false === $subnet_bin ) {
			return false;
		}
		$mask_bits = (int) $mask;
		$bytes     = intdiv( $mask_bits, 8 );
		$remainder = $mask_bits % 8;
		if ( $bytes > 0 && substr( $ip_bin, 0, $bytes ) !== substr( $subnet_bin, 0, $bytes ) ) {
			return false;
		}
		if ( $remainder > 0 ) {
			$byte_mask = ( 0xFF << ( 8 - $remainder ) ) & 0xFF;
			return ( ord( $ip_bin[ $bytes ] ) & $byte_mask ) === ( ord( $subnet_bin[ $bytes ] ) & $byte_mask );
		}
		return true;
	}
	return false;
}

/**
 * Returns Cloudflare published IPv4 and IPv6 CIDR ranges.
 */
function ipob_accounts_cloudflare_cidrs() {
	return array(
		// Cloudflare IPv4 ranges
		'173.245.48.0/20',
		'103.21.244.0/22',
		'103.22.200.0/22',
		'103.31.4.0/22',
		'141.101.64.0/18',
		'108.162.192.0/18',
		'190.93.240.0/20',
		'188.114.96.0/20',
		'197.234.240.0/22',
		'198.41.128.0/17',
		'162.158.0.0/15',
		'104.16.0.0/13',
		'104.24.0.0/14',
		'172.64.0.0/13',
		'131.0.72.0/22',
		// Cloudflare IPv6 ranges
		'2400:cb00::/32',
		'2606:4700::/32',
		'2803:f800::/32',
		'2405:b500::/32',
		'2405:8100::/32',
		'2a06:98c0::/29',
		'2c0f:f248::/32',
	);
}

/**
 * Check if an IP address belongs to verified Cloudflare IP ranges.
 */
function ipob_accounts_is_cloudflare_ip( $ip ) {
	if ( empty( $ip ) || ! filter_var( $ip, FILTER_VALIDATE_IP ) ) {
		return false;
	}
	foreach ( ipob_accounts_cloudflare_cidrs() as $cidr ) {
		if ( ipob_accounts_ip_in_cidr( $ip, $cidr ) ) {
			return true;
		}
	}
	return false;
}

/**
 * Check if an IP address is a trusted private proxy / localhost (RFC1918, loopback).
 */
function ipob_accounts_is_private_proxy( $ip ) {
	if ( empty( $ip ) || ! filter_var( $ip, FILTER_VALIDATE_IP ) ) {
		return false;
	}

	// Unwrap IPv4-mapped IPv6 address (e.g. ::ffff:127.0.0.1 or ::ffff:10.0.0.1)
	$check_ip = $ip;
	if ( preg_match( '/^::ffff:(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})$/i', $ip, $matches ) ) {
		$check_ip = $matches[1];
	}

	// Check RFC1918, RFC4193 (IPv6 ULA fc00::/7), RFC4291 (IPv6 Link-Local fe80::/10), loopback
	if ( false === filter_var( $check_ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE ) ) {
		return true;
	}

	return false;
}

/**
 * Check if an IP address is any trusted proxy (Cloudflare or private proxy).
 */
function ipob_accounts_is_trusted_proxy( $ip ) {
	return ipob_accounts_is_cloudflare_ip( $ip ) || ipob_accounts_is_private_proxy( $ip );
}

/**
 * Get client IP address safely.
 *
 * Security architecture:
 * 1. If REMOTE_ADDR is an authentic Cloudflare edge IP, trust CF-Connecting-IP (since Cloudflare
 *    strips/overwrites CF-Connecting-IP at edge).
 * 2. If REMOTE_ADDR is an internal/private proxy (RFC1918 / localhost on IONOS or load balancer),
 *    do NOT trust CF-Connecting-IP (a client may pass a spoofed header through). Instead, inspect
 *    X-Forwarded-For: traverse from right to left, skipping trusted proxies, and select the right-most
 *    non-trusted IP added by upstream infrastructure.
 * 3. In all other cases (untrusted direct connection), use REMOTE_ADDR directly.
 */
function ipob_accounts_get_client_ip() {
	$remote = sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1' ) );

	// Case 1: REMOTE_ADDR is directly an authentic Cloudflare IP.
	if ( ipob_accounts_is_cloudflare_ip( $remote ) ) {
		if ( ! empty( $_SERVER['HTTP_CF_CONNECTING_IP'] ) ) {
			$cf_ip = sanitize_text_field( wp_unslash( $_SERVER['HTTP_CF_CONNECTING_IP'] ) );
			if ( filter_var( $cf_ip, FILTER_VALIDATE_IP ) ) {
				return $cf_ip;
			}
		}
	}

	// Case 2: REMOTE_ADDR is a trusted private proxy (RFC1918 / localhost).
	if ( ipob_accounts_is_private_proxy( $remote ) ) {
		if ( ! empty( $_SERVER['HTTP_X_FORWARDED_FOR'] ) ) {
			$raw_xff = sanitize_text_field( wp_unslash( $_SERVER['HTTP_X_FORWARDED_FOR'] ) );
			$ips     = array_map( 'trim', explode( ',', $raw_xff ) );
			// Scan from right to left to find the right-most non-trusted IP
			for ( $i = count( $ips ) - 1; $i >= 0; $i-- ) {
				$candidate = $ips[ $i ];
				if ( ! filter_var( $candidate, FILTER_VALIDATE_IP ) ) {
					continue;
				}
				// Skip trusted proxies in the chain (both internal and Cloudflare)
				if ( ipob_accounts_is_private_proxy( $candidate ) || ipob_accounts_is_cloudflare_ip( $candidate ) ) {
					continue;
				}
				return $candidate;
			}
		}
	}

	// Case 3: Direct connection or fallback.
	return $remote;
}

/**
 * Sanitize and validate reader display name.
 * Server-side: unslash, sanitize, max 40 chars, block impersonation of staff/moderators.
 */
function ipob_accounts_sanitize_display_name( $name ) {
	$clean = sanitize_text_field( wp_unslash( $name ) );
	$clean = mb_substr( trim( $clean ), 0, 40 );

	if ( empty( $clean ) ) {
		return '';
	}

	$blocked_patterns = array(
		'admin',
		'administrator',
		'ipo bulletin',
		'ipobulletin',
		'raj verma',
		'moderator',
		'editor',
		'support',
		'official',
	);

	$lower = strtolower( $clean );
	foreach ( $blocked_patterns as $pattern ) {
		if ( strpos( $lower, $pattern ) !== false ) {
			return '';
		}
	}
	return $clean;
}

/**
 * Anonymize / mask email for audit logs (e.g. r***@example.com).
 */
function ipob_accounts_mask_email( $email ) {
	$parts = explode( '@', $email );
	if ( count( $parts ) !== 2 ) {
		return 'masked@user.com';
	}
	$name   = $parts[0];
	$domain = $parts[1];
	$masked = substr( $name, 0, 1 ) . str_repeat( '*', max( 1, strlen( $name ) - 1 ) );
	return $masked . '@' . $domain;
}

/**
 * Audit log entry for authentication events.
 * NEVER logs OTP values.
 */
function ipob_accounts_log_event( $action, $email, $status, $details = '' ) {
	$log = get_option( 'ipob_accounts_audit_log', array() );
	if ( ! is_array( $log ) ) {
		$log = array();
	}

	$entry = array(
		'timestamp'    => current_time( 'mysql' ),
		'action'       => sanitize_text_field( $action ),
		'status'       => sanitize_text_field( $status ),
		'masked_email' => ipob_accounts_mask_email( $email ),
		'ip_hash'      => hash( 'sha256', ipob_accounts_get_client_ip() . ( defined( 'AUTH_SALT' ) ? AUTH_SALT : 'salt' ) ),
		'details'      => sanitize_text_field( $details ),
	);

	array_unshift( $log, $entry );
	if ( count( $log ) > 300 ) {
		$log = array_slice( $log, 0, 300 );
	}

	update_option( 'ipob_accounts_audit_log', $log, false );
}

/**
 * Verify Cloudflare Turnstile token with hostname check.
 */
function ipob_accounts_verify_turnstile( $token ) {
	$options    = get_option( 'ipob_accounts_settings', array() );
	$secret_key = trim( $options['turnstile_secret_key'] ?? '' );

	if ( empty( $secret_key ) ) {
		return true;
	}

	if ( empty( $token ) ) {
		return false;
	}

	$response = wp_remote_post( 'https://challenges.cloudflare.com/turnstile/v0/siteverify', array(
		'timeout' => 5,
		'body'    => array(
			'secret'   => $secret_key,
			'response' => $token,
			'remoteip' => ipob_accounts_get_client_ip(),
		),
	) );

	if ( is_wp_error( $response ) ) {
		return false;
	}

	$body = json_decode( wp_remote_retrieve_body( $response ), true );
	if ( empty( $body['success'] ) ) {
		return false;
	}

	// Verify hostname if returned
	if ( ! empty( $body['hostname'] ) ) {
		$server_host = wp_parse_url( home_url(), PHP_URL_HOST );
		if ( $server_host && strcasecmp( $body['hostname'], $server_host ) !== 0 && 'localhost' !== $body['hostname'] ) {
			return false;
		}
	}

	return true;
}

/**
 * Check rate limits.
 * Default: Max 3 OTP emails per email per hour, max 3 per IP per hour.
 */
function ipob_accounts_check_rate_limit( $type, $identifier, $limit = 3, $window = 3600 ) {
	$key     = 'ipob_rl_' . substr( hash( 'sha256', $type . '_' . $identifier ), 0, 20 );
	$current = intval( get_transient( $key ) );

	if ( $current >= $limit ) {
		return false;
	}

	if ( 0 === $current ) {
		set_transient( $key, 1, $window );
	} else {
		set_transient( $key, $current + 1, $window );
	}
	return true;
}

/**
 * Check if email is locked out due to repeated wrong OTP attempts.
 */
function ipob_accounts_is_locked_out( $email ) {
	$lock_key = 'ipob_lock_' . substr( hash( 'sha256', strtolower( trim( $email ) ) ), 0, 20 );
	return (bool) get_transient( $lock_key );
}

/**
 * Lock out an email address for 15 minutes (900 seconds).
 */
function ipob_accounts_set_lockout( $email ) {
	$lock_key = 'ipob_lock_' . substr( hash( 'sha256', strtolower( trim( $email ) ) ), 0, 20 );
	set_transient( $lock_key, 1, 900 );
	ipob_accounts_log_event( 'lockout', $email, 'triggered', 'Max 5 wrong tries reached; locked 15 minutes' );
}

/**
 * AJAX: Uncached endpoint to fetch fresh security nonce.
 * Prevents "Network error" / expired nonce issues when pages are cached by LiteSpeed/CDN.
 */
add_action( 'wp_ajax_nopriv_ipob_get_auth_nonce', 'ipob_accounts_get_auth_nonce' );
add_action( 'wp_ajax_ipob_get_auth_nonce', 'ipob_accounts_get_auth_nonce' );

function ipob_accounts_get_auth_nonce() {
	nocache_headers();
	wp_send_json_success( array(
		'nonce' => wp_create_nonce( 'ipob_accounts_nonce' ),
	) );
}

/**
 * AJAX: Request OTP
 */
add_action( 'wp_ajax_nopriv_ipob_request_otp', 'ipob_accounts_handle_request_otp' );
add_action( 'wp_ajax_ipob_request_otp', 'ipob_accounts_handle_request_otp' );

function ipob_accounts_handle_request_otp() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	$email           = sanitize_email( strtolower( trim( $_POST['email'] ?? '' ) ) );
	$display_name    = ipob_accounts_sanitize_display_name( $_POST['display_name'] ?? '' );
	$turnstile_token = sanitize_text_field( $_POST['turnstile_token'] ?? '' );
	$newsletter_opt  = ! empty( $_POST['newsletter_opt_in'] );

	if ( empty( $email ) || ! is_email( $email ) ) {
		wp_send_json_error( array( 'message' => 'Please provide a valid email address.' ) );
	}

	// 1. Mandatory Consent Check (DPDP Act Compliance)
	if ( empty( $_POST['consent'] ) ) {
		wp_send_json_error( array( 'message' => 'You must agree to the Terms of Service and Privacy Policy to continue.' ) );
	}

	// 2. Verify Cloudflare Turnstile if enabled
	if ( ! ipob_accounts_verify_turnstile( $turnstile_token ) ) {
		ipob_accounts_log_event( 'request_otp', $email, 'failed', 'Turnstile verification failed' );
		wp_send_json_error( array( 'message' => 'Security verification failed. Please refresh and try again.' ) );
	}

	// 3. Check Lockout
	if ( ipob_accounts_is_locked_out( $email ) ) {
		ipob_accounts_log_event( 'request_otp', $email, 'blocked', 'Account locked out' );
		wp_send_json_error( array( 'message' => 'Too many failed verification attempts. Please wait 15 minutes.' ) );
	}

	// 4. Check IP rate limit (max 3/hour) - RUNS BEFORE STAFF CHECK (prevents enumeration)
	$ip = ipob_accounts_get_client_ip();
	if ( ! ipob_accounts_check_rate_limit( 'ip', $ip, 3, 3600 ) ) {
		ipob_accounts_log_event( 'request_otp', $email, 'rate_limited', 'IP rate limit exceeded (3/hr)' );
		wp_send_json_error( array( 'message' => 'Request limit reached for your network. Please wait an hour.' ) );
	}

	// 5. Check Email rate limit (max 3/hour)
	if ( ! ipob_accounts_check_rate_limit( 'email', $email, 3, 3600 ) ) {
		ipob_accounts_log_event( 'request_otp', $email, 'rate_limited', 'Email rate limit exceeded (3/hr)' );
		wp_send_json_error( array( 'message' => 'Verification code limit reached for this email. Please wait an hour.' ) );
	}

	// 6. ADMIN TAKEOVER PREVENTION & ANTI-ENUMERATION:
	// If the email belongs to an existing user who is NOT exclusively role 'reader',
	// or has edit_posts / manage_options capabilities, refuse silently with identical success message.
	$existing_user = get_user_by( 'email', $email );
	if ( $existing_user ) {
		$roles = (array) $existing_user->roles;
		$is_only_reader = ( count( $roles ) === 1 && in_array( 'reader', $roles, true ) );
		if ( ! $is_only_reader || user_can( $existing_user, 'edit_posts' ) || user_can( $existing_user, 'manage_options' ) ) {
			ipob_accounts_log_event( 'request_otp', $email, 'refused', 'Refused OTP: privileged user account' );
			wp_send_json_success( array(
				'message' => 'Verification code sent! Please check your inbox (and spam folder) for a 6-digit code.',
				'email'   => $email,
			) );
		}
	}

	// 6. Generate 6-digit cryptographically secure OTP
	try {
		$otp_code = strval( random_int( 100000, 999999 ) );
	} catch ( Exception $e ) {
		$otp_code = strval( wp_rand( 100000, 999999 ) );
	}

	// 7. Store HMAC-SHA256 hashed OTP using WordPress auth salt + email as secret
	$salt_key  = defined( 'AUTH_SALT' ) ? AUTH_SALT : 'ipob_auth_salt_fallback';
	$hash      = hash_hmac( 'sha256', $otp_code, $salt_key . $email );
	$email_key = 'ipob_otp_' . substr( hash( 'sha256', $email ), 0, 20 );

	$data = array(
		'hash'           => $hash,
		'created_at'     => time(),
		'display_name'   => $display_name,
		'newsletter_opt' => $newsletter_opt,
		'consent_time'   => current_time( 'mysql' ),
	);

	// Store for 10 minutes (600 seconds)
	set_transient( $email_key, $data, 600 );

	// Initialize attempt counter transient
	$attempts_key = 'ipob_att_' . substr( hash( 'sha256', $email ), 0, 20 );
	set_transient( $attempts_key, 0, 600 );

	// 8. Send OTP Email via WordPress mail system
	// Generic subject: NEVER include the OTP in the subject line
	$site_name = get_bloginfo( 'name' );
	$subject   = "Your {$site_name} verification code";

	$message_body  = "Hello,\n\n";
	$message_body .= "Your 6-digit verification code for {$site_name} is:\n\n";
	$message_body .= "    {$otp_code}\n\n";
	$message_body .= "This code is valid for 10 minutes and can only be used once.\n";
	$message_body .= "If you did not request this code, no action is needed.\n\n";
	$message_body .= "— {$site_name} Security Desk\nhttps://ipobulletin.com/";

	$headers = array(
		'Content-Type: text/plain; charset=UTF-8',
		'From: ' . $site_name . ' <noreply@ipobulletin.com>',
	);

	wp_mail( $email, $subject, $message_body, $headers );

	ipob_accounts_log_event( 'request_otp', $email, 'sent', '6-digit OTP sent (valid 10m)' );

	wp_send_json_success( array(
		'message' => 'Verification code sent! Please check your inbox (and spam folder) for a 6-digit code.',
		'email'   => $email,
	) );
}

/**
 * AJAX: Verify OTP and create/authenticate reader
 */
add_action( 'wp_ajax_nopriv_ipob_verify_otp', 'ipob_accounts_handle_verify_otp' );
add_action( 'wp_ajax_ipob_verify_otp', 'ipob_accounts_handle_verify_otp' );

function ipob_accounts_handle_verify_otp() {
	check_ajax_referer( 'ipob_accounts_nonce', 'nonce' );

	$email     = sanitize_email( strtolower( trim( $_POST['email'] ?? '' ) ) );
	$otp_input = preg_replace( '/\D/', '', trim( $_POST['otp'] ?? '' ) );

	if ( empty( $email ) || strlen( $otp_input ) !== 6 ) {
		wp_send_json_error( array( 'message' => 'Please enter the 6-digit verification code.' ) );
	}

	// 1. Check Lockout
	if ( ipob_accounts_is_locked_out( $email ) ) {
		wp_send_json_error( array( 'message' => 'Too many failed attempts. Account locked for 15 minutes.' ) );
	}

	$email_key    = 'ipob_otp_' . substr( hash( 'sha256', $email ), 0, 20 );
	$attempts_key = 'ipob_att_' . substr( hash( 'sha256', $email ), 0, 20 );
	$data         = get_transient( $email_key );

	if ( ! $data || ! is_array( $data ) ) {
		ipob_accounts_log_event( 'verify_otp', $email, 'failed', 'Expired or nonexistent OTP' );
		wp_send_json_error( array( 'message' => 'Verification code has expired or is invalid. Please request a new code.' ) );
	}

	// 2. ADMIN TAKEOVER PREVENTION on verify:
	$existing_user = get_user_by( 'email', $email );
	if ( $existing_user ) {
		$roles = (array) $existing_user->roles;
		$is_only_reader = ( count( $roles ) === 1 && in_array( 'reader', $roles, true ) );
		if ( ! $is_only_reader || user_can( $existing_user, 'edit_posts' ) || user_can( $existing_user, 'manage_options' ) ) {
			delete_transient( $email_key );
			delete_transient( $attempts_key );
			ipob_accounts_log_event( 'verify_otp', $email, 'refused', 'Refused login for privileged account' );
			wp_send_json_error( array( 'message' => 'Unable to process login request for this email address.' ) );
		}
	}

	// 3. Verify HMAC-SHA256 hashed OTP
	$salt_key        = defined( 'AUTH_SALT' ) ? AUTH_SALT : 'ipob_auth_salt_fallback';
	$calculated_hash = hash_hmac( 'sha256', $otp_input, $salt_key . $email );

	if ( ! hash_equals( $data['hash'], $calculated_hash ) ) {
		global $wpdb;
		$attempts = false;
		if ( function_exists( 'wp_cache_incr' ) ) {
			$attempts = wp_cache_incr( $attempts_key, 1, 'transient' );
		}
		if ( false === $attempts || ! is_numeric( $attempts ) ) {
			$opt_name = '_transient_' . $attempts_key;
			$timeout_opt = '_transient_timeout_' . $attempts_key;
			// Atomically increment via SQL UPDATE
			$updated = $wpdb->query( $wpdb->prepare(
				"UPDATE {$wpdb->options} SET option_value = CAST(option_value AS UNSIGNED) + 1 WHERE option_name = %s",
				$opt_name
			) );
			if ( ! $updated ) {
				// Initialize atomically using add_option (fails if option already exists)
				if ( ! add_option( $opt_name, 1, '', 'no' ) ) {
					$wpdb->query( $wpdb->prepare(
						"UPDATE {$wpdb->options} SET option_value = CAST(option_value AS UNSIGNED) + 1 WHERE option_name = %s",
						$opt_name
					) );
				}
				add_option( $timeout_opt, time() + 600, '', 'no' );
			}
			$attempts = intval( $wpdb->get_var( $wpdb->prepare( "SELECT option_value FROM {$wpdb->options} WHERE option_name = %s", $opt_name ) ) );
			wp_cache_set( $attempts_key, $attempts, 'transient', 600 );
		}

		if ( $attempts >= 5 ) {
			delete_transient( $email_key );
			delete_transient( $attempts_key );
			ipob_accounts_set_lockout( $email );
			wp_send_json_error( array( 'message' => 'Too many incorrect attempts. Account locked for 15 minutes.' ) );
		}

		ipob_accounts_log_event( 'verify_otp', $email, 'failed', "Wrong code attempt {$attempts}/5" );
		wp_send_json_error( array( 'message' => "Invalid code. {$attempts} of 5 attempts used." ) );
	}

	// MATCH FOUND! Single use: immediately invalidate OTP and attempt counter
	delete_transient( $email_key );
	delete_transient( $attempts_key );

	// 4. Find or create reader user
	$user = get_user_by( 'email', $email );
	if ( ! $user ) {
		// Use random login `r_` + 10 hex to prevent email local-part leaking into public CSS classes
		try {
			$random_hex = bin2hex( random_bytes( 5 ) );
		} catch ( Exception $e ) {
			$random_hex = substr( md5( uniqid( (string) mt_rand(), true ) ), 0, 10 );
		}
		$username = 'r_' . $random_hex;
		while ( username_exists( $username ) ) {
			$username = 'r_' . bin2hex( random_bytes( 5 ) );
		}

		$display_name = ! empty( $data['display_name'] ) ? $data['display_name'] : 'Reader';

		$random_password = wp_generate_password( 32, true, true );

		$user_id = wp_insert_user( array(
			'user_login'   => $username,
			'user_email'   => $email,
			'display_name' => $display_name,
			'user_pass'    => $random_password,
			'role'         => 'reader',
		) );

		if ( is_wp_error( $user_id ) ) {
			ipob_accounts_log_event( 'create_user', $email, 'error', $user_id->get_error_message() );
			wp_send_json_error( array( 'message' => 'Failed to create user account. Please contact support.' ) );
		}

		update_user_meta( $user_id, '_ipob_email_alerts', ! empty( $data['newsletter_opt'] ) ? 'yes' : 'no' );
		update_user_meta( $user_id, '_ipob_account_created', current_time( 'mysql' ) );

		ipob_accounts_log_event( 'create_user', $email, 'success', 'New reader registered' );
	} else {
		$user_id = $user->ID;
		// Do NOT allow the request form to overwrite an existing account's display name if already set
		if ( empty( $user->display_name ) || $user->display_name === $user->user_email ) {
			if ( ! empty( $data['display_name'] ) ) {
				wp_update_user( array(
					'ID'           => $user_id,
					'display_name' => $data['display_name'],
				) );
			}
		}
		ipob_accounts_log_event( 'verify_otp', $email, 'success', 'Existing reader logged in' );
	}

	// Record consent audit metadata under India's DPDP Act
	$consent_time = ! empty( $data['consent_time'] ) ? $data['consent_time'] : current_time( 'mysql' );
	update_user_meta( $user_id, '_ipob_consent_at', $consent_time );
	update_user_meta( $user_id, '_ipob_policy_version', '2026-10-18' );
	if ( ! empty( $data['newsletter_opt'] ) ) {
		update_user_meta( $user_id, '_ipob_newsletter_consent_at', $consent_time );
		update_user_meta( $user_id, '_ipob_email_alerts', 'yes' );
	}

	// Issue standard WordPress authentication cookie
	wp_set_current_user( $user_id );
	wp_set_auth_cookie( $user_id, true );

	$current_user = get_userdata( $user_id );

	wp_send_json_success( array(
		'message'      => 'Welcome to IPO Bulletin!',
		'display_name' => $current_user ? $current_user->display_name : 'Reader',
		'redirect_url' => home_url( '/reader-profile/' ),
	) );
}
