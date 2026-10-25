<?php
/**
 * Plugin Name: IPOB Reader Accounts & Moderated Discussions
 * Plugin URI: https://ipobulletin.com/
 * Description: Passwordless email OTP authentication, DPDP-compliant reader accounts, and scam-free moderated comments for IPO Bulletin.
 * Version: 1.0.6
 * Author: Raj Verma & IPO Bulletin Engineering
 * License: GPL-2.0+
 * Text Domain: ipob-accounts
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'IPOB_ACCOUNTS_VERSION', '1.0.6' );
define( 'IPOB_ACCOUNTS_PATH', plugin_dir_path( __FILE__ ) );
define( 'IPOB_ACCOUNTS_URL', plugin_dir_url( __FILE__ ) );

// Load module components
require_once IPOB_ACCOUNTS_PATH . 'includes/roles.php';
require_once IPOB_ACCOUNTS_PATH . 'includes/otp.php';
require_once IPOB_ACCOUNTS_PATH . 'includes/comments.php';
require_once IPOB_ACCOUNTS_PATH . 'includes/profile.php';
require_once IPOB_ACCOUNTS_PATH . 'includes/avatars.php';
require_once IPOB_ACCOUNTS_PATH . 'includes/admin-settings.php';

/**
 * Register REST API configuration endpoint.
 * Serves uncached Turnstile site key and fresh nonce to cache-proof the auth modal.
 */
add_action( 'rest_api_init', 'ipob_accounts_register_rest_routes' );

function ipob_accounts_register_rest_routes() {
	register_rest_route( 'ipob-accounts/v1', '/config', array(
		'methods'             => 'GET',
		'callback'            => 'ipob_accounts_get_rest_config',
		'permission_callback' => '__return_true',
	) );
}

function ipob_accounts_get_rest_config( $request ) {
	if ( ! headers_sent() ) {
		header( 'Cache-Control: no-store, no-cache, must-revalidate, max-age=0' );
		header( 'Pragma: no-cache' );
		header( 'Expires: Wed, 11 Jan 1984 05:00:00 GMT' );
		header( 'X-LiteSpeed-Cache-Control: no-cache' );
	}
	if ( function_exists( 'litespeed_control_set_nocache' ) ) {
		litespeed_control_set_nocache( 'ipob-accounts auth config' );
	}

	$options  = get_option( 'ipob_accounts_settings', array() );
	$site_key = trim( $options['turnstile_site_key'] ?? '' );

	return rest_ensure_response( array(
		'turnstile_site_key' => $site_key,
		'nonce'              => wp_create_nonce( 'ipob_accounts_nonce' ),
		'is_logged_in'       => is_user_logged_in(),
	) );
}

/**
 * Prevent caching of auth AJAX actions and REST endpoints in LiteSpeed / reverse proxies.
 */
add_action( 'init', 'ipob_accounts_prevent_auth_caching' );

function ipob_accounts_prevent_auth_caching() {
	$is_auth_ajax = ( defined( 'DOING_AJAX' ) && DOING_AJAX && isset( $_REQUEST['action'] ) && strpos( $_REQUEST['action'], 'ipob_' ) === 0 );
	$is_auth_rest = ( isset( $_SERVER['REQUEST_URI'] ) && strpos( $_SERVER['REQUEST_URI'], '/wp-json/ipob-accounts/' ) !== false );

	if ( $is_auth_ajax || $is_auth_rest ) {
		if ( ! headers_sent() ) {
			header( 'Cache-Control: no-store, no-cache, must-revalidate, max-age=0' );
			header( 'Pragma: no-cache' );
			header( 'X-LiteSpeed-Cache-Control: no-cache' );
		}
		if ( function_exists( 'litespeed_control_set_nocache' ) ) {
			litespeed_control_set_nocache( 'ipob-accounts auth action' );
		}
	}
}

/**
 * Plugin activation hook.
 */
register_activation_hook( __FILE__, 'ipob_accounts_activate' );

function ipob_accounts_activate() {
	ipob_accounts_register_role();
	ipob_accounts_create_profile_page();
}

/**
 * Resolve the IPO Bulletin logo URL for reader accounts UI.
 * Tries custom_logo theme mod, header image, then theme asset fallback.
 *
 * @return string Logo image URL.
 */
function ipob_accounts_get_logo_url() {
	$custom_logo_id = function_exists( 'get_theme_mod' ) ? get_theme_mod( 'custom_logo' ) : 0;
	if ( $custom_logo_id && function_exists( 'wp_get_attachment_image_src' ) ) {
		$image = wp_get_attachment_image_src( $custom_logo_id, 'full' );
		if ( ! empty( $image[0] ) ) {
			return $image[0];
		}
	}
	if ( function_exists( 'get_header_image' ) && get_header_image() ) {
		return get_header_image();
	}
	if ( function_exists( 'get_template_directory_uri' ) ) {
		return get_template_directory_uri() . '/assets/logo-icon.webp';
	}
	return function_exists( 'home_url' ) ? home_url( '/wp-content/themes/ipobulletin-v4/assets/logo-icon.webp' ) : '/wp-content/themes/ipobulletin-v4/assets/logo-icon.webp';
}

/**
 * Enqueue scripts and styles.
 */
add_action( 'wp_enqueue_scripts', 'ipob_accounts_enqueue_assets' );

function ipob_accounts_enqueue_assets() {
	wp_enqueue_style(
		'ipob-accounts-css',
		IPOB_ACCOUNTS_URL . 'assets/css/accounts.css',
		array(),
		IPOB_ACCOUNTS_VERSION
	);

	wp_enqueue_script(
		'ipob-accounts-js',
		IPOB_ACCOUNTS_URL . 'assets/js/accounts.js',
		array(),
		IPOB_ACCOUNTS_VERSION,
		true
	);

	$options  = get_option( 'ipob_accounts_settings', array() );
	$site_key = trim( $options['turnstile_site_key'] ?? '' );

	// Localize AJAX, security nonces, and branding logo (N28 §12)
	wp_localize_script( 'ipob-accounts-js', 'ipobAccountsSettings', array(
		'ajaxUrl'        => admin_url( 'admin-ajax.php' ),
		'restConfigUrl'  => rest_url( 'ipob-accounts/v1/config' ),
		'nonce'          => wp_create_nonce( 'ipob_accounts_nonce' ),
		'isLoggedIn'     => is_user_logged_in(),
		'turnstileKey'   => $site_key,
		'logoUrl'        => ipob_accounts_get_logo_url(),
	) );
}

/**
 * Render the Auth Modal in wp_footer if user is logged out.
 */
add_action( 'wp_footer', 'ipob_accounts_render_auth_modal' );

function ipob_accounts_render_auth_modal() {
	if ( is_user_logged_in() ) {
		return;
	}
	?>
	<div id="ipob-auth-modal" class="ipob-auth-modal" role="dialog" aria-modal="true" aria-labelledby="ipob-modal-title">
		<div class="ipob-auth-dialog">
			<button type="button" id="ipob-modal-close-btn" class="ipob-modal-close-btn" aria-label="Close dialog">&times;</button>
			
			<!-- STEP 1: REQUEST OTP (EMAIL & CONSENT) -->
			<div id="ipob-auth-step-1">
				<div class="ipob-modal-header">
					<div class="ipob-modal-brand-lockup">
						<?php $logo_url = ipob_accounts_get_logo_url(); ?>
						<img src="<?php echo esc_url( $logo_url ); ?>" alt="IPO Bulletin" class="ipob-auth-logo" width="38" height="38" loading="eager">
						<span class="ipob-auth-wordmark"><span class="ipob-wordmark-ipo">IPO</span><span class="ipob-wordmark-bulletin">Bulletin</span></span>
					</div>
					<h3 id="ipob-modal-title" class="ipob-modal-title">Reader Sign In / Sign Up</h3>
					<p class="ipob-modal-subtitle">Passwordless email login. Enter your email to receive a secure 6-digit login code.</p>
				</div>

				<div id="ipob-request-notice" style="display:none; margin-bottom:12px;"></div>

				<form id="ipob-request-otp-form" class="ipob-auth-form">
					<div class="ipob-form-group">
						<label for="ipob-auth-email" class="ipob-form-label">Email Address</label>
						<input type="email" id="ipob-auth-email" class="ipob-form-input" placeholder="name@domain.com" required autocomplete="email">
					</div>

					<div class="ipob-form-group">
						<label for="ipob-auth-name" class="ipob-form-label">Display Name <span style="font-weight:400; color:var(--ipob-acc-muted);">(optional)</span></label>
						<input type="text" id="ipob-auth-name" class="ipob-form-input" placeholder="e.g. Ramesh K." maxlength="40">
					</div>

					<!-- CONSENT CHECKBOX (DPDP ACT) -->
					<div class="ipob-consent-row">
						<input type="checkbox" id="ipob-auth-consent" required style="margin-top:2px;">
						<label for="ipob-auth-consent">
							I agree to the <a href="<?php echo esc_url( home_url( '/terms-and-conditions/' ) ); ?>" target="_blank" style="color:var(--ipob-acc-teal);">Terms of Service</a> and <a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>" target="_blank" style="color:var(--ipob-acc-teal);">Privacy Policy</a>. IPO Bulletin will only use your email to send login codes and selected IPO alerts.
						</label>
					</div>

					<!-- OPTIONAL NEWSLETTER OPT-IN -->
					<div class="ipob-consent-row">
						<input type="checkbox" id="ipob-auth-newsletter" style="margin-top:2px;">
						<label for="ipob-auth-newsletter">
							Send me the free Morning Brief (primary market updates at 8:00 AM IST).
						</label>
					</div>

					<!-- CLOUDFLARE TURNSTILE DYNAMIC CONTAINER (RENDERED VIA REST CONFIG) -->
					<div id="ipob-turnstile-container" style="margin:8px 0; display:flex; justify-content:center; min-height:65px;"></div>

					<button type="submit" id="ipob-btn-send-otp" class="ipob-btn-primary">
						Send Verification Code →
					</button>
				</form>
			</div>

			<!-- STEP 2: VERIFY OTP CODE -->
			<div id="ipob-auth-step-2" style="display:none;">
				<div class="ipob-modal-header">
					<h3 class="ipob-modal-title">Enter Verification Code</h3>
					<p class="ipob-modal-subtitle">We sent a 6-digit code to <strong id="ipob-target-email-display" style="color:var(--ipob-acc-text);">your email</strong>. Valid for 10 minutes.</p>
				</div>

				<div id="ipob-verify-notice" style="display:none; margin-bottom:12px;"></div>

				<form id="ipob-verify-otp-form" class="ipob-auth-form">
					<div class="ipob-otp-input-row">
						<input type="text" id="ipob-otp-input" class="ipob-otp-large-input" maxlength="6" pattern="[0-9]{6}" inputmode="numeric" placeholder="123456" required autocomplete="one-time-code">
					</div>

					<p style="font-size:12px; color:var(--ipob-acc-muted); text-align:center; margin:0 0 14px 0;">
						Didn't receive the email? Check your spam folder or wait 60 seconds before requesting again.
					</p>

					<button type="submit" id="ipob-btn-verify-otp" class="ipob-btn-primary">
						Verify & Log In
					</button>
				</form>
			</div>
		</div>
	</div>
	<?php
}
